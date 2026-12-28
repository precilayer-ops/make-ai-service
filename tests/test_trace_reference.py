"""trace_reference follows one reference through quotation, order, invoices, MES jobs and supplier purchase orders."""
import unittest
from unittest.mock import patch

from services.analytics_tools import _reference_base, order_row_status

try:
    from services.analytics_tools import get_analytics_db, get_sc_analytics_db, trace_reference
    _DB = get_analytics_db()
    _DB["quotes"].estimated_document_count()
except Exception:  # noqa: BLE001
    _DB = None


class ReferenceSpellings(unittest.TestCase):
    def test_every_spelling_gives_the_same_base(self):
        for text in ("9GN", "9gn", "S9GN", "S9GN V-0", "9GN-V-0", "S-PLS-1-856TS-V-0", "S-PLS-11-14GN-V-1_2", "1003BA_Wheeled Legs", " 25DA "):
            self.assertTrue(_reference_base(text), text)
        self.assertEqual(_reference_base("S9GN V-0"), "9GN")
        self.assertEqual(_reference_base("S-PLS-1-856TS-V-0"), "856TS")
        self.assertEqual(_reference_base("s1003ba v-0"), "1003BA")

    def test_references_that_are_not_quotation_style(self):
        for text in ("DLSI-155", "PO00007114", "ASL/26-27/1381", "", None):
            self.assertIsNone(_reference_base(text), text)


class RowStatus(unittest.TestCase):
    """The page labels a row by the last of Completed, Issues, Cancelled, Delivered, Shipped, In Progress, Hold it is on."""

    def test_precedence(self):
        self.assertEqual(order_row_status(["In Progress", "Invoiced"]), "In Progress")
        self.assertEqual(order_row_status(["Completed"]), "Completed")
        self.assertEqual(order_row_status(["Issues", "In Progress"]), "In Progress")
        self.assertEqual(order_row_status(["Shipped", "Delivered"]), "Shipped")
        self.assertEqual(order_row_status(["Hold", "In Progress"]), "Hold")
        self.assertIsNone(order_row_status(["Invoiced"]))
        self.assertIsNone(order_row_status([]))


