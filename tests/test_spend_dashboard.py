"""ERP Spend Dashboard: customer spend, monthly trend, change against the previous period and gross profit must equal the
dashboard's own code. tests/page_parity/spend_dashboard.js holds that code copied from the ERP; the same records go through it and
the Python port, on random messy orders and on the live records."""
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
    _js_num, erp_order_total, get_spend_and_margin_report, gross_profit_rows, spend_summary,
)

_HARNESS = Path(__file__).parent / "page_parity" / "spend_dashboard.js"
_NODE = shutil.which("node")


def _json(o):
    if isinstance(o, datetime):
        return o.strftime("%Y-%m-%dT%H:%M:%S.") + f"{o.microsecond // 1000:03d}Z"
    return str(o)


def _run_page(checkouts, prev, expenses, pos_js, tax_mode):
    with tempfile.TemporaryDirectory() as tmp:
        f = Path(tmp) / "in.json"
        f.write_text(json.dumps({"checkouts": checkouts, "prevCheckouts": prev, "expenses": expenses, "pos": pos_js, "taxMode": tax_mode, "period": "monthly"}, default=_json), encoding="utf-8")
        out = subprocess.run([_NODE, str(_HARNESS), str(f)], capture_output=True, text=True, timeout=120, env={**os.environ, "TZ": "UTC"})
    if out.returncode != 0:
        raise RuntimeError(out.stderr[-600:])
    return json.loads(out.stdout.strip().splitlines()[-1])


def _compare(case, rows, prev, expenses, pos, offers):
    pos_js = [{**p, "supplierRfqOfferId": offers.get(str(p.get("supplierRfqOfferId")))} for p in pos]
    for mode in ("exTax", "incTax"):
        page = _run_page(rows, prev, expenses, pos_js, mode)
        if mode == "exTax":
            got = spend_summary(rows, prev)
            s = page["summary"]
            case.assertAlmostEqual(got["spend_ex_tax"], s["totalSpend"], places=4)
            case.assertAlmostEqual(got["spend_inc_tax"], s["totalSpendIncTax"], places=4)
            case.assertEqual(got["orders"], s["orderCount"])
            case.assertEqual(got["active_customers"], s["activeCustomers"])
            case.assertAlmostEqual(got["change_percent_ex_tax"], s["percentageChange"], places=6)
            case.assertAlmostEqual(got["change_percent_inc_tax"], s["percentageChangeIncTax"], places=6)
            case.assertEqual([(c["company"], c["orders"]) for c in got["by_customer"]], [(c["companyName"], c["orderCount"]) for c in page["spendsByCustomer"]])
            for g, p in zip(got["by_customer"], page["spendsByCustomer"]):
                case.assertAlmostEqual(g["spend_ex_tax"], p["totalExTax"], places=4)
                case.assertAlmostEqual(g["spend_inc_tax"], p["totalIncTax"], places=4)
            case.assertEqual([t["month"] for t in got["trend"]], [t["period"] for t in page["spendTrend"]])
            for g, p in zip(got["trend"], page["spendTrend"]):
                case.assertAlmostEqual(g["spend_ex_tax"], p["totalSpend"], places=4)
                case.assertEqual(g["orders"], p["orderCount"])
        gp = gross_profit_rows(rows, expenses, pos, offers, mode == "exTax")
        case.assertEqual([r["company"] for r in gp], [r["companyName"] for r in page["gpRows"]])
        for g, p in zip(gp, page["gpRows"]):
            for a, b in (("order_value", "soValue"), ("supplier_po_cost", "poValue"), ("external_process_cost", "extProcessValue"),
                         ("logistics_cost", "logisticsValue"), ("total_cost", "totalCost"), ("gross_profit", "gp"), ("gross_profit_percent", "gpPct")):
                case.assertAlmostEqual(g[a], p[b], places=4, msg=f"{mode} {g['company']} {a}")


def _num(rng, lo=0, hi=2000):
    return rng.choice([None, 0, "0", rng.randint(lo, hi), str(rng.randint(lo, hi)), rng.randint(lo, hi) + 0.5, ""])


