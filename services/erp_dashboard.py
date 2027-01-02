"""The ERP admin Dashboard's panels: Orders Summary, Process Selected Summary, CEDD Tracker, Lead Time Tracker and Invoice
Summary, with the page's own rules.

A port of fetchDashboardDataForMake (ERP backend controllers/admin/index.js) and its helpers. The records are read with the
backend's own pipelines; the in-memory rules below follow the JavaScript line by line, including moment's handling of a
missing date (now) and of null (invalid). tests/page_parity/erp_dashboard.js holds the backend code itself, and
tests/test_erp_dashboard.py runs the same records through both.

The page's chart and company sales graph are not ported: get_spend_and_margin_report covers sales by customer.
"""

from __future__ import annotations

import logging
import math
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Tuple

from bson import ObjectId

from core.db import serialize_mongo
from services.analytics_tools import _js_num, _js_truthy, _order_values, classify_invoices, erp_order_total, get_analytics_db

logger = logging.getLogger(__name__)

_MISSING = object()  # a field the record does not have (JavaScript undefined); None is null
_DAY = 86400000.0
PROCESS_TYPES = [(1, "CNC Machining"), (2, "3D Printing"), (3, "Sheet Metal Fabrication"), (4, "Injection Molding/Casting"),
                 (5, "Complete Assembly"), (6, "Vacuum Casting"), (7, "Jigs and Fixtures"), (8, "Off-the-shelf parts (OEM)"),
                 (9, "3D Printing"), (10, "CNC Machining"), (11, "Others"), (12, "Reverse Engineering")]
CORE_PROCESS_IDS = [1, 2, 3, 4, 5, 6, 11, 12]  # the page's process filter offers these, all ticked, plus "All Processes" (-1)
_MONTHS = ["january", "february", "march", "april", "may", "june", "july", "august", "september", "october", "november", "december"]


# ── JavaScript and moment semantics ────────────────────────────────────────────────────────────────────────────────────

def _get(d: Any, key: str) -> Any:
    return d.get(key, _MISSING) if isinstance(d, dict) else _MISSING


def _to_number(v: Any) -> float:
    """JavaScript Number(v) (NaN for text that is not a number)."""
    if v is _MISSING:
        return math.nan
    if v is None or isinstance(v, bool):
        return float(v or 0)
    if isinstance(v, (int, float)):
        return float(v)
    if isinstance(v, str):
        s = v.strip()
        if not s:
            return 0.0
        try:
            return float(s)
        except ValueError:
            return math.nan
    return math.nan


def _key(v: Any) -> str:
    """The property name JavaScript makes of a value used as an object key."""
    if v is _MISSING:
        return "undefined"
    if v is None:
        return "null"
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, float) and v.is_integer():
        return str(int(v))
    return str(v)


def _ms(v: Any, now: float) -> float:
    """moment(v).valueOf(): a missing date is now, null or an unreadable one is invalid (NaN)."""
    if v is _MISSING:
        return now
    if v is None:
        return math.nan
    if isinstance(v, datetime):
        return (v if v.tzinfo else v.replace(tzinfo=timezone.utc)).timestamp() * 1000.0
    if isinstance(v, bool):
        return math.nan
    if isinstance(v, (int, float)):
        return float(v)
    if isinstance(v, str):
        try:
            d = datetime.fromisoformat(v.strip().replace("Z", "+00:00"))
        except ValueError:
            return math.nan
        return (d if d.tzinfo else d.replace(tzinfo=timezone.utc)).timestamp() * 1000.0
    return math.nan


def _ok(*ts: float) -> bool:
    return not any(math.isnan(t) for t in ts)


def _day_start(t: float) -> float:
    return math.floor(t / _DAY) * _DAY


def _day_end(t: float) -> float:
    return _day_start(t) + _DAY - 1


def _diff_days(a: float, b: float) -> float:
    """moment(a).diff(b, "days"): whole days, cut toward zero."""
    if not _ok(a, b):
        return math.nan
    d = (a - b) / _DAY
    return float(math.ceil(d) if d < 0 else math.floor(d))


def _after_day(a: float, b: float) -> bool:  # moment(a).isAfter(b, "day")
    return _ok(a, b) and b < _day_start(a)