@unittest.skipIf(_DB is None, "database not reachable")
class TraceOnLiveRecords(unittest.TestCase):
    """The trace must find exactly the records an independent query finds, for real references in the database."""

    def _ordered_quote_with_invoice(self):
        db = get_analytics_db()
        for o in db["checkouts"].find({}, {"quoteId": 1, "RefId": 1}):
            if db["invoices"].count_documents({"salesOrderId": o["_id"]}):
                q = db["quotes"].find_one({"_id": o["quoteId"]}, {"RefId": 1})
                if q:
                    return q["RefId"], o
        return None, None

    def test_orders_and_invoices_match_direct_queries(self):
        db = get_analytics_db()
        ref, _ = self._ordered_quote_with_invoice()
        if not ref:
            self.skipTest("no order with an invoice in this database")
        quote_ids = [q["_id"] for q in db["quotes"].find({"RefId": {"$regex": f"^{ref}$", "$options": "i"}}, {"_id": 1})]
        orders = list(db["checkouts"].find({"quoteId": {"$in": quote_ids}}, {"_id": 1, "RefId": 1}))
        want_invoices = db["invoices"].count_documents({"salesOrderId": {"$in": [o["_id"] for o in orders]}})
        for spelling in (ref, ref.lower(), "S" + ref + " V-0", ref + "-V-0"):
            r = trace_reference(spelling)
            self.assertTrue(r["found"], spelling)
            self.assertEqual(r["counts"]["orders"], len(orders), spelling)
            self.assertEqual(r["counts"]["invoices"], want_invoices, spelling)
            self.assertEqual(sorted(o["order"] for o in r["orders"]), sorted(o["RefId"] for o in orders))
            self.assertTrue(r["customer"] and r["customer"]["name"])
            self.assertTrue(r["where_it_is"])

    def test_invoice_number_leads_to_the_same_chain(self):
        db = get_analytics_db()
        ref, order = self._ordered_quote_with_invoice()
        if not ref:
            self.skipTest("no order with an invoice in this database")
        inv = db["invoices"].find_one({"salesOrderId": order["_id"]})
        r = trace_reference(inv["invoiceNumber"])
        self.assertTrue(r["found"])
        self.assertEqual(r["base_reference"], ref.upper())
        self.assertIn(inv["invoiceNumber"], [i["invoice"] for i in r["invoices"]])

    def test_customer_po_number_leads_to_its_order(self):
        db = get_analytics_db()
        o = db["checkouts"].find_one({"purchaseOrderNumber": {"$nin": [None, ""]}}, {"purchaseOrderNumber": 1, "RefId": 1})
        if not o:
            self.skipTest("no customer PO number")
        r = trace_reference(str(o["purchaseOrderNumber"]))
        self.assertTrue(r["found"])
        self.assertIn(o["RefId"], [x["order"] for x in r["orders"]])

    def test_supplier_po_reference_finds_its_purchase_order(self):
        sc = get_sc_analytics_db()
        po = sc["purchaseorders"].find_one({"pORefId": {"$regex": r"\d+[A-Za-z]+-V-\d"}}, {"pORefId": 1})
        if not po:
            self.skipTest("no supplier PO with a quotation reference")
        r = trace_reference(po["pORefId"])
        self.assertTrue(r["found"])
        self.assertIn(po["pORefId"], [p["purchase_order"] for p in r["supplier_pos"]])
        self.assertTrue(all(p["supplier"] for p in r["supplier_pos"]))  # named, never an id

    def test_a_shipment_recorded_on_the_bill_counts_as_shipped(self):
        """Supply Chain keeps the shipped date on the supplier's bill, not on the purchase order."""
        sc = get_sc_analytics_db()
        bill = sc["bills"].find_one({"shippedDate": {"$type": "date"}, "purchaseOrderId": {"$in": sc["purchaseorders"].distinct("_id", {"pORefId": {"$regex": r"\d+[A-Za-z]+-V-\d"}})}},
                                    sort=[("_id", -1)])
        if not bill:
            self.skipTest("no supplier bill with a shipped date")
        ref = sc["purchaseorders"].find_one({"_id": bill["purchaseOrderId"]}, {"pORefId": 1})["pORefId"]
        po = next(p for p in trace_reference(ref, limit=25)["supplier_pos"] if p["purchase_order"] == ref)
        self.assertGreaterEqual(po["shipped"] or po["part_shipped"], bill["shippedDate"].date().isoformat())
        self.assertIn(bill["shippedDate"].date().isoformat(), [b["shipped"] for b in po["bills"]])

    def test_a_purchase_order_linked_to_another_projects_order(self):
        """Associate SO on the Purchase Orders page can link a PO to an order of another quotation: it belongs to that order."""
        make, sc = get_analytics_db(), get_sc_analytics_db()
        po = sc["purchaseorders"].find_one({"pORefId": {"$regex": r"\d+[A-Za-z]+-V-\d"}}, {"pORefId": 1})
        own = _reference_base(po["pORefId"]) if po else None
        order = next((o for o in make["checkouts"].find({"RefId": {"$ne": None}}, {"RefId": 1}) if _reference_base(o["RefId"]) not in (None, own)), None)
        if not order or not po:
            self.skipTest("no supplier PO and order of different projects")

        class Linked:
            """The database as if this one PO were linked to the order; nothing is written."""
            def __getitem__(self, name):
                return self if name == "purchaseorders" else sc[name]

            def aggregate(self, pipeline):
                link = {"$cond": [{"$eq": ["$_id", po["_id"]]}, str(order["_id"]), None]}
                return sc["purchaseorders"].aggregate([{"$addFields": {"salesOrderId": link}}, *pipeline])

        with patch("services.analytics_tools.get_sc_analytics_db", return_value=Linked()):
            for reference in (order["RefId"], po["pORefId"]):
                rows = {p["purchase_order"]: p for p in trace_reference(reference, limit=25)["supplier_pos"]}
                self.assertEqual(rows[po["pORefId"]]["sales_order"], order["RefId"], reference)
        self.assertNotIn(po["pORefId"], [p["purchase_order"] for p in trace_reference(order["RefId"], limit=25)["supplier_pos"]])

    def test_mes_jobs_are_found_by_the_base_reference(self):
        from services.analytics_tools import get_mes_analytics_db
        try:
            mes = get_mes_analytics_db()
            p = next((x for x in mes["pl_projects"].find({"baseProjectId": {"$nin": [None, ""]}}, {"baseProjectId": 1}).limit(300)
                      if not get_analytics_db()["quotes"].count_documents({"RefId": {"$regex": f"^{x['baseProjectId']}$", "$options": "i"}})), None)
            if not p:
                self.skipTest("every MES project here also has a MAKE quotation")
            want = mes["pl_projects"].count_documents({"baseProjectId": {"$regex": f"^{p['baseProjectId']}$", "$options": "i"}})
        except Exception as e:  # noqa: BLE001
            self.skipTest(f"MES database not reachable: {e}")
        r = trace_reference(p["baseProjectId"], limit=25)
        self.assertTrue(r["found"])
        self.assertEqual(r["counts"]["mes_jobs"], want)
        self.assertTrue(all(j["job"] for j in r["mes_jobs"]))

    def test_unknown_reference_says_so_and_does_not_guess(self):
        for text in ("999ZZZ", "NOSUCH-1", ""):
            r = trace_reference(text)
            self.assertFalse(r["found"], text)
            self.assertNotIn("orders", r)


