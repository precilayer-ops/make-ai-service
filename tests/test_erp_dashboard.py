"""ERP admin Dashboard panels must equal the dashboard's own code. tests/page_parity/erp_dashboard.js holds that code copied
from the ERP backend; the same records go through it and the Python port, on random messy records and on the live ones."""
import json
import os
import random
import shutil
import subprocess
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

from bson import ObjectId

import services.analytics_tools  # noqa: F401  (loads erp_dashboard the way the app does)
from services.erp_dashboard import CORE_PROCESS_IDS, dashboard_panels, get_erp_dashboard_summary, read_records
from services.analytics_tools import get_analytics_db

_HARNESS = Path(__file__).parent / "page_parity" / "erp_dashboard.js"
_NODE = shutil.which("node")


def _json(o):
    if isinstance(o, datetime):
        o = o.astimezone(timezone.utc) if o.tzinfo else o
        return o.strftime("%Y-%m-%dT%H:%M:%S.") + f"{o.microsecond // 1000:03d}Z"
    return str(o)


def _run_page(quotes, orders, invoices, months, years, processes, now):
    with tempfile.TemporaryDirectory() as tmp:
        f = Path(tmp) / "in.json"
        f.write_text(json.dumps({"quotes": quotes, "orders": orders, "invoices": invoices, "selectedMonths": months,
                                 "selectedYears": years, "selectedProcesses": processes, "now": _json(now)}, default=_json), encoding="utf-8")
        out = subprocess.run([_NODE, str(_HARNESS), str(f)], capture_output=True, text=True, timeout=120, env={**os.environ, "TZ": "UTC"})
    if out.returncode != 0:
        raise RuntimeError(out.stderr[-800:])
    return json.loads(out.stdout.strip().splitlines()[-1])


def _compare(case, quotes, orders, invoices, months, years, processes, now):
    page = _run_page(quotes, orders, invoices, months, years, processes, now)
    got = dashboard_panels(quotes, orders, invoices, months, years, processes, now)

    def near(a, b, msg):
        if b is None:
            case.assertTrue(a is None or a != a, msg)
        else:
            case.assertAlmostEqual(a, b, places=4, msg=msg)

    s, ps = got["orders_summary"], page["customerOrderSummaryData"]
    for k, count, inc, ex in (("quotations", "quotations", "quotationValue", "quotationValueWithoutTax"),
                              ("in_progress", "salesOrders", "inProgressValue", "inProgressValueWithoutTax"),
                              ("shipped", "shippedOrders", "shippedValue", "shippedValueWithoutTax"),
                              ("completed", "completedOrders", "completedValue", "completedValueWithoutTax"),
                              ("issues", "issueSalesOrders", "issueValue", "issueValueWithoutTax")):
        case.assertEqual(s[k][0], ps[count], k)
        near(s[k][1], ps[inc], k)
        near(s[k][2], ps[ex], k)
    for k in ("in_progress", "shipped", "completed", "issues", "quotations"):
        case.assertEqual([str(i) for i in got["ids"][k]], page["ids"][{"in_progress": "inProgress"}.get(k, k)], k)
    case.assertEqual([r["id"] for r in got["process_summary"]], [r["id"] for r in page["localProcessSelectedSummaryData"]])
    for g, p in zip(got["process_summary"], page["localProcessSelectedSummaryData"]):
        case.assertEqual(g["orders"], p["numberOfOrder"])
        near(g["value_inc_tax"], p["totalSalesValue"], g["name"])
        near(g["value_ex_tax"], p["totalSalesValueWithoutTax"], g["name"])
    c, pc = got["cedd_tracker"], page["ceddTrackerData"]
    for k, n in (("overdue", "ceddOverDue"), ("within_7_days", "lessThan7Days"), ("7_to_14_days", "lessThan14Days"), ("over_14_days", "greaterThan14Days")):
        case.assertEqual(c[k][0], pc[n], k)
        near(c[k][1], pc[n + "Value"], k)
        near(c[k][2], pc[n + "ValueWithoutTax"], k)
    lt, pl = got["lead_time_tracker"], page["leadTimeTrackerData"]
    near(lt["quotations_avg_days"], pl["quotations"], "quotation lead time")
    near(lt["sales_orders_avg_days"], pl["salesOrders"], "sales order lead time")
    for k, n in (("late_orders", "lateOrder"), ("early_orders", "earlyOrder")):
        case.assertEqual(lt[k][0], pl[n + "s"], k)
        near(lt[k][1], pl[n + "Value"], k)
        near(lt[k][2], pl[n + "ValueWithoutTax"], k)
    case.assertEqual(lt["orders_considered"], pl["totalOrdersForLateOrders"])
    for k, n in (("draft", "draft"), ("approved", "approved"), ("shipment_notified", "shipment-notified"), ("sent", "sent"), ("paid", "paid")):
        g, p = got["invoice_summary"][k], page["invoiceSummaryData"][n]
        case.assertEqual(g["count"], p["count"], k)
        near(g["total_inc_tax"], p["totalIncTax"], k)
        near(g["total_ex_tax"], p["totalExTax"], k)