def _random_world(rng):
    companies = [{"_id": f"c{i}", "companyName": f"Company {i}", "taxes": rng.choice([0, 5, 18, "12", None]), "taxes2": rng.choice([0, 0, 9, "2.5"]), "taxesLabel": "GST"}
                 for i in range(rng.randint(1, 4))]

    def order(i, base):
        parts = rng.choice([None, [], [{"price1": _num(rng), "price2": _num(rng), "price3": _num(rng), "Qty": rng.choice([None, 0, 1, 5, "3"]),
                                        "tax1": rng.choice([None, 0, 5, 18, "12"]), "tax2": rng.choice([None, 0, 9])} for _ in range(rng.randint(1, 4))]])
        quote = {"partsData": parts, "price1": _num(rng), "price2": _num(rng), "price3": _num(rng), "shippingCharge1": _num(rng, 0, 100), "shippingCharge2": _num(rng, 0, 100),
                 "shippingCharge3": _num(rng, 0, 100), "orderCertificationsCost": _num(rng, 0, 100), "certificationTax1": rng.choice([None, 0, 12]), "certificationTax2": rng.choice([None, 0, 6]),
                 "shippingTax1": rng.choice([None, 0, 5, "18"]), "shippingTax2": rng.choice([None, 0, 9]), "selectedProcess": rng.choice([1, 2])}
        co = rng.choice(companies + [None])
        return {"_id": f"o{base}{i}", "createdAt": datetime(2026, rng.randint(1, 12), rng.randint(1, 28), rng.randint(0, 23)), "quoteSelectedShipMethod": rng.choice([1, 2, 3, 1, 2, None]),
                "shippingCharge": rng.choice([None, None, 0, 20, "35"]), "orderCertificationsCost": rng.choice([None, None, 0, 40]), "orderRefId": f"S{i}",
                "companyInfo": co, "quoteId": quote}
    rows = [order(i, "a") for i in range(rng.randint(1, 14))]
    prev = [order(i, "p") for i in range(rng.randint(0, 8))]
    expenses = [{"salesOrderId": r["_id"], "expenseCategory": rng.choice(["EXTERNAL_PROCESS", "LOGISTICS", "OTHER"]), "expenseType": "x", "refNumber": "r",
                 "date": None, "amount": rng.choice([None, 0, 120, "75", 40.5]), "amountWithTax": rng.choice([None, 0, 140, "90"])} for r in rows for _ in range(rng.randint(0, 3))]
    offers, pos = {}, []
    for r in rows:
        for _ in range(rng.randint(0, 2)):
            oid = f"f{len(offers)}"
            offers[oid] = {"partsData": [{"price": rng.choice([None, 10, "20"]), "qty": rng.choice([None, 2, "5"]), "isPartSelected": rng.choice([None, True, False]), "isDeleted": rng.choice([None, False, True])}
                                         for _ in range(rng.randint(0, 3))]}
            pos.append({"_id": f"p{len(pos)}", "salesOrderId": r["_id"], "totalAmount": rng.choice([None, 0, 100, 400, "250"]), "adjustmentValue": rng.choice([None, 0, 15, -20]), "supplierRfqOfferId": oid})
    return rows, prev, expenses, pos, offers


@unittest.skipUnless(_NODE, "node is needed to run the dashboard's own code")
class SpendMatchesDashboardCode(unittest.TestCase):
    def test_hand_worked_order(self):
        quote = {"partsData": [{"price1": 100, "Qty": 2, "tax1": 10}], "shippingTax1": 5}
        self.assertEqual(erp_order_total(quote, 1, 0, 0, 20), 220)       # 200 parts + 20 shipping
        self.assertAlmostEqual(erp_order_total(quote, 1, 1, 0, 20), 241)  # + 10% on parts (20) + 5% on shipping (1)
        self.assertEqual(erp_order_total({"partsData": []}, 1, 0, 0, 20), 0)  # no parts: nothing, even with shipping
        self.assertEqual(erp_order_total({"price1": 500}, 1, 0, None, None), 500)  # no parts list: the quote price
        self.assertEqual(_js_num("12"), 12)
        self.assertEqual(_js_num("abc"), 0)

    def test_hand_worked_gross_profit(self):
        row = {"_id": "o1", "createdAt": datetime(2026, 11, 10), "quoteSelectedShipMethod": 1, "shippingCharge": 20, "orderCertificationsCost": 0,
               "companyInfo": {"_id": "c1", "companyName": "Acme", "taxes": 10}, "quoteId": {"partsData": [{"price1": 100, "Qty": 2, "tax1": 10}], "shippingTax1": 5}}
        offers = {"f1": {"partsData": [{"price": 10, "qty": 20}, {"price": 5, "qty": 2, "isPartSelected": False}]}}
        pos = [{"salesOrderId": "o1", "totalAmount": 300, "adjustmentValue": 0, "supplierRfqOfferId": "f1"}]
        exp = [{"salesOrderId": "o1", "expenseCategory": "LOGISTICS", "amount": 50, "amountWithTax": 59}]
        r = gross_profit_rows([row], exp, pos, offers, True)[0]
        self.assertEqual((r["order_value"], r["supplier_po_cost"], r["logistics_cost"], r["gross_profit"]), (220, 200, 50, -30))

    def test_random_orders(self):
        rng = random.Random(20261221)
        for case in range(40):
            rows, prev, expenses, pos, offers = _random_world(rng)
            with self.subTest(case=case):
                _compare(self, rows, prev, expenses, pos, offers)


