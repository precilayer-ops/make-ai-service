"""trace_reference follows one reference through quotation, order, invoices, MES jobs and supplier purchase orders."""
import unittest
from datetime import datetime
from unittest.mock import patch

from bson import ObjectId

from services.analytics_tools import _js_num, _latest_comments, _listed_parts, _reference_base, _supplier_reply, order_row_status, part_name, part_specs, parts_total, quotation_asked_for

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


class Parts(unittest.TestCase):
    def test_a_part_is_named_like_the_page_does(self):
        file = {"originalname": "085DAP36.stp"}
        self.assertEqual(part_name({"linePartName": "", "selectedFile": file, "description": "x"}), "085DAP36.stp")
        self.assertEqual(part_name({"partName": "Bush", "selectedFile": file}), "Bush")
        self.assertIsNone(part_name({"linePartName": "", "selectedFile": None}))

    def test_the_parts_total_is_price_times_quantity(self):
        quote = {"price1": 0, "partsData": [{"price1": "20", "Qty": "2"}, {"price1": 2.5, "Qty": 1}, {"price1": None}]}
        self.assertEqual((parts_total(quote, 1), parts_total(quote, 2), parts_total({}, 1)), (42.5, 0, 0))

    def test_a_long_list_says_how_many_there_are(self):
        got = _listed_parts([{"linePartName": f"P{i}", "Qty": "2", } for i in range(20)], [{"material": "AL6061"}] + [{}] * 19)
        self.assertEqual((got["parts_count"], len(got["parts"])), (20, 15))
        self.assertEqual(got["parts"][:2], [{"part": "P0", "quantity": 2, "material": "AL6061"}, {"part": "P1", "quantity": 2}])
        self.assertEqual(_listed_parts([{"partName": "A", "qty": 3}])["parts"], [{"part": "A", "quantity": 3}])
        self.assertEqual(_listed_parts(None), {"parts_count": 0, "parts": []})


class VersionAskedFor(unittest.TestCase):
    """9GN was ordered on version 0 and revised twice since."""
    QUOTES = [{"_id": f"q{v}", "version": v} for v in range(3)]

    def version(self, reference, ordered=("q0",), order=None):
        return quotation_asked_for(reference, self.QUOTES, [{"quoteId": i} for i in ordered], order)["version"]

    def test_an_invoice_or_customer_po_number_gives_the_ordered_version(self):
        self.assertEqual(self.version("111111", order={"quoteId": "q0"}), 0)
        self.assertEqual(self.version("111111", ordered=("q0", "q1"), order={"quoteId": "q0"}), 0)
        self.assertEqual(self.version("PO/V-2", order={"quoteId": "q0"}), 0)  # their number, not our version

    def test_an_order_reference_without_a_version_gives_the_ordered_one(self):
        self.assertEqual((self.version("S9GN"), self.version("s-9gn")), (0, 0))
        self.assertEqual(self.version("S9GN", ordered=("q0", "q1")), 1)
        self.assertEqual(self.version("S9GN", ordered=()), 2)

    def test_a_named_version_wins_and_a_quotation_reference_gives_the_latest(self):
        self.assertEqual((self.version("9GN-V-1"), self.version("S9GN V-0"), self.version("S-PLS-1-9GN-V-1_2")), (1, 0, 1))
        self.assertEqual((self.version("9GN"), self.version("9GN-V-7")), (2, 2))
        self.assertIsNone(quotation_asked_for("9GN", [], []))