def _before_day(a: float, b: float) -> bool:  # moment(a).isBefore(b, "day")
    return _ok(a, b) and _day_end(a) < b


def _same_day(a: float, b: float) -> bool:  # moment(a).isSame(b, "day")
    return _ok(a, b) and _day_start(a) <= b <= _day_end(a)


def _js_round(x: float) -> Optional[float]:
    """Math.round; NaN (null in the page's data) is None."""
    return None if math.isnan(x) else float(math.floor(x + 0.5))


# ── the page's rules ───────────────────────────────────────────────────────────────────────────────────────────────────

def _open_issue(o: Dict[str, Any]) -> bool:
    issues = o.get("issuesForOrder") or []
    return len(issues) > 0 and any(not _js_truthy(i.get("isIssueClosed")) for i in issues)


def _live(o: Dict[str, Any]) -> bool:
    return o.get("status") not in ("refunded", "cancelled")


def _not_all_invoiced(o: Dict[str, Any]) -> bool:
    """The in-progress quantity check: a line not fully shipped on invoices, or an invoice neither shipped nor delivered."""
    avail: Dict[str, Any] = {}
    parts = _get(_get(o, "quoteId"), "partsData")
    for li in parts if isinstance(parts, list) else []:
        avail[_key(_get(li, "_id"))] = _get(li, "Qty")
    invoices = o.get("invoicesForOrder") or []
    for inv in invoices:
        lines = _get(inv, "partsData")
        for li in lines if isinstance(lines, list) else []:
            k = _key(_get(li, "partItemId"))
            have = avail.get(k, _MISSING)
            shipped = _get(li, "shippedQty")
            avail[k] = (_to_number(have) if have is not _MISSING and _js_truthy(have) else 0.0) - \
                       (_to_number(shipped) if shipped is not _MISSING and _js_truthy(shipped) else 0.0)
    all_invoiced = all(isinstance(v, (int, float)) and not isinstance(v, bool) and v == 0 for v in avail.values())
    return not all_invoiced or any(not _js_truthy(i.get("shippedDate")) and not _js_truthy(i.get("deliveryDate")) for i in invoices)


def order_rows(orders: List[Dict[str, Any]]) -> Dict[str, List[Dict[str, Any]]]:
    """The Orders Summary's order rows: in progress, shipped, completed and with an open issue."""
    completed = [o for o in orders if _live(o) and _js_truthy(o.get("isCompleted")) and o.get("issuesForOrder") is not None
                 and not _open_issue(o)]
    in_progress = [o for o in orders if _live(o) and not _js_truthy(o.get("isCompleted")) and not _js_truthy(o.get("expectedDelivery"))
                   and not _js_truthy(o.get("shippedDate")) and not _open_issue(o)]
    shipped = []
    for o in orders:
        invs = o.get("invoicesForOrder") or []
        own = _live(o) and not _js_truthy(o.get("expectedDelivery")) and _js_truthy(o.get("shippedDate")) and not _open_issue(o)
        by_invoice = (len(invs) > 0 and any(_js_truthy(i.get("shippedDate")) for i in invs)
                      and not all(_js_truthy(i.get("deliveryDate")) for i in invs))
        if (own or by_invoice) and not _js_truthy(o.get("isCompleted")):
            shipped.append(o)
    return {"in_progress": [o for o in in_progress if _not_all_invoiced(o)], "shipped": shipped, "completed": completed,
            "issues": [o for o in orders if _open_issue(o)]}


def _quote_values(q: Dict[str, Any]) -> Tuple[float, float]:
    co = _get(q.get("userId"), "companySiteId")
    co = co if isinstance(co, dict) else {}
    taxes = sum(1 for t in (co.get("taxes"), co.get("taxes2")) if _js_num(t) > 0)
    return erp_order_total(q, 1, taxes, None, None), erp_order_total(q, 1, 0, None, None)


def _price_by_ship_method(part: Dict[str, Any], method: Any) -> float:
    m = _to_number(method)
    return _js_num(part.get("price1") if m == 1 else part.get("price2") if m == 2 else part.get("price3"))