class PurchaseOrdersAreFoundByStringId(unittest.TestCase):
    """Supply Chain stores a purchase order's salesOrderId as a String. On dev the first version asked with ObjectIds, found no
    purchase orders and reported a zero cost, so this runs the tool against stand-in databases that behave like that data."""

    def test_the_tool_asks_for_purchase_orders_with_string_ids_and_counts_their_cost(self):
        from unittest import mock

        from bson import ObjectId

        import services.analytics_tools as at

        oid = ObjectId()
        order = {"_id": oid, "createdAt": datetime(2026, 11, 10), "quoteSelectedShipMethod": 1, "shippingCharge": 20, "orderCertificationsCost": 0,
                 "companyInfo": {"_id": ObjectId(), "companyName": "Acme", "taxes": 0}, "quoteId": {"partsData": [{"price1": 100, "Qty": 2}]}}

        class _Cursor(list):
            pass

        class _Coll:
            def __init__(self, docs, strict_key=None):
                self.docs, self.strict_key = docs, strict_key

            def aggregate(self, pipeline):
                return [order]

            def find(self, flt=None, proj=None):
                flt = flt or {}
                if self.strict_key and self.strict_key in flt:  # a string-typed field only matches strings, like the real data
                    wanted = set(flt[self.strict_key]["$in"])
                    return _Cursor(d for d in self.docs if d.get(self.strict_key) in wanted)
                if "_id" in flt:
                    return _Cursor(d for d in self.docs if d["_id"] in set(flt["_id"]["$in"]))
                return _Cursor(self.docs)

            def find_one(self, *a, **k):
                return None

        erp = {"checkouts": _Coll([order]), "sales_order_expenses": _Coll([]), "companies": _Coll([])}
        offer_id = ObjectId()
        sc = {"purchaseorders": _Coll([{"_id": ObjectId(), "salesOrderId": str(oid), "totalAmount": 150, "adjustmentValue": 0, "supplierRfqOfferId": offer_id}], "salesOrderId"),
              "supplierrfqoffers": _Coll([{"_id": offer_id, "partsData": [{"price": 10, "qty": 5}]}])}
        with mock.patch.object(at, "get_analytics_db", return_value=erp), mock.patch.object(at, "get_sc_analytics_db", return_value=sc), mock.patch.object(at, "get_org_currency", return_value={"symbol": "x"}):
            r = at.get_spend_and_margin_report(start_date="2026-01-01", end_date="2026-12-31")
        self.assertEqual(r["gross_profit"]["ex_tax"]["total_cost"], 50)   # the 5 x 10 selected parts, below the PO total of 150
        self.assertEqual(r["gross_profit"]["ex_tax"]["gross_profit"], 220 - 50)


