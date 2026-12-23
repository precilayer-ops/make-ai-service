"""The assistant's order and quotation counts must equal what the admin pages count.

The page rules live in the ERP backend (fetchFilteredOrders and fetchFilteredQuotes). tests/page_parity/pages_rules.js
is that code copied verbatim; this test feeds the same database records to it and to the assistant's tool and compares
every card. Skipped when Node or the database is not available. Re-copy the JS when the backend rules change.
"""
import json
import shutil
import subprocess
import tempfile
import unittest
from datetime import datetime
from pathlib import Path

from bson import ObjectId

import random
from datetime import timedelta

try:
    from services.analytics_tools import (classify_quotations, classify_sales_orders, get_analytics_db,
                                          get_sales_order_status_summary, quotations_on_no_card)
    from services.analytics_tools import classify_invoices, get_customer_invoice_status_summary, outstanding_invoices
    from services.analytics_tools import (_PO_PAGE_PIPELINE, classify_purchase_orders, classify_rfq_offers, classify_supplier_bills,
                                          get_purchase_order_summary, get_sc_analytics_db, get_supplier_bill_status_summary,
                                          get_supplier_rfq_offer_summary)
    _DB = get_analytics_db()
    _DB["quotes"].estimated_document_count()
except Exception:  # noqa: BLE001
    _DB = None

_HARNESS = Path(__file__).parent / "page_parity" / "pages_rules.js"


def _json_default(o):
    if isinstance(o, ObjectId):
        return str(o)
    if isinstance(o, datetime):
        return o.isoformat() + "Z"
    raise TypeError(type(o))


def _run_page_rules(checkouts, quotes):
    with tempfile.TemporaryDirectory() as tmp:
        data = Path(tmp) / "data.json"
        data.write_text(json.dumps({"allCheckouts": checkouts, "allQuotes": quotes}, default=_json_default), encoding="utf-8")
        out = subprocess.run(["node", str(_HARNESS), str(data)], capture_output=True, text=True, timeout=120)
    if out.returncode != 0:
        raise RuntimeError(out.stderr[-500:])
    return json.loads(out.stdout.strip().splitlines()[-1])


def _page_counts():
    db = get_analytics_db()
    orders = list(db["checkouts"].aggregate([
        {"$lookup": {"from": "invoices", "localField": "_id", "foreignField": "salesOrderId", "as": "inv"}},
        {"$lookup": {"from": "issues", "localField": "_id", "foreignField": "orderId", "as": "iss"}},
        {"$lookup": {"from": "quotes", "localField": "quoteId", "foreignField": "_id", "as": "quote"}},
        {"$lookup": {"from": "users", "localField": "userId", "foreignField": "_id", "as": "buyer"}},
    ]))
    checkouts = [{"status": o.get("status"), "isCompleted": o.get("isCompleted"), "shippedDate": o.get("shippedDate"),
                  "invoicesForOrder": o["inv"], "issuesForOrder": o["iss"], "quoteId": o["quote"][0]}
                 for o in orders if o["buyer"] and o["quote"]]
    return _run_page_rules(checkouts, list(db["quotes"].find({})))


@unittest.skipIf(_DB is None or shutil.which("node") is None, "database or node not available")
class PageParity(unittest.TestCase):
    def test_every_card_equals_the_page_rules(self):
        tool = get_sales_order_status_summary()
        page = _page_counts()
        self.assertEqual(tool["sales_orders_page"], page["orders"])
        self.assertEqual(tool["quotations_page"], page["quotes"])


def _random_records(rng, now):
    def day(low, high):
        return now - timedelta(days=rng.uniform(low, high))
    orders = []
    for n in range(700):
        parts = []
        for k in range(rng.randint(0, 3)):
            part = {"_id": f"p{n}-{k}"}
            qty = rng.choice([1, 2, 5, 10, None, "missing"])  # null and a missing key behave differently on the page
            if qty != "missing":
                part["Qty"] = qty
            parts.append(part)
        invs = []
        for _ in range(rng.choice([0, 0, 1, 1, 2, 3])):
            invs.append({
                "isSent": rng.random() < 0.3, "shippedDate": day(1, 30) if rng.random() < 0.5 else None,
                "deliveryDate": day(0, 10) if rng.random() < 0.4 else None,
                "partsData": [{"partItemId": p["_id"], "shippedQty": rng.choice([0, 1, 2, 5, 10])} for p in parts if rng.random() < 0.7],
            })
        iss = [{"isIssueClosed": rng.random() < 0.5} for _ in range(rng.choice([0, 0, 0, 1, 2]))]
        orders.append({"status": rng.choice(["succeed", "succeed", "succeed", "hold", "cancelled", "refunded"]),
                       "isCompleted": rng.random() < 0.25, "shippedDate": day(1, 30) if rng.random() < 0.2 else None,
                       "inv": invs, "iss": iss, "quote": [{"partsData": parts}], "buyer": [1]})
    quotes = []
    for n in range(900):
        age = rng.choice([rng.uniform(0, 40), rng.uniform(50, 120), None])  # nothing near the 45-day edge
        quotes.append({
            "RefId": f"R{rng.randint(0, 300)}", "version": rng.randint(0, 3), "isLogged": rng.random() < 0.9,
            "myorders": rng.random() < 0.25, "isCancelled": rng.random() < 0.15,
            **({} if age is None else {"updatedAt": day(age, age)}), "selectedProcess": rng.choice([1, 2, 3, 4, None]),
            "isSent": rng.random() < 0.4, "isEmailSent": rng.random() < 0.2, "userTargetCost": rng.random() < 0.2,
            "isTargetCostActivated": rng.random() < 0.25, "isTargetCostUpdatedByAdmin": rng.random() < 0.2,
            "price1": rng.choice([0, 0, 100]), "price2": rng.choice([0, 50]), "price3": rng.choice([0, 0, 20]),
            "isManualReviewRequiredAutomatedProcess": rng.random() < 0.3, "stManualPrice": rng.random() < 0.2,
        })
    return orders, quotes