def _invoice_totals(invoices: List[Dict[str, Any]]) -> Dict[str, float]:
    inc = ex = 0.0
    for inv in invoices:
        inc += _js_num(inv.get("invoiceTotalAmount"))
        cert, ship = inv.get("invoiceCertificationsCharge"), inv.get("invoiceShippingCharge")
        sub = _to_number(cert if _js_truthy(cert) else 0) + _to_number(ship if _js_truthy(ship) else 0)
        so = inv.get("salesOrderId")
        so = so if isinstance(so, dict) else {}
        parts = _get(_get(so, "quoteId"), "partsData")
        parts = parts if isinstance(parts, list) and parts else []
        lines = inv.get("partsData") or []
        items = 0.0
        for part in parts:
            pid = _get(part, "_id")
            target = _MISSING if pid is _MISSING or pid is None else _key(pid)
            match = next((li for li in lines if (_get(li, "partItemId") is _MISSING if target is _MISSING
                                                 else isinstance(_get(li, "partItemId"), str) and li["partItemId"] == target)), None)
            qty = _get(match, "shippedQty") if match is not None else _MISSING
            items += _price_by_ship_method(part, so.get("quoteSelectedShipMethod")) * (
                _to_number(qty) if qty is not _MISSING and _js_truthy(qty) else 0.0)
        ex += items + sub
    return {"count": len(invoices), "total_inc_tax": inc, "total_ex_tax": ex}


def dashboard_panels(quotes: List[Dict[str, Any]], orders: List[Dict[str, Any]], invoices: List[Dict[str, Any]],
                     months: List[int], years: List[int], processes: List[int], now: datetime) -> Dict[str, Any]:
    """The five panels from the records the backend's pipelines return. months are 0-11 like the page."""
    now_ms = _ms(now, 0.0)
    rows = order_rows(orders)
    active_quotes = [q for q in quotes if not _js_truthy(q.get("myorders"))
                     and (now_ms - _ms(_get(q, "updatedAt"), now_ms)) / _DAY <= 45 and not _js_truthy(q.get("isCancelled"))]
    values = {id(o): _order_values(o) for o in orders}

    def total(lst: List[Dict[str, Any]]) -> Tuple[float, float]:
        return sum(values[id(o)][0] for o in lst), sum(values[id(o)][1] for o in lst)

    qv = [_quote_values(q) for q in quotes]
    summary = {"quotations": (len(active_quotes), sum(v[0] for v in qv), sum(v[1] for v in qv))}
    for name in ("in_progress", "shipped", "completed", "issues"):
        summary[name] = (len(rows[name]), *total(rows[name]))

    process_map = {_key(pid): {"id": pid, "name": name, "orders": 0, "value_inc_tax": 0.0, "value_ex_tax": 0.0} for pid, name in PROCESS_TYPES}
    for o in orders:
        k = _key(_get(_get(o, "quoteId"), "selectedProcess"))
        p = process_map.get(k) or process_map["11"]
        p["orders"] += 1
        p["value_inc_tax"] += values[id(o)][0]
        p["value_ex_tax"] += values[id(o)][1]
    process_rows = sorted((p for p in process_map.values() if p["id"] in CORE_PROCESS_IDS or p["orders"] > 0), key=lambda p: p["id"])

    q_count = q_lead = 0.0
    for q in quotes:
        sent = _get(q, "quotationSentDate")
        if sent is not _MISSING and _js_truthy(sent):
            q_count += 1
            q_lead += _diff_days(_ms(sent, now_ms), _ms(_get(q, "quoteCreatedAt"), now_ms))
    so_count = so_lead = 0.0
    for o in orders:
        so_count += 1
        so_lead += _diff_days(_ms(_get(o, "completedOn"), now_ms), _ms(_get(o, "createdAt"), now_ms))
    late = [0, 0.0, 0.0]
    early = [0, 0.0, 0.0]
    for o in orders:
        cedd = o.get("customerExpectedDeliveryDate")
        invs = o.get("invoicesForOrder") or []
        if not (_js_truthy(cedd) and len(invs) > 0):
            continue
        shipped = [_ms(i.get("shippedDate"), now_ms) for i in invs if _js_truthy(i.get("shippedDate"))]
        if not shipped:
            continue
        latest = shipped[0]
        for t in shipped[1:]:
            if math.isnan(t) or (not math.isnan(latest) and t > latest):
                latest = t
        expected = _ms(cedd, now_ms)
        bucket = late if _after_day(latest, expected) else early if _before_day(latest, expected) else None
        if bucket is not None:
            bucket[0] += 1
            bucket[1] += values[id(o)][0]
            bucket[2] += values[id(o)][1]

    seven, fourteen = now_ms + 7 * _DAY, now_ms + 14 * _DAY
    cedd_rows = {k: [0, 0.0, 0.0] for k in ("overdue", "within_7_days", "7_to_14_days", "over_14_days")}
    overdue_orders = []
    for o in rows["in_progress"]:
        raw = o.get("customerExpectedDeliveryDate")
        if not _js_truthy(raw):
            continue
        c = _ms(raw, now_ms)
        if _ok(c) and c < now_ms:
            key = "overdue"
            overdue_orders.append(o)
        elif _before_day(c, seven) and _ok(c) and c >= now_ms:
            key = "within_7_days"
        elif (_same_day(c, fourteen) or _before_day(c, fourteen)) and (_same_day(c, seven) or _after_day(c, seven)):
            key = "7_to_14_days"
        elif _after_day(c, fourteen):
            key = "over_14_days"
        else:
            continue
        cedd_rows[key][0] += 1
        cedd_rows[key][1] += values[id(o)][0]
        cedd_rows[key][2] += values[id(o)][1]

    month_set, year_set, proc_set = set(months), set(years), set(processes)

    def in_filters(inv: Dict[str, Any]) -> bool:
        t = _ms(_get(inv, "createdAt"), now_ms)
        d = datetime.fromtimestamp(t / 1000.0, tz=timezone.utc) if _ok(t) else None  # an invalid date matches no month or year
        so = inv.get("salesOrderId")
        proc = _to_number(_get(_get(so, "quoteId"), "selectedProcess"))
        return ((not months or (d is not None and d.month - 1 in month_set)) and (not years or (d is not None and d.year in year_set))
                and (not processes or (not math.isnan(proc) and proc in proc_set)))

    cards = classify_invoices(invoices)
    invoice_rows = {k: _invoice_totals([i for i in cards[k] if in_filters(i)]) for k in ("draft", "approved", "shipment_notified", "sent", "paid")}

    return {
        "orders_summary": summary,
        "process_summary": process_rows,
        "cedd_tracker": cedd_rows,
        "cedd_overdue_orders": overdue_orders,
        "lead_time_tracker": {
            "quotations_avg_days": _js_round(q_lead / (q_count or ((q_lead * 2) + 1))),
            "sales_orders_avg_days": _js_round(so_lead / (so_count or (so_lead * 2) + 1)),
            "late_orders": late, "early_orders": early, "orders_considered": len(orders),
        },
        "invoice_summary": invoice_rows,
        "ids": {"in_progress": [o["_id"] for o in rows["in_progress"]], "shipped": [o["_id"] for o in rows["shipped"]],
                "completed": [o["_id"] for o in rows["completed"]], "issues": [o["_id"] for o in rows["issues"]],
                "quotations": [q["_id"] for q in active_quotes]},
    }