class SpendQueryMatchesTheErpPipeline(unittest.TestCase):
    """The database query is the one part the copied code cannot test, so it is checked against the ERP's own pipeline shape."""

    def test_the_query_filters_and_joins_like_getytdspenddata(self):
        from bson import ObjectId
        from services.analytics_tools import _spend_rows

        seen = {}

        class _Coll:
            def aggregate(self, pipeline):
                seen["p"] = pipeline
                return []

        _spend_rows({"checkouts": _Coll()}, {"$gte": datetime(2026, 1, 1), "$lte": datetime(2026, 2, 1)}, ObjectId(), 2)
        p = seen["p"]
        self.assertEqual(p[0], {"$match": {"status": {"$nin": ["cancelled", "refunded"]}, "createdAt": {"$gte": datetime(2026, 1, 1), "$lte": datetime(2026, 2, 1)}}})
        self.assertEqual([next(iter(x)) for x in p[1:]], ["$lookup", "$unwind", "$lookup", "$unwind", "$lookup", "$unwind", "$match"])
        self.assertEqual([x["$lookup"]["from"] for x in p if "$lookup" in x], ["users", "companies", "quotes"])
        self.assertEqual(p[4]["$unwind"], {"path": "$companyInfo", "preserveNullAndEmptyArrays": True})  # a customer without a company still counts
        self.assertEqual(set(p[-1]["$match"]), {"companyInfo._id", "quoteId.selectedProcess"})


@unittest.skipUnless(_NODE, "node is needed to run the dashboard's own code")
class SpendOnLiveRecords(unittest.TestCase):
    def test_live_orders_agree_with_the_dashboard_code(self):
        from services.analytics_tools import _spend_rows, get_analytics_db, get_sc_analytics_db
        db = get_analytics_db()
        rows = _spend_rows(db, {"$gte": datetime(2026, 1, 1), "$lt": datetime(2027, 1, 1)}, None, None)
        prev = _spend_rows(db, {"$gte": datetime(2025, 1, 1), "$lte": datetime(2026, 1, 1)}, None, None)
        if not rows:
            self.skipTest("no orders here")
        ids = [r["_id"] for r in rows]
        expenses = list(db["sales_order_expenses"].find({"salesOrderId": {"$in": ids}}, {"salesOrderId": 1, "expenseCategory": 1, "amount": 1, "amountWithTax": 1}))
        sc = get_sc_analytics_db()
        pos = list(sc["purchaseorders"].find({"salesOrderId": {"$in": [str(i) for i in ids]}}, {"salesOrderId": 1, "totalAmount": 1, "adjustmentValue": 1, "supplierRfqOfferId": 1}))
        offers = {str(o["_id"]): o for o in sc["supplierrfqoffers"].find({"_id": {"$in": [p.get("supplierRfqOfferId") for p in pos]}}, {"partsData": 1})}
        _compare(self, rows, prev, expenses, pos, offers)

    def test_the_tool_matches_independent_counts(self):
        from services.analytics_tools import get_analytics_db
        db = get_analytics_db()
        r = get_spend_and_margin_report(start_date="2026-01-01", end_date="2026-12-31")
        want = db["checkouts"].count_documents({"status": {"$nin": ["cancelled", "refunded"]}, "createdAt": {"$gte": datetime(2026, 1, 1), "$lte": datetime(2026, 12, 31)}})
        self.assertLessEqual(r["spend"]["orders"], want)  # orders without a user or quote do not count, as on the dashboard
        self.assertGreater(r["gross_profit"]["orders_in_gross_profit_table"], 0)
        self.assertIn("note", get_spend_and_margin_report(company="no-such-customer-zz"))
        # the end date is excluded from spend but included in gross profit, as on the dashboard
        end = db["checkouts"].find_one({"status": {"$nin": ["cancelled", "refunded"]}}, sort=[("createdAt", -1)])["createdAt"]
        day = end.strftime("%Y-%m-%d")
        both = get_spend_and_margin_report(start_date=day, end_date=day)
        self.assertEqual(both["spend"]["orders"], 0)
        self.assertGreaterEqual(both["gross_profit"]["orders_in_gross_profit_table"], 1)


if __name__ == "__main__":
    unittest.main()


