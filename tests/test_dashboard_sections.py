"""ERP Spend Dashboard: Sales Conversion, Purchase Spend and Process Timing must equal the dashboard's own code.
tests/page_parity/conversion_purchase_timing.js holds that code copied from the ERP and Supply Chain backends and the page; the same
records go through it and the Python port, on random messy records and on the live records."""
import json
import os
import random
import shutil
import subprocess
import tempfile
import unittest
from datetime import datetime, timedelta
from pathlib import Path

from services.analytics_tools import (
    _bill_settlement_days, _change_percent, _invoice_settlement_days, _purchase_order_rows, _quote_turnaround_days, _sent_quote_rows,
    _spend_rows, get_spend_dashboard_sections, purchase_spend_summary, sales_conversion,
)
from tests.test_spend_dashboard import _json, _random_world

_HARNESS = Path(__file__).parent / "page_parity" / "conversion_purchase_timing.js"
_NODE = shutil.which("node")


def _run_page(**data):
    base = {"quotes": [], "checkouts": [], "prevQuotes": [], "prevCheckouts": [], "pos": [], "quoteCustomers": {}, "quotesTiming": [], "invoicesTiming": [], "billsTiming": []}
    base.update(data)
    with tempfile.TemporaryDirectory() as tmp:
        f = Path(tmp) / "in.json"
        f.write_text(json.dumps(base, default=_json), encoding="utf-8")
        out = subprocess.run([_NODE, str(_HARNESS), str(f)], capture_output=True, text=True, timeout=120, env={**os.environ, "TZ": "UTC"})
    if out.returncode != 0:
        raise RuntimeError(out.stderr[-600:])
    return json.loads(out.stdout.strip().splitlines()[-1])


def _as_quote(order):
    """A sent quote row, shaped like the conversion pipeline's: the quote's own fields with the customer company joined on."""
    return {**order["quoteId"], "_id": order["_id"], "companyInfo": order["companyInfo"]}


def _ratio_keys(case, got, page, label):
    for a, b in (("sent_quotes_ex_tax", "quoteValueExTax"), ("sent_quotes_inc_tax", "quoteValueIncTax"), ("sales_orders_ex_tax", "orderValueExTax"),
                 ("sales_orders_inc_tax", "orderValueIncTax"), ("quote_to_order_ratio_ex_tax", "quoteToOrderRatioExTax"), ("quote_to_order_ratio_inc_tax", "quoteToOrderRatioIncTax"),
                 ("order_to_quote_ratio_ex_tax", "conversionRateExTax"), ("order_to_quote_ratio_inc_tax", "conversionRateIncTax")):
        case.assertAlmostEqual(got[a], page[b], places=4, msg=f"{label} {a}")