# ── the backend's pipelines ────────────────────────────────────────────────────────────────────────────────────────────

_QUOTE_PROJECT = {
    "_id": 1, "RefId": 1, "adminOwnerId": 1, "createdAt": 1, "quoteCreatedAt": 1, "adminComments": 1, "projectName": 1, "version": 1,
    "stManualPrice": 1, "price": 1, "price1": 1, "sheetAndInjectionManualPrice": 1, "leadTime1": 1, "versionDescription": 1,
    "leadTime2": 1, "leadTime3": 1, "selectedProcess": 1, "myorders": 1, "isCancelled": 1, "isUpdatedByAdmin": 1, "isSent": 1,
    "partsData": 1, "certificationTax1": 1, "certificationTax2": 1, "shippingTax1": 1, "shippingTax2": 1, "shippingCharge1": 1,
    "shippingCharge2": 1, "shippingCharge3": 1, "orderCertificationsCost": 1,
    "userId.companySiteId.companyName": "$companyInfo.companyName", "userId.companySiteId.taxes": "$companyInfo.taxes",
    "userId.companySiteId.taxesLabel": "$companyInfo.taxesLabel", "userId.companySiteId.taxes2": "$companyInfo.taxes2",
    "userId.companySiteId.taxes2Label": "$companyInfo.taxes2Label", "userId.companySiteId._id": "$companyInfo._id",
    "userId.firstName": 1, "userId.lastName": 1, "userId.email": 1, "userId._id": 1,
}