class GrossProfitTotalsCarryEveryCostLine(unittest.TestCase):
    """A dev answer gave one customer's supplier purchase order cost as the total because the totals block had no such line."""

    def test_totals_are_the_sum_over_all_customers_even_when_few_are_listed(self):
        from services.analytics_tools import get_spend_and_margin_report

        full = get_spend_and_margin_report(start_date="2000-01-01", end_date="2099-12-31", top_n=50)["gross_profit"]
        few = get_spend_and_margin_report(start_date="2000-01-01", end_date="2099-12-31", top_n=1)["gross_profit"]
        rows = [dict(r["ex_tax"], company=r["company"]) for r in full["by_customer"]]
        self.assertGreater(len(rows), 1)
        self.assertEqual(len(few["by_customer"]), 1)
        for tot in (full["ex_tax"], few["ex_tax"]):
            for key, row_key in (("supplier_po_cost", "supplier_po_cost"), ("external_process_cost", "external_process_cost"),
                                 ("logistics_cost", "logistics_cost"), ("order_value", "order_value"), ("total_cost", "total_cost")):
                self.assertAlmostEqual(tot[key], sum(r[row_key] for r in rows), delta=0.05 * len(rows), msg=key)
            self.assertAlmostEqual(tot["supplier_po_cost"] + tot["external_process_cost"] + tot["logistics_cost"], tot["total_cost"], delta=0.05)
        self.assertIn("inc_tax", full)
        self.assertIn("supplier_po_cost", full["inc_tax"])

    def test_total_purchase_order_cost_adds_every_customers_purchase_orders(self):
        from unittest import mock

        from bson import ObjectId

        import services.analytics_tools as at

        def order(name, price):
            return {"_id": ObjectId(), "createdAt": datetime(2026, 11, 10), "quoteSelectedShipMethod": 1, "shippingCharge": 0, "orderCertificationsCost": 0,
                    "companyInfo": {"_id": ObjectId(), "companyName": name, "taxes": 0}, "quoteId": {"partsData": [{"price1": price, "Qty": 1}]}}

        a, b = order("Acme", 1000), order("Bolt", 2000)

        class _Coll:
            def __init__(self, docs, strict_key=None):
                self.docs, self.strict_key = docs, strict_key

            def aggregate(self, pipeline):
                return [a, b]

            def find(self, flt=None, proj=None):
                flt = flt or {}
                if self.strict_key and self.strict_key in flt:
                    wanted = set(flt[self.strict_key]["$in"])
                    return [d for d in self.docs if d.get(self.strict_key) in wanted]
                if "_id" in flt:
                    return [d for d in self.docs if d["_id"] in set(flt["_id"]["$in"])]
                return list(self.docs)

            def find_one(self, *a, **k):
                return None

        erp = {"checkouts": _Coll([a, b]), "sales_order_expenses": _Coll([]), "companies": _Coll([])}
        o1, o2 = ObjectId(), ObjectId()
        sc = {"purchaseorders": _Coll([
            {"_id": ObjectId(), "salesOrderId": str(a["_id"]), "totalAmount": 300, "adjustmentValue": 0, "supplierRfqOfferId": o1},
            {"_id": ObjectId(), "salesOrderId": str(b["_id"]), "totalAmount": 500, "adjustmentValue": 0, "supplierRfqOfferId": o2}], "salesOrderId"),
            "supplierrfqoffers": _Coll([{"_id": o1, "partsData": [{"price": 30, "qty": 10}]}, {"_id": o2, "partsData": [{"price": 50, "qty": 10}]}])}
        with mock.patch.object(at, "get_analytics_db", return_value=erp), mock.patch.object(at, "get_sc_analytics_db", return_value=sc), mock.patch.object(at, "get_org_currency", return_value={"symbol": "x"}):
            r = at.get_spend_and_margin_report(start_date="2026-01-01", end_date="2026-12-31", top_n=1)
        rows = [x["ex_tax"] for x in r["gross_profit"]["by_customer"]]
        self.assertEqual(len(rows), 1)  # only one customer listed
        self.assertEqual(r["gross_profit"]["ex_tax"]["supplier_po_cost"], 800)  # both customers' purchase orders, not the listed one's alone
        self.assertNotEqual(r["gross_profit"]["ex_tax"]["supplier_po_cost"], rows[0]["supplier_po_cost"])
        self.assertEqual(r["gross_profit"]["ex_tax"]["total_cost"], 800)