@unittest.skipIf(shutil.which("node") is None, "node not available")
class PageParityOnRandomRecords(unittest.TestCase):
    """Random orders and quotations that exercise every rule (sent invoices, open issues, holds, stale quotes, versions)."""

    def test_python_rules_equal_the_page_rules_on_random_records(self):
        for seed in (1, 2, 3):
            rng = random.Random(seed)
            now = datetime.utcnow()
            orders, quotes = _random_records(rng, now)
            checkouts = [{"status": o["status"], "isCompleted": o["isCompleted"], "shippedDate": o["shippedDate"],
                          "invoicesForOrder": o["inv"], "issuesForOrder": o["iss"], "quoteId": o["quote"][0]} for o in orders]
            page = _run_page_rules(checkouts, quotes)
            mine = {k: len(v) for k, v in classify_sales_orders(orders).items()}
            self.assertEqual(mine, page["orders"], f"orders, seed {seed}")
            self.assertEqual(classify_quotations(quotes, now), page["quotes"], f"quotations, seed {seed}")
            self.assertGreater(page["orders"]["shipped"], 0)  # the data really reaches the rules
            self.assertGreater(page["quotes"]["cancelled"], 0)


class QuotationsOnNoCard(unittest.TestCase):
    def test_a_reference_on_no_page_card_is_reported_and_explained(self):
        now = datetime(2026, 12, 20)
        fresh = now - timedelta(days=3)
        base = {"isLogged": True, "updatedAt": fresh, "price1": 100, "version": 1}
        quotes = [
            {**base, "RefId": "A1"},  # sent with a price: ready to order
            {**base, "RefId": "B2", "isTargetCostActivated": True, "userTargetCost": 50, "isTargetCostUpdatedByAdmin": True},  # on no card
        ]
        r = quotations_on_no_card(quotes, now)
        self.assertEqual((r["references_total"], r["not_on_all_card"]), (2, 1))
        self.assertEqual(r["examples"][0]["ref"], "B2")
        self.assertTrue(r["examples"][0]["target_cost_handled_by_admin"])
        self.assertEqual(classify_quotations(quotes, now)["all"], 1)


_INVOICE_HARNESS = Path(__file__).parent / "page_parity" / "invoices_rules.js"


def _run_invoice_rules(invoices):
    with tempfile.TemporaryDirectory() as tmp:
        data = Path(tmp) / "inv.json"
        data.write_text(json.dumps(invoices, default=_json_default), encoding="utf-8")
        out = subprocess.run(["node", str(_INVOICE_HARNESS), str(data)], capture_output=True, text=True, timeout=60)
    if out.returncode != 0:
        raise RuntimeError(out.stderr[-500:])
    return json.loads(out.stdout.strip().splitlines()[-1])


def _mine(invoices):
    return {k: {"count": len(v), "total_incl_tax": round(sum(float(i.get("invoiceTotalAmount") or 0) for i in v), 2)}
            for k, v in classify_invoices(invoices).items()}


@unittest.skipIf(shutil.which("node") is None, "node not available")
class InvoicePageParity(unittest.TestCase):
    def test_random_invoices_match_the_page_rules(self):
        for seed in (1, 2, 3):
            rng = random.Random(seed)
            invoices = [{
                "status": rng.choice(["draft", "approved", "sent", "paid", "cancelled", None]),
                "isSent": rng.random() < 0.4, "isPaid": rng.random() < 0.3, "isShippingEmailSent": rng.random() < 0.3,
                "invoiceTotalAmount": rng.choice([0, None, 100.5, 2500, 99999.99]),
            } for _ in range(800)]
            page = _run_invoice_rules(invoices)
            self.assertEqual(_mine(invoices), page, f"seed {seed}")
            self.assertTrue(all(v["count"] > 0 for v in page.values()))

    def test_outstanding_is_every_issued_invoice_not_paid(self):
        inv = lambda n, **kw: {"invoiceNumber": n, **kw}  # noqa: E731
        invoices = [inv("S1", status="sent", isSent=True), inv("S2", status="sent", isSent=True, isPaid=True),
                    inv("A1", status="approved"), inv("A2", status="approved", isPaid=True),
                    inv("A3", status="approved", isSent=True),  # sent from Zoho: the status stays approved
                    inv("N1", status="approved", isShippingEmailSent=True), inv("N2", status="approved", isShippingEmailSent=True, isPaid=True),
                    inv("V1", status="viewed", isSent=True), inv("V2", status="viewed", isSent=True, isPaid=True),
                    inv("D1", status="draft"), inv("D2", status="draft", isShippingEmailSent=True), inv("P1", status="paid", isPaid=True)]
        self.assertEqual(sorted(i["invoiceNumber"] for i in outstanding_invoices(invoices)), ["A1", "A3", "N1", "S1", "V1"])

    @unittest.skipIf(_DB is None, "database not reachable")
    def test_live_invoices_match_the_page_rules(self):
        invoices = list(get_analytics_db()["invoices"].find({}))
        tool = get_customer_invoice_status_summary()["invoices_page"]
        self.assertEqual(tool, _run_invoice_rules(invoices))