def _compare_conversion(case, orders, prev_orders):
    quotes, prev_quotes = [_as_quote(o) for o in orders], [_as_quote(o) for o in prev_orders[: len(prev_orders) // 2 + 1]]
    page = _run_page(quotes=quotes, checkouts=orders, prevQuotes=prev_quotes, prevCheckouts=prev_orders)["conversion"]
    got = sales_conversion(quotes, orders, prev_quotes, prev_orders)
    _ratio_keys(case, got["summary"], page["summary"], "summary")
    case.assertEqual([c["name"] for c in got["by_customer"]], [c["companyName"] for c in page["byCustomer"]])
    for g, p in zip(got["by_customer"], page["byCustomer"]):
        _ratio_keys(case, g, p, g["name"])
    case.assertEqual([t["name"] for t in got["by_technology"]], [t["companyName"] for t in page["byTechnology"]])
    for g, p in zip(got["by_technology"], page["byTechnology"]):
        _ratio_keys(case, g, p, g["name"])
    for a, b in (("quote_to_order_ratio_ex_tax", "quoteToOrderRatioExTax"), ("quote_to_order_ratio_inc_tax", "quoteToOrderRatioIncTax"),
                 ("order_to_quote_ratio_ex_tax", "conversionRateExTax"), ("order_to_quote_ratio_inc_tax", "conversionRateIncTax")):
        case.assertAlmostEqual(got["change_percent"][a], page["pctChange"][b], places=6)


def _random_pos(rng, n):
    return [{"supplierId": f"s{rng.randint(1, 4)}", "companyName": f"Supplier {rng.randint(1, 4)}", "selectedProcess": rng.choice([None, 1, 2, 3, 99]),
             "quotationId": rng.choice([None, "q1", "q2", "q3"]), "createdAt": datetime(2026, rng.randint(1, 12), rng.randint(1, 28)),
             "totalAmount": rng.choice([0, 100, 250.5, 1234.56, 99999.99])} for _ in range(n)]


@unittest.skipUnless(_NODE, "node is needed to run the dashboard's own code")
class SectionsMatchDashboardCode(unittest.TestCase):
    def test_random_conversion(self):
        rng = random.Random(20261222)
        for case in range(40):
            rows, prev, *_ = _random_world(rng)
            with self.subTest(case=case):
                _compare_conversion(self, rows, prev)

    def test_hand_worked_conversion(self):
        co = {"_id": "c1", "companyName": "Acme", "taxes": 10}
        order = {"_id": "o1", "createdAt": datetime(2026, 5, 1), "quoteSelectedShipMethod": 1, "shippingCharge": 0, "orderCertificationsCost": 0, "companyInfo": co,
                 "quoteId": {"partsData": [{"price1": 100, "Qty": 2}], "selectedProcess": 1}}
        quote = {"partsData": [{"price1": 100, "Qty": 20, "tax1": 10}], "selectedProcess": 1, "companyInfo": co}
        got = sales_conversion([quote], [order])["summary"]
        self.assertEqual((got["sent_quotes_ex_tax"], got["sales_orders_ex_tax"], got["quote_to_order_ratio_ex_tax"], got["order_to_quote_ratio_ex_tax"]), (2000, 200, 1000, 10))
        self.assertAlmostEqual(got["sent_quotes_inc_tax"], 2200)

    def test_random_purchase_spend(self):
        rng = random.Random(7)
        names = {"q1": {"companyName": "Acme"}, "q2": {"companyName": "Beta"}}
        for case in range(40):
            pos = _random_pos(rng, rng.randint(0, 25))
            page = _run_page(pos=pos, quoteCustomers=names)["purchase"]
            got = purchase_spend_summary(pos, {k: v["companyName"] for k, v in names.items()})
            with self.subTest(case=case):
                s, p = got["summary"], page["summary"]
                self.assertAlmostEqual(s["total_spend"], p["totalSpend"], places=4)
                self.assertEqual((s["purchase_orders"], s["active_suppliers"]), (p["orderCount"], p["activeSuppliers"]))
                self.assertAlmostEqual(s["average_po_value"], p["avgOrderValue"], places=4)
                for g_key, p_key in (("by_supplier", "spendsBySupplier"), ("by_customer", "spendsByCustomer"), ("by_technology", "spendsByTechnology")):
                    self.assertEqual([(r["name"], r["purchase_orders"]) for r in got[g_key]], [(r["companyName"], r["orderCount"]) for r in page[p_key]], g_key)
                    for g, q in zip(got[g_key], page[p_key]):
                        self.assertAlmostEqual(g["total_spend"], q["totalSpend"], places=4)
                self.assertEqual([m["month"] for m in got["monthly_trend"]], [m["period"] for m in page["spendTrend"]])
                for g, q in zip(got["monthly_trend"], page["spendTrend"]):
                    self.assertAlmostEqual(g["total_spend"], q["totalSpend"], places=4)

    def test_change_figure_is_the_dashboards(self):
        self.assertEqual(_change_percent(150, 100), 50)
        self.assertEqual(_change_percent(10, 0), 100)
        self.assertEqual(_change_percent(0, 0), 0)


class ReviewFixes(unittest.TestCase):
    def test_a_year_earlier_is_the_dashboards_date(self):
        """Review: "same dates last year" moved the 29th-31st back to the 28th (31 Dec 2026 was compared with 28 Dec 2025)."""
        from services.analytics_tools import _year_earlier
        days = [datetime(2026, 12, 31), datetime(2026, 1, 1), datetime(2024, 2, 29), datetime(2026, 3, 31), datetime(2025, 8, 30)]
        if _NODE:
            js = "const ds=JSON.parse(process.argv[1]);console.log(JSON.stringify(ds.map(s=>{const d=new Date(s);d.setFullYear(d.getFullYear()-1);return d.toISOString().slice(0,10)})))"
            out = subprocess.run([_NODE, "-e", js, json.dumps([d.strftime("%Y-%m-%d") for d in days])], capture_output=True, text=True, env={**os.environ, "TZ": "UTC"})
            want = json.loads(out.stdout)
        else:
            want = ["2025-12-31", "2025-01-01", "2023-03-01", "2025-03-31", "2024-08-30"]
        self.assertEqual([_year_earlier(d).strftime("%Y-%m-%d") for d in days], want)

    def test_the_purchase_trend_shows_every_month(self):
        """Review: the trend was cut to the top_n row limit (10), so a full year showed January to October only."""
        from unittest import mock
        from services import analytics_tools as at
        pos = [{"supplierId": "s1", "companyName": "A", "selectedProcess": 1, "quotationId": None, "createdAt": datetime(2026, m, 5), "totalAmount": 100.0}
               for m in range(1, 13)]
        with mock.patch.object(at, "get_analytics_db", return_value={}), mock.patch.object(at, "get_sc_analytics_db", return_value={}), \
             mock.patch.object(at, "get_org_currency", return_value={"currency": "INR"}), \
             mock.patch.object(at, "_purchase_order_rows", side_effect=[pos, []]), mock.patch.object(at, "_sent_quote_rows", return_value=[]), \
             mock.patch.object(at, "_spend_rows", return_value=[]), mock.patch.object(at, "_quote_turnaround_days", return_value=0.0), \
             mock.patch.object(at, "_invoice_settlement_days", return_value=0.0), mock.patch.object(at, "_bill_settlement_days", return_value=0.0):
            r = at.get_spend_dashboard_sections(start_date="2026-01-01", end_date="2026-12-31", top_n=10)
        self.assertNotIn("error", r)
        self.assertEqual([m["month"] for m in r["purchase_spend"]["monthly_trend"]], [f"2026-{m:02d}" for m in range(1, 13)])


class TimingQueriesAreTheControllers(unittest.TestCase):
    """The three timing pipelines, run on stand-in collections that record what they are asked."""
    class _Coll:
        def __init__(self):
            self.pipeline = None

        def aggregate(self, pipeline):
            self.pipeline = pipeline
            return iter([{"avgDays": 2.5}])

    def test_each_pipeline_filters_and_averages_like_its_controller(self):
        db = {"quotes": self._Coll(), "invoices": self._Coll()}
        sc = {"bills": self._Coll()}
        cond = {"$gte": datetime(2026, 1, 1), "$lte": datetime(2026, 12, 21)}
        self.assertEqual(_quote_turnaround_days(db, cond, None, None), 2.5)
        self.assertEqual(_invoice_settlement_days(db, cond, None, None), 2.5)
        self.assertEqual(_bill_settlement_days(sc, cond, None, None, None), 2.5)
        q = db["quotes"].pipeline[0]["$match"]["$and"]
        self.assertIn({"isSent": True}, q)
        self.assertIn({"quotationSentDate": {"$exists": True, "$ne": None}}, q)
        self.assertIn({"quoteCreatedAt": cond}, q)
        i = db["invoices"].pipeline[0]["$match"]["$and"]
        self.assertIn({"isPaid": True}, i)
        self.assertIn({"paymentDate": {"$exists": True, "$ne": None}}, i)
        self.assertIn({"createdAt": cond}, i)
        self.assertEqual(db["invoices"].pipeline[-2]["$project"]["daysToPay"]["$divide"][0]["$max"][1]["$subtract"][1], {"$ifNull": ["$sentDate", "$createdAt"]})
        b = sc["bills"].pipeline[0]["$match"]["$and"]
        self.assertIn({"isPaid": True}, b)
        self.assertIn({"remittanceDate": {"$exists": True, "$ne": None}}, b)
        self.assertEqual(sc["bills"].pipeline[-2]["$project"]["daysToPay"]["$divide"][0]["$max"][1]["$subtract"], ["$remittanceDate", "$createdAt"])

    def test_purchase_orders_skip_cancelled_and_need_a_supplier(self):
        sc = {"purchaseorders": self._Coll()}
        cond = {"$gte": datetime(2026, 1, 1), "$lte": datetime(2026, 12, 21)}
        _purchase_order_rows(sc, cond, None, None, None)
        p = sc["purchaseorders"].pipeline
        self.assertEqual(p[0]["$match"]["$and"], [{"status": {"$ne": "Cancelled"}}, {"createdAt": cond}])
        self.assertEqual(p[1]["$lookup"]["from"], "suppliercompanies")
        self.assertEqual(p[2], {"$unwind": "$supplierInfo"})  # a PO without a supplier company is dropped, as in the controller


@unittest.skipUnless(_NODE, "node is needed to run the dashboard's own code")
class SectionsOnLiveRecords(unittest.TestCase):
    cond = {"$gte": datetime(2026, 1, 1), "$lte": datetime(2026, 12, 21)}

    def test_live_conversion_agrees_with_the_dashboard_code(self):
        from services.analytics_tools import get_analytics_db
        db = get_analytics_db()
        orders = _spend_rows(db, self.cond, None, None)
        quotes = _sent_quote_rows(db, self.cond, None, None)
        if not orders and not quotes:
            self.skipTest("no records here")
        page = _run_page(quotes=quotes, checkouts=orders)["conversion"]
        got = sales_conversion(quotes, orders)
        _ratio_keys(self, got["summary"], page["summary"], "summary")
        self.assertEqual([c["name"] for c in got["by_customer"]], [c["companyName"] for c in page["byCustomer"]])

    def test_live_purchase_spend_and_timing_agree_with_the_dashboard_code(self):
        from services.analytics_tools import get_analytics_db, get_sc_analytics_db
        db, sc = get_analytics_db(), get_sc_analytics_db()
        pos = _purchase_order_rows(sc, self.cond, None, None, None)
        quotes = {str(q["_id"]): q for q in db["quotes"].aggregate([{"$match": {"_id": {"$in": [p["quotationId"] for p in pos if p.get("quotationId")]}}},
                                                                    {"$lookup": {"from": "users", "localField": "userId", "foreignField": "_id", "as": "userInfo"}}, {"$unwind": "$userInfo"},
                                                                    {"$lookup": {"from": "companies", "localField": "userInfo.companySiteId", "foreignField": "_id", "as": "companyInfo"}},
                                                                    {"$unwind": {"path": "$companyInfo", "preserveNullAndEmptyArrays": True}}])}
        names = {k: {"companyName": (v.get("companyInfo") or {}).get("companyName") or "Individual Customer"} for k, v in quotes.items()}
        # the page's timing maths on the raw records the controllers' filters select
        qt = list(db["quotes"].find({"isSent": True, "quotationSentDate": {"$exists": True, "$ne": None}, "quoteCreatedAt": self.cond}, {"quotationSentDate": 1, "quoteCreatedAt": 1}))
        it = list(db["invoices"].find({"isPaid": True, "paymentDate": {"$exists": True, "$ne": None}, "createdAt": self.cond}, {"paymentDate": 1, "sentDate": 1, "createdAt": 1}))
        bt = list(sc["bills"].find({"isPaid": True, "remittanceDate": {"$exists": True, "$ne": None}, "createdAt": self.cond}, {"remittanceDate": 1, "createdAt": 1, "purchaseOrderId": 1}))
        have = {x["_id"] for x in sc["purchaseorders"].find({"_id": {"$in": [x.get("purchaseOrderId") for x in bt]}}, {"_id": 1})}
        bt = [x for x in bt if x.get("purchaseOrderId") in have]  # the controller's join drops a bill whose purchase order is missing
        page = _run_page(pos=pos, quoteCustomers=names, quotesTiming=qt, invoicesTiming=it, billsTiming=bt)
        got = purchase_spend_summary(pos, {k: v["companyName"] for k, v in names.items()})
        self.assertAlmostEqual(got["summary"]["total_spend"], page["purchase"]["summary"]["totalSpend"], places=4)
        self.assertEqual(got["summary"]["purchase_orders"], page["purchase"]["summary"]["orderCount"])
        # the tool's own timing queries, against the page's averages (only for a plain period, no customer or supplier filter)
        self.assertAlmostEqual(_quote_turnaround_days(db, self.cond, None, None), page["timing"]["avgQuoteSentDays"], places=6)
        self.assertAlmostEqual(_invoice_settlement_days(db, self.cond, None, None), page["timing"]["avgInvoicePaidDays"], places=6)
        self.assertAlmostEqual(_bill_settlement_days(sc, self.cond, None, None, None), page["timing"]["avgBillPaidDays"], places=6)

    def test_the_tool_reports_every_section(self):
        r = get_spend_dashboard_sections(start_date="2026-01-01", end_date="2026-12-21")
        self.assertNotIn("error", r)
        for k in ("purchase_spend", "sales_conversion", "process_timing"):
            self.assertIn(k, r)
        self.assertIn("note", get_spend_dashboard_sections(company="no-such-customer-zz"))
        self.assertIn("note", get_spend_dashboard_sections(supplier="no-such-supplier-zz"))
        self.assertIn("excluding tax", r["definition"])  # the page labels purchase figures excluding tax; the chat once called them inc. tax


if __name__ == "__main__":
    unittest.main()