class CustomerRowsCarryBothTaxViews(unittest.TestCase):
    """Prod: the chat showed Addverb's ex-tax gross profit (42.04M) as inc-tax because the tool gave per-customer rows ex tax only."""

    def _report(self):
        from unittest import mock
        from bson import ObjectId
        import services.analytics_tools as at

        co = ObjectId()
        o = {"_id": ObjectId(), "createdAt": datetime(2026, 11, 10), "quoteSelectedShipMethod": 1, "shippingCharge": 0, "orderCertificationsCost": 0,
             "companyInfo": {"_id": co, "companyName": "Acme", "taxes": 18}, "quoteId": {"partsData": [{"price1": 1000, "Qty": 1}]}}

        class _C:
            def __init__(self, docs):
                self.docs = docs

            def aggregate(self, p):
                return [o]

            def find(self, flt=None, proj=None):
                return list(self.docs)

            def find_one(self, *a, **k):
                return None

        exp = [{"salesOrderId": str(o["_id"]), "expenseCategory": "EXTERNAL_PROCESS", "amount": 100, "amountWithTax": 118}]
        erp = {"checkouts": _C([o]), "sales_order_expenses": _C(exp), "companies": _C([])}
        sc = {"purchaseorders": _C([]), "supplierrfqoffers": _C([])}
        with mock.patch.object(at, "get_analytics_db", return_value=erp), mock.patch.object(at, "get_sc_analytics_db", return_value=sc), mock.patch.object(at, "get_org_currency", return_value={"symbol": "x"}):
            return at.get_spend_and_margin_report(start_date="2026-01-01", end_date="2026-12-31")["gross_profit"]

    def test_each_customer_has_ex_and_inc_tax_values_for_every_line(self):
        gp = self._report()
        row = gp["by_customer"][0]
        for view in ("ex_tax", "inc_tax"):
            for line in ("order_value", "supplier_po_cost", "external_process_cost", "logistics_cost", "total_cost", "gross_profit", "gross_profit_percent"):
                self.assertIn(line, row[view], (view, line))
        self.assertEqual(row["ex_tax"]["external_process_cost"], 100)
        self.assertEqual(row["inc_tax"]["external_process_cost"], 118)       # the inc-tax view uses the amount with tax
        self.assertNotEqual(row["ex_tax"]["gross_profit"], row["inc_tax"]["gross_profit"])
        self.assertEqual(row["ex_tax"]["gross_profit"], gp["ex_tax"]["gross_profit"])    # one customer: row equals the total
        self.assertEqual(row["inc_tax"]["gross_profit"], gp["inc_tax"]["gross_profit"])


class HeadlineFiguresAreNotTakenFromTheGrossProfitTable(unittest.TestCase):
    """Prod: the chat gave 257 orders and Rs 15,98,45,100.77 as total sales; the dashboard cards say 256 and Rs 15,96,55,871.57. The gross
    profit table also counts orders created on the end date, so its figures are slightly higher and were taken for the headline."""

    def test_the_tool_names_the_gross_profit_count_as_such_and_tells_the_model_which_to_quote(self):
        import services.analytics_tools as at

        src = open(at.__file__, encoding="utf-8").read()
        self.assertIn("orders_in_gross_profit_table", src)
        self.assertNotIn('"orders": len(gp_orders)', src)
        # the definition the model reads names the headline source
        self.assertIn("HEADLINE FIGURES", src)
        self.assertIn("quote the `spend` block", src)
        self.assertIn("includes orders created on the end date", src)

    def test_the_gross_profit_block_has_no_bare_orders_count_to_mistake_for_the_headline(self):
        from unittest import mock
        from bson import ObjectId
        import services.analytics_tools as at

        def order(day, price):
            return {"_id": ObjectId(), "createdAt": datetime(2026, 11, day), "quoteSelectedShipMethod": 1, "shippingCharge": 0, "orderCertificationsCost": 0,
                    "companyInfo": {"_id": ObjectId(), "companyName": "Acme", "taxes": 0}, "quoteId": {"partsData": [{"price1": price, "Qty": 1}]}}

        early, on_end = order(10, 1000), order(30, 500)

        class _C:
            def __init__(self, docs):
                self.docs = docs

            def aggregate(self, p):
                return list(self.docs)

            def find(self, flt=None, proj=None):
                return list(self.docs)

            def find_one(self, *a, **k):
                return None

        erp = {"checkouts": _C([early, on_end]), "sales_order_expenses": _C([]), "companies": _C([])}
        sc = {"purchaseorders": _C([]), "supplierrfqoffers": _C([])}
        with mock.patch.object(at, "get_analytics_db", return_value=erp), mock.patch.object(at, "get_sc_analytics_db", return_value=sc), mock.patch.object(at, "get_org_currency", return_value={"symbol": "x"}):
            r = at.get_spend_and_margin_report(start_date="2026-11-01", end_date="2026-11-30")
        self.assertIn("orders_in_gross_profit_table", r["gross_profit"])
        self.assertNotIn("orders", r["gross_profit"])