if __name__ == "__main__":
    unittest.main()


class ShippingQuestionsAboutOneOrder(unittest.TestCase):
    """On prod, 'is 902ad shipped' was answered 'not shipped, no invoices' from the Shipped card list, while the order had two sent and
    paid invoices with shipped dates. The shipped card leaves out orders whose invoice is sent, so one order's shipping must come
    from its invoices."""

    def test_every_invoice_with_a_shipped_date_is_reported_with_that_date_for_loose_spellings(self):
        from services.analytics_tools import get_analytics_db, trace_reference

        db = get_analytics_db()
        checked = 0
        for inv in db["invoices"].find({"shippedDate": {"$ne": None}}, {"invoiceNumber": 1, "salesOrderId": 1, "shippedDate": 1, "status": 1}):
            order = db["checkouts"].find_one({"_id": inv["salesOrderId"]}, {"RefId": 1})
            if not order:
                continue
            core = order["RefId"].split(" ")[0]
            for spelling in (order["RefId"], core.lower(), core.lstrip("Ss").lower()):
                with self.subTest(order=order["RefId"], spelling=spelling, status=inv.get("status")):
                    rows = {i["invoice"]: i for i in trace_reference(spelling).get("invoices", [])}
                    self.assertIn(inv["invoiceNumber"], rows)
                    self.assertEqual(rows[inv["invoiceNumber"]]["shipped"], inv["shippedDate"].strftime("%Y-%m-%d"))
            checked += 1
        self.assertGreater(checked, 0)

    def test_each_invoice_lists_the_lines_it_shipped_by_part_name(self):
        """Asked when 902AD's lines shipped, prod gave one date per invoice and named no line: each invoice now carries its lines."""
        from services.analytics_tools import get_analytics_db, trace_reference

        db = get_analytics_db()
        inv = db["invoices"].find_one({"shippedDate": {"$type": "date"}, "partsData.0": {"$exists": True}})
        order = db["checkouts"].find_one({"_id": inv["salesOrderId"]}, {"RefId": 1, "quoteId": 1}) if inv else None
        if not order:
            self.skipTest("no shipped invoice with lines in this database")
        parts = {str(p["_id"]): p for p in db["quotes"].find_one({"_id": order["quoteId"]}, {"partsData": 1}).get("partsData") or []}
        row = next(i for i in trace_reference(order["RefId"])["invoices"] if i["invoice"] == inv["invoiceNumber"])
        self.assertEqual(len(row["lines"]), len(inv["partsData"]))
        for line, want in zip(row["lines"], inv["partsData"]):
            self.assertEqual(line["shipped_qty"], want.get("shippedQty"))
            p = parts.get(str(want["partItemId"]))
            if p:
                self.assertEqual(line["part"], p.get("linePartName") or (p.get("selectedFile") or {}).get("originalname") or p.get("description"))

    def test_the_shipped_card_list_says_it_cannot_answer_for_one_order(self):
        from services.analytics_tools import get_sales_order_status_summary

        note = get_sales_order_status_summary()["shipped_orders_note"]
        self.assertIn("trace_reference", note)
        self.assertIn("no sent invoice", note)