class PageDetails(unittest.TestCase):
    def test_a_supplier_who_has_not_quoted_has_no_price(self):
        waiting = _supplier_reply({"price": 0, "leadTime": 0, "status": "Pending"}, "Acme")
        self.assertEqual((waiting["supplier"], waiting["price"], waiting["lead_time_business_days"], waiting["quoted"]), ("Acme", None, None, None))
        self.assertNotIn("decline_reason", waiting)

    def test_a_reply_gives_its_price_or_why_it_was_declined(self):
        quoted = _supplier_reply({"price": 68.2, "leadTime": 2, "quoteSubmitDate": datetime(2026, 12, 30), "isSelected": True}, "Acme")
        self.assertEqual((quoted["price"], quoted["lead_time_business_days"], quoted["quoted"], quoted["selected"]), (68.2, 2, "2026-12-30", True))
        declined = _supplier_reply({"isDeclined": True, "declineReason": "Capacity"}, "Acme")
        self.assertEqual((declined["declined"], declined["decline_reason"]), (True, "Capacity"))

    def test_the_newest_comments_come_first(self):
        comments = [{"adminName": "A", "comment": str(d), "createdAt": datetime(2026, 1, d)} for d in range(1, 9)]
        self.assertEqual([c["comment"] for c in _latest_comments({"adminComments": comments})], ["8", "7", "6", "5", "4"])
        self.assertEqual(_latest_comments({}), [])