def _ms_time(rng, now, spread_days):
    t = now + timedelta(days=rng.uniform(-spread_days, spread_days))
    return t.replace(microsecond=(t.microsecond // 1000) * 1000)


def _maybe(rng, value, missing_ok=True):
    """The value, null, or (as None returned with a flag) a missing field."""
    r = rng.random()
    if r < 0.1:
        return None
    if missing_ok and r < 0.2:
        return "MISSING"
    return value


def _put(d, key, value):
    if value != "MISSING":
        d[key] = value


def _random_world(rng, now):
    companies = [{"_id": ObjectId(), "companyName": f"Company {i}", "taxes": rng.choice([0, 5, 18, "12", None]), "taxes2": rng.choice([0, 9, "2.5"])}
                 for i in range(3)]

    def parts():
        return [{"_id": ObjectId(), "Qty": rng.choice([0, 1, 4, "3", None]), "price1": rng.choice([0, 100, "250.5", None]),
                 "price2": rng.choice([50, "80", None]), "price3": rng.choice([10, None]), "tax1": rng.choice([0, 18]), "tax2": rng.choice([0, 9])}
                for _ in range(rng.randint(0, 3))]

    def quote(i):
        q = {"_id": ObjectId(), "RefId": f"Q{i}", "partsData": parts(), "selectedProcess": rng.choice([1, 2, 3, 7, 10, 11, 12, "1", None]),
             "shippingCharge1": rng.choice([0, 20, None]), "orderCertificationsCost": rng.choice([0, 15, None]),
             "certificationTax1": rng.choice([0, 18]), "shippingTax1": rng.choice([0, 18]),
             "myorders": rng.choice([False, True, None]), "isCancelled": rng.choice([False, False, True]),
             "quoteCreatedAt": _ms_time(rng, now, 200)}
        _put(q, "quotationSentDate", _maybe(rng, _ms_time(rng, now, 200)) if rng.random() < 0.5 else "MISSING")
        _put(q, "updatedAt", _maybe(rng, _ms_time(rng, now, 90)) if rng.random() < 0.5 else "MISSING")
        co = rng.choice(companies + [None])
        q["userId"] = {"_id": ObjectId(), "companySiteId": ({k: co[k] for k in ("_id", "companyName", "taxes", "taxes2")} if co else {})}
        return q

    def invoice(so_parts, created):
        inv = {"_id": ObjectId(), "status": rng.choice(["draft", "approved", "sent", "paid"]), "isSent": rng.choice([True, False]),
               "isPaid": rng.choice([True, False, False]), "isShippingEmailSent": rng.choice([True, False, False]),
               "invoiceTotalAmount": rng.choice([0, 1180, "590.5", None]), "invoiceCertificationsCharge": rng.choice([0, 15, None]),
               "invoiceShippingCharge": rng.choice([0, 20, "5"]),
               "partsData": [{"partItemId": str(p["_id"]), "shippedQty": rng.choice([0, 1, 2, 3, 4, "2", None])}
                             for p in so_parts if rng.random() < 0.8]}
        _put(inv, "createdAt", created)
        for k in ("shippedDate", "deliveryDate"):
            v = rng.choice([None, "MISSING", "", _ms_time(rng, now, 40), _ms_time(rng, now, 40)])
            _put(inv, k, v)
        return inv

    quotes = [quote(i) for i in range(rng.randint(2, 12))]
    orders, invoices = [], []
    for i in range(rng.randint(2, 15)):
        q = quote(100 + i)
        co = rng.choice(companies + [None])
        o = {"_id": ObjectId(), "RefId": f"S{i}", "status": rng.choice(["inprogress", "hold", "pending", "refunded"]),
             "isCompleted": rng.choice([False, False, True]), "quoteId": q, "quoteSelectedShipMethod": rng.choice([1, 2, 3, "1"]),
             "orderCertificationsCost": rng.choice([0, 30, None]), "shippingCharge": rng.choice([0, 25, None]),
             "createdAt": _ms_time(rng, now, 200), "companyInfo": co, "userId": {"_id": ObjectId()},
             "issuesForOrder": [{"isIssueClosed": rng.choice([True, False])} for _ in range(rng.choice([0, 0, 1, 2]))]}
        if co is None:
            del o["companyInfo"]
        _put(o, "completedOn", _maybe(rng, _ms_time(rng, now, 100)) if rng.random() < 0.4 else "MISSING")
        _put(o, "shippedDate", rng.choice(["MISSING", "MISSING", None, _ms_time(rng, now, 30)]))
        _put(o, "expectedDelivery", rng.choice(["MISSING", "MISSING", None, _ms_time(rng, now, 30)]))
        # CEDDs near the bucket edges: now, today, +7 and +14 days at different times of day
        edge = rng.choice([0, 0, 7, 14, rng.uniform(-30, 30)])
        cedd = (now + timedelta(days=edge, hours=rng.choice([-30, -1, 0, 1, 30]))) if rng.random() < 0.85 else None
        if cedd is not None:
            cedd = cedd.replace(microsecond=(cedd.microsecond // 1000) * 1000)
        o["customerExpectedDeliveryDate"] = rng.choice([cedd, cedd, cedd, None]) if cedd else None
        o["invoicesForOrder"] = [invoice(q["partsData"], _ms_time(rng, now, 200)) for _ in range(rng.choice([0, 1, 1, 2]))]
        orders.append(o)
        for inv in o["invoicesForOrder"]:
            invoices.append({**inv, "salesOrderId": {"_id": o["_id"], "quoteSelectedShipMethod": o["quoteSelectedShipMethod"], "quoteId": q}})
    invoices.append({**invoice([], _ms_time(rng, now, 100)), "salesOrderId": None})
    invoices.append(invoice([], "MISSING"))
    months = sorted(rng.sample(range(12), rng.randint(1, 12)))
    years = sorted({now.year, rng.choice([now.year, now.year - 1])})
    processes = rng.choice([[-1, *CORE_PROCESS_IDS], [1], [2, 11]])
    return quotes, orders, invoices, months, years, processes


@unittest.skipUnless(_NODE, "node is not installed")
class SameAsTheDashboardCodeOnRandomRecords(unittest.TestCase):
    def test_random_records(self):
        rng = random.Random(20261223)
        for n in range(150):
            now = datetime(2026, rng.randint(1, 12), rng.randint(1, 28), rng.randint(0, 23), rng.randint(0, 59), rng.randint(0, 59),
                           rng.randint(0, 999) * 1000, tzinfo=timezone.utc)
            world = _random_world(rng, now)
            with self.subTest(case=n):
                _compare(self, *world, now)


def _live():
    try:
        get_analytics_db()["checkouts"].find_one({}, {"_id": 1})
        return True
    except Exception:  # noqa: BLE001
        return False


@unittest.skipUnless(_NODE and _live(), "node or the ERP database is not available")
class SameAsTheDashboardCodeOnLiveRecords(unittest.TestCase):
    def test_the_page_as_it_opens_and_with_filters(self):
        now = datetime.now(timezone.utc).replace(microsecond=0)
        db = get_analytics_db()
        for months, years, processes in ((list(range(12)), [now.year], [-1, *CORE_PROCESS_IDS]), ([0, 1, 2], [now.year], [1]),
                                         (list(range(12)), [now.year - 1, now.year], [-1, *CORE_PROCESS_IDS])):
            with self.subTest(months=months, years=years, processes=processes):
                _compare(self, *read_records(db, months, years, processes), months, years, processes, now)

    def test_the_tool_lists_every_overdue_order_the_tracker_counts(self):
        r = get_erp_dashboard_summary(limit=50)
        self.assertNotIn("error", r)
        overdue = next(row for row in r["cedd_all_years"] if row["row"] == "CEDD Overdue")
        self.assertEqual(len(r["cedd_overdue_orders"]), min(overdue["count"], 50))
        self.assertTrue(all(o["days_overdue"] is None or o["days_overdue"] >= 0 for o in r["cedd_overdue_orders"]))

    def test_late_orders_of_earlier_years_are_still_counted(self):
        """On 1 January the page's year filter left no overdue orders, though last year's were still open and late."""
        db, now = get_analytics_db(), datetime.now(timezone.utc)
        processes = [-1, *CORE_PROCESS_IDS]
        late = {o["_id"] for o in dashboard_panels(*read_records(db, list(range(12)), list(range(2015, now.year + 1)), processes),
                                                   [], [], processes, now)["cedd_overdue_orders"]}
        count = {y: next(row["count"] for row in get_erp_dashboard_summary(year=y)["cedd_all_years"] if row["row"] == "CEDD Overdue")
                 for y in (None, now.year - 1)}
        self.assertEqual(count, {None: len(late), now.year - 1: len(late)})


if __name__ == "__main__":
    unittest.main()