_SC_HARNESS = Path(__file__).parent / "page_parity" / "sc_rules.js"


def _run_sc_rules(bills, pos, rfqs):
    with tempfile.TemporaryDirectory() as tmp:
        data = Path(tmp) / "sc.json"
        data.write_text(json.dumps({"allBills": bills, "allPurchaseOrders": pos, "allRFQs": rfqs}, default=_json_default), encoding="utf-8")
        out = subprocess.run(["node", str(_SC_HARNESS), str(data)], capture_output=True, text=True, timeout=60)
    if out.returncode != 0:
        raise RuntimeError(out.stderr[-500:])
    return json.loads(out.stdout.strip().splitlines()[-1])


def _sc_mine(bills, pos, rfqs):
    def n(cards):
        return {k: len(v) for k, v in cards.items()}
    return {"bills": n(classify_supplier_bills(bills)), "purchase_orders": n(classify_purchase_orders(pos)), "rfqs": n(classify_rfq_offers(rfqs))}


def _random_sc(rng):
    bills = [{"status": rng.choice(["pending for approval", "approved", "paid", "rejected", "draft", None])} for _ in range(300)]
    pos = []
    for n in range(800):
        lines = []
        for k in range(rng.randint(0, 3)):
            line = {"_id": f"l{n}-{k}"}
            q = rng.choice([1, 2, 5, 0, None, "missing"])  # null and a missing key behave differently in JavaScript
            if q != "missing":
                line["qty"] = q
            sel = rng.choice([True, False, None, "missing"])
            if sel != "missing":
                line["isPartSelected"] = sel
            lines.append(line)
        bills_for = [{"isRejected": rng.random() < 0.3,
                      "partsData": [{"partItemId": rng.choice([l["_id"] for l in lines] or ["x"]), "shippedQty": rng.choice([0, 1, 2, 5, None])}
                                    for _ in range(rng.randint(0, 3))]} for _ in range(rng.choice([0, 0, 1, 2]))]
        pos.append({"status": rng.choice(["Draft", "Awaiting PO Acceptance", "Order Processing", "Order Processing", "Shipped",
                                          "Delivered", "Closed", "Under Resolution", "Cancelled"]),
                    "isCompleted": rng.random() < 0.2, "billsForOrder": bills_for,
                    "supplierRfqOfferId": {"partsData": lines} if rng.random() < 0.95 else {}})
    rfqs = [{"rfqOfferStatus": rng.choice(["active", "in-progress", "completed", "offer accepted", "cancelled", "cancelled-offer", None])}
            for _ in range(300)]
    return bills, pos, rfqs


@unittest.skipIf(shutil.which("node") is None, "node not available")
class SupplyChainPageParity(unittest.TestCase):
    """Supplier Bills, Purchase Orders and RFQ & Offers cards against the Supply Chain backend's own rules."""

    def test_random_records_match_the_page_rules(self):
        for seed in (1, 2, 3):
            bills, pos, rfqs = _random_sc(random.Random(seed))
            page = _run_sc_rules(bills, pos, rfqs)
            self.assertEqual(_sc_mine(bills, pos, rfqs), page, f"seed {seed}")
            self.assertGreater(page["purchase_orders"]["order_processing"], 0)  # the bill and quantity rule is reached
            self.assertLess(page["purchase_orders"]["order_processing"],
                            sum(p["status"] == "Order Processing" and not p["isCompleted"] for p in pos))

    def test_live_records_match_the_page_rules(self):
        try:
            db = get_sc_analytics_db()
            bills, rfqs = list(db["bills"].find({})), list(db["rfqoffers"].find({}))
            pos = list(db["purchaseorders"].aggregate(_PO_PAGE_PIPELINE))
        except Exception as e:  # noqa: BLE001
            self.skipTest(f"supply chain database not reachable: {e}")
        page = _run_sc_rules(bills, pos, rfqs)
        self.assertEqual(get_purchase_order_summary()["purchase_orders_page"], page["purchase_orders"])
        self.assertEqual({k: v["count"] for k, v in get_supplier_bill_status_summary()["supplier_bills_page"].items()}, page["bills"])
        self.assertEqual(get_supplier_rfq_offer_summary()["rfq_offers_page"], page["rfqs"])