def _date_ranges(field: str, months: List[int], years: List[int]) -> List[Dict[str, Any]]:
    out = []
    for y in years:
        for m in months:
            start = datetime(y, m + 1, 1)
            end = datetime(y + (m == 11), 1 if m == 11 else m + 2, 1)
            out.append({field: {"$gte": start, "$lt": end}})
    return out


def _read_orders(db: Any, where: List[Dict[str, Any]], processes: List[int]) -> List[Dict[str, Any]]:
    """Orders with their invoices, customer, quotation and issues, as the page reads them; `where` holds the conditions on the order."""
    return list(db["checkouts"].aggregate([
        {"$match": {"$and": [*where, {"status": {"$nin": ["cancelled", "refunded"]}}]}},
        {"$lookup": {"from": "invoices", "localField": "_id", "foreignField": "salesOrderId", "as": "invoicesForOrder"}},
        {"$lookup": {"from": "users", "localField": "userId", "foreignField": "_id", "as": "userId"}},
        {"$unwind": "$userId"},
        {"$lookup": {"from": "quotes", "localField": "quoteId", "foreignField": "_id", "as": "quoteId"}},
        {"$lookup": {"from": "companies", "localField": "userId.companySiteId", "foreignField": "_id", "as": "companyInfo"}},
        {"$unwind": {"path": "$companyInfo", "preserveNullAndEmptyArrays": True}},
        {"$lookup": {"from": "issues", "localField": "_id", "foreignField": "orderId", "as": "issuesForOrder"}},
        {"$unwind": {"path": "$quoteId"}},
        {"$match": {"quoteId.selectedProcess": {"$in": processes}}},
    ]))


def read_records(db: Any, months: List[int], years: List[int], processes: List[int]) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]], List[Dict[str, Any]]]:
    """(quotes, orders, invoices) as fetchDashboardDataForMake reads them for these filters (no company or user filter)."""
    quotes = list(db["quotes"].aggregate([
        {"$group": {"_id": "$RefId", "maxVersion": {"$max": "$version"}}},
        {"$lookup": {"from": "quotes", "let": {"maxVersion": "$maxVersion", "refId": "$_id"}, "pipeline": [
            {"$match": {"$expr": {"$and": [{"$eq": ["$RefId", "$$refId"]}, {"$eq": ["$version", "$$maxVersion"]}]}}},
            {"$match": {"isLogged": True}},
            {"$lookup": {"from": "users", "localField": "userId", "foreignField": "_id", "as": "userId"}},
            {"$unwind": "$userId"},
            {"$lookup": {"from": "companies", "localField": "userId.companySiteId", "foreignField": "_id", "as": "companyInfo"}},
            {"$unwind": {"path": "$companyInfo", "preserveNullAndEmptyArrays": True}},
            {"$match": {"$and": [{"$or": _date_ranges("quoteCreatedAt", months, years)}, {"selectedProcess": {"$in": processes}}]}},
            {"$project": _QUOTE_PROJECT},
        ], "as": "latestDocuments"}},
        {"$unwind": "$latestDocuments"},
        {"$replaceRoot": {"newRoot": "$latestDocuments"}},
    ]))
    orders = _read_orders(db, [{"$or": _date_ranges("createdAt", months, years)}], processes)
    # InvoiceModel.find({}) with salesOrderId (and its quoteId) populated; a reference that finds nothing becomes null
    invoices = list(db["invoices"].find({}))
    so_ids = list({i["salesOrderId"] for i in invoices if isinstance(i.get("salesOrderId"), ObjectId)})
    sos = {s["_id"]: s for s in db["checkouts"].find({"_id": {"$in": so_ids}})}
    q_ids = list({s["quoteId"] for s in sos.values() if isinstance(s.get("quoteId"), ObjectId)})
    qs = {q["_id"]: q for q in db["quotes"].find({"_id": {"$in": q_ids}})}
    for s in sos.values():
        if "quoteId" in s and s["quoteId"] is not None:
            s["quoteId"] = qs.get(s["quoteId"])
    for i in invoices:
        if "salesOrderId" in i and i["salesOrderId"] is not None:
            i["salesOrderId"] = sos.get(i["salesOrderId"])
    return quotes, orders, invoices