@unittest.skipIf(_DB is None, "database not reachable")
class TraceOnLiveRecords(unittest.TestCase):
    def test_an_order_on_an_older_version_gives_that_versions_details(self):
        db = get_analytics_db()
        latest = {}
        for q in db["quotes"].find({}, {"RefId": 1, "version": 1}).sort("version", 1):
            latest[q["RefId"]] = q["_id"]
        checked = 0
        for o in db["checkouts"].find().sort("_id", -1):
            q = db["quotes"].find_one({"_id": o["quoteId"]})
            if not q or latest[q["RefId"]] == q["_id"]:
                continue
            po, inv = o.get("purchaseOrderNumber"), db["invoices"].find_one({"salesOrderId": o["_id"]}, {"invoiceNumber": 1})
            numbers = [inv["invoiceNumber"]] if inv else []
            if po and db["checkouts"].count_documents({"purchaseOrderNumber": po}) == 1:
                numbers.append(po)
            for number in numbers:
                if _reference_base(number):
                    continue
                got = trace_reference(number, limit=25)
                self.assertEqual((got["quotation"]["details_of_version"], got["quotation"]["parts_count"]), (q["version"], len(q["partsData"])), number)
                row = next(r for r in got["orders"] if r["order"] == o["RefId"])
                self.assertEqual((row["quotation_version"], "parts" in row), (q["version"], False))
                checked += 1
            if checked >= 4:
                break
        if not checked:
            self.skipTest("no order on an older version in this database")

    def test_the_material_is_the_one_on_the_line_not_of_an_older_calculation(self):
        db = get_analytics_db()
        changed = 0
        for q in db["quotes"].find({"partsData.cncMaterial": {"$ne": None}}).sort("_id", -1).limit(60):
            for p, spec in zip(q["partsData"], part_specs(db, q["partsData"])):
                line = db["cnc_materials"].find_one({"_id": p.get("cncMaterial")})
                if not line:
                    continue
                self.assertEqual(spec["material"], f"{line['cnc_material'].strip()} - {line['cnc_grade'].strip()}", q["RefId"])
                saved = db["master_part_data_cncs"].find_one({"_id": p.get("masterPartsDataCNCId")}) or {}
                changed += line["cnc_material"].strip() not in (saved.get("cnc_material_grade") or line["cnc_material"])
            if changed >= 3:
                return
        self.skipTest("no part whose material was changed after its price was calculated")

    def test_an_order_on_another_version_than_the_details_lists_its_own_parts(self):
        db = get_analytics_db()
        for o in db["checkouts"].find().sort("_id", -1):
            q = db["quotes"].find_one({"_id": o["quoteId"]})
            if q and db["quotes"].count_documents({"RefId": q["RefId"], "version": {"$gt": q["version"]}}):
                row = next(r for r in trace_reference(q["RefId"], limit=25)["orders"] if r["order"] == o["RefId"])  # 9GN: the latest
                self.assertEqual((row["quotation_version"], row["parts_count"]), (q["version"], len(q["partsData"])))
                return
        self.skipTest("no order on an older version in this database")

    def test_an_invoice_shows_its_payment(self):
        for i in get_analytics_db()["invoices"].find({"invoiceNumber": {"$ne": None}}).sort("_id", -1).limit(4):
            row = next((r for r in trace_reference(i["invoiceNumber"], limit=25).get("invoices", []) if r["invoice"] == i["invoiceNumber"]), None)
            if row:
                paid_on = i.get("paymentDate")
                self.assertEqual((row["payment_terms_days"], row["paid"], row["payment_date"]),
                                 (i.get("paymentTerm"), bool(i.get("isPaid")), paid_on.date().isoformat() if paid_on else None))

    def test_an_order_shows_its_owner_value_and_comments(self):
        """The value is the Spend Dashboard's; without tax it is parts, shipping and certification."""
        orders = list(get_analytics_db()["checkouts"].find({"adminOwnerId": {"$nin": [None, ""]}}).sort("_id", -1).limit(4))
        for o in orders:
            q = get_analytics_db()["quotes"].find_one({"_id": o["quoteId"]})
            row = next((r for r in trace_reference(o["RefId"], limit=25)["orders"] if r["order"] == o["RefId"]), None)
            if not q or not row:
                continue
            owner = get_analytics_db()["users"].find_one({"_id": ObjectId(str(o["adminOwnerId"]))}) or {}
            self.assertEqual(row["sales_owner"], " ".join(filter(None, (owner.get("firstName"), owner.get("lastName")))) or None)
            self.assertEqual(len(row["admin_comments"]), min(len(o.get("adminComments") or []), 5))
            parts = parts_total(q, o["quoteSelectedShipMethod"])
            extras = _js_num(o.get("shippingCharge")) + _js_num(o.get("orderCertificationsCost"))
            self.assertAlmostEqual(row["value_excl_tax"], parts + extras if parts else 0, delta=0.02, msg=o["RefId"])
            self.assertGreaterEqual(row["value_incl_tax"], row["value_excl_tax"])

    def test_a_quotation_shows_whether_it_was_sent_and_its_outcome(self):
        for q in get_analytics_db()["quotes"].find({"$or": [{"isSent": True}, {"quotationOutcome": {"$ne": None}}, {"adminComments.0": {"$exists": True}}]}).sort("_id", -1).limit(6):
            got = trace_reference(f"{q['RefId']}-V-{q.get('version') or 0}")["quotation"]
            self.assertEqual((got["sent_to_customer"], got["outcome"]["result"]), (bool(q.get("isSent")), q.get("quotationOutcome")), q["RefId"])
            self.assertEqual(len(got["admin_comments"]), min(len(q.get("adminComments") or []), 5))

    def test_a_quotation_and_its_rfqs_list_their_parts(self):
        for q in get_analytics_db()["quotes"].find({"partsData.0": {"$exists": True}}).sort("_id", -1).limit(8):
            got = trace_reference(f"{q['RefId']}-V-{q.get('version') or 0}")
            quotation = got["quotation"]
            self.assertEqual((quotation["details_of_version"], quotation["parts_count"]), (q.get("version"), len(q["partsData"])), q["RefId"])
            self.assertEqual([p["part"] for p in quotation["parts"]], [part_name(p) for p in q["partsData"][:15]])
            if parts_total(q, 1):
                self.assertTrue(next(v for v in quotation["versions"] if v["version"] == q.get("version"))["value"], q["RefId"])
            for rfq in got["supplier_rfqs"]:
                self.assertTrue(rfq["parts_count"], rfq)

    def test_the_parts_are_those_of_the_version_asked_for(self):
        newer = get_analytics_db()["quotes"].find_one({"version": {"$gte": 1}}, sort=[("_id", -1)])
        if not newer:
            self.skipTest("no quotation with two versions in this database")
        versions = {q["version"]: q for q in get_analytics_db()["quotes"].find({"RefId": newer["RefId"]})}
        self.assertEqual(trace_reference(newer["RefId"])["quotation"]["details_of_version"], max(versions))
        for number, q in versions.items():
            quotation = trace_reference(f"{newer['RefId']}-V-{number}")["quotation"]
            self.assertEqual((quotation["details_of_version"], quotation["parts_count"]), (number, len(q["partsData"])))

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