# ── the tool ───────────────────────────────────────────────────────────────────────────────────────────────────────────

def _months(text: Optional[str]) -> List[int]:
    if not text or not text.strip() or text.strip().lower() in ("all", "all months"):
        return list(range(12))
    out = []
    for part in text.replace(";", ",").split(","):
        p = part.strip().lower()
        if p.isdigit() and 1 <= int(p) <= 12:
            out.append(int(p) - 1)
        else:
            out.extend(i for i, name in enumerate(_MONTHS) if p and name.startswith(p[:3]))
    return sorted(set(out)) or list(range(12))


def _processes(text: Optional[str]) -> Tuple[List[int], List[str]]:
    """The page's process filter: all its options ticked unless the user names some."""
    names = dict(PROCESS_TYPES)
    if not text or not text.strip() or "all" in text.lower():
        return [-1, *CORE_PROCESS_IDS], ["All Processes"]
    picked = []
    for part in text.replace(";", ",").split(","):
        p = part.strip().lower()
        for pid in CORE_PROCESS_IDS:
            n = names[pid].lower()
            if p and (p == str(pid) or p in n or (p == "cnc" and pid == 1) or (p in ("3d", "additive") and pid == 2)):
                picked.append(pid)
    picked = sorted(set(picked))
    return (picked, [names[p] for p in picked]) if picked else ([-1, *CORE_PROCESS_IDS], ["All Processes"])


def _cedd_rows(tracker: Dict[str, Any]) -> List[Dict[str, Any]]:
    return [_row(label, *tracker[k]) for label, k in (
        ("CEDD Overdue", "overdue"), ("Less than 7 Days", "within_7_days"), ("7-14 Days", "7_to_14_days"),
        ("Greater than 14 Days", "over_14_days"))]


def _row(label: str, count: Any, inc: float, ex: float) -> Dict[str, Any]:
    return {"row": label, "count": count, "value_inc_tax": round(inc, 2), "value_ex_tax": round(ex, 2)}


def get_erp_dashboard_summary(year: Optional[int] = None, months: Optional[str] = None, process: Optional[str] = None,
                              limit: int = 50) -> Dict[str, Any]:
    """
    The ERP admin Dashboard (landing page) panels, with the page's own rules: Orders Summary (quotations, in progress,
    shipped, completed orders, sales order issues), Process Selected Summary, CEDD Tracker (in-progress orders by customer
    expected delivery date: overdue, within 7 days, 7-14 days, over 14 days), Lead Time Tracker (average days, early and
    late orders) and Invoice Summary, each with count and value with and without tax. Use it for questions about that
    dashboard and for orders past or near their CEDD: cedd_all_years counts them whatever year they were created in, and
    cedd_overdue_orders lists the overdue ones.

    Args:
        year: Calendar year of creation, like the page's year filter. Omit for the current year (the page's default).
        months: Optional months, e.g. 'January,February' or '1,2'. Omit for all months (the page's default).
        process: Optional processes, e.g. 'CNC Machining'. Omit for all (the page's default).
        limit: Most overdue orders to list, oldest CEDD first (default 50).
    """
    try:
        now = datetime.now(timezone.utc)
        yr = int(year) if year else now.year
        mo = _months(months)
        procs, proc_names = _processes(process)
        db = get_analytics_db()
        quotes, orders, invoices = read_records(db, mo, [yr], procs)
        p = dashboard_panels(quotes, orders, invoices, mo, [yr], procs, now)
        # the page's tracker drops an order that is still late once its year is over, so late orders are also counted over all years
        open_orders = _read_orders(db, [{"customerExpectedDeliveryDate": {"$ne": None}}, {"isCompleted": {"$ne": True}}], procs)
        every_year = dashboard_panels([], open_orders, [], [], [], procs, now)
        s, c, lt, inv = p["orders_summary"], p["cedd_tracker"], p["lead_time_tracker"], p["invoice_summary"]
        today = now.replace(tzinfo=None)
        overdue = sorted(every_year["cedd_overdue_orders"], key=lambda o: _ms(o["customerExpectedDeliveryDate"], 0.0))
        cap = min(max(int(limit or 50), 1), 100)
        return serialize_mongo({
            "page": "ERP admin Dashboard",
            "filters": {"year": yr, "months": [_MONTHS[m].title() for m in mo] if len(mo) < 12 else "All Months", "processes": proc_names},
            "orders_summary": [_row(label, *s[k]) for label, k in (
                ("Quotations", "quotations"), ("In Progress Orders", "in_progress"), ("Shipped Orders", "shipped"),
                ("Orders Completed", "completed"), ("Sales Order Issues", "issues"))],
            "process_selected_summary": [_row(r["name"], r["orders"], r["value_inc_tax"], r["value_ex_tax"]) for r in p["process_summary"]],
            "cedd_tracker": _cedd_rows(c),
            "cedd_all_years": _cedd_rows(every_year["cedd_tracker"]),
            "cedd_overdue_listed": f"{min(cap, len(overdue))} of {len(overdue)} orders past their CEDD, of every year (cedd_all_years' CEDD "
                                   "Overdue row); give that row's count and value as the total",
            "cedd_overdue_orders": [{
                "order_ref": o.get("RefId"),
                "customer": ((o.get("companyInfo") or {}).get("companyName")
                             or " ".join(x for x in ((o.get("userId") or {}).get("firstName"), (o.get("userId") or {}).get("lastName")) if x) or None),
                "customer_po": o.get("purchaseOrderNumber"),
                "order_date": o["createdAt"].date().isoformat() if isinstance(o.get("createdAt"), datetime) else None,
                "cedd": o["customerExpectedDeliveryDate"].date().isoformat() if isinstance(o.get("customerExpectedDeliveryDate"), datetime) else o.get("customerExpectedDeliveryDate"),
                "days_overdue": (today - o["customerExpectedDeliveryDate"]).days if isinstance(o.get("customerExpectedDeliveryDate"), datetime) else None,
                "value_inc_tax": round(_order_values(o)[0], 2), "value_ex_tax": round(_order_values(o)[1], 2),
            } for o in overdue[:cap]],
            "lead_time_tracker": [
                {"row": "Quotations (avg days)", "count": lt["quotations_avg_days"] or 0},
                {"row": "Sales Orders (avg days)", "count": lt["sales_orders_avg_days"] or 0},
                _row("Early Orders", *lt["early_orders"]), _row("Late Orders", *lt["late_orders"]),
            ],
            "invoice_summary": [_row(label, inv[k]["count"], inv[k]["total_inc_tax"], inv[k]["total_ex_tax"]) for label, k in (
                ("DRAFT", "draft"), ("APPROVED", "approved"), ("SHIPMENT NOTIFIED", "shipment_notified"), ("SENT", "sent"), ("PAID", "paid"))],
            "rules": {
                "period": "Quotations by quotation date, orders by order date and invoices by invoice date, in the chosen year and months; "
                          "only orders and quotations of the chosen processes. Cancelled and refunded orders are left out.",
                "quotations": "Count: latest logged version of each quotation not yet ordered or cancelled (the 45-day rule of the Quotations "
                              "page does not apply here). Value: all those latest versions, ordered and cancelled included, at the first ship method.",
                "in_progress": "Not completed, not shipped, no open issue, and quantities not all on invoices or an invoice neither shipped nor delivered.",
                "cedd_tracker": "In-progress orders by customer expected delivery date (CEDD) against today; orders without a CEDD are on no row. "
                                "cedd_tracker is the page's: only orders created in the chosen year and months. cedd_all_years and "
                                "cedd_overdue_orders ignore the year and months, so their counts can be higher than the page's.",
                "lead_time": "Sales Orders (avg days): days from order to completion, counting today for orders not completed. Quotations "
                             "(avg days) shows 0 on this page because it does not read the quote sent date; for quote turnaround use the "
                             "Spend Dashboard's process timing. Early or late: the last invoice shipped date against the CEDD.",
                "invoices": "The Customer Invoices page's cards, but only invoices created in the chosen months whose order is of the chosen "
                            "processes, so the counts can be lower than that page's all-time cards.",
                "values": "Order value is parts at the order's ship method price, shipping, certification and, with tax, the customer company's taxes.",
            },
        })
    except Exception as e:  # noqa: BLE001
        logger.error(f"Error in get_erp_dashboard_summary: {e}")
        return {"error": str(e)}
