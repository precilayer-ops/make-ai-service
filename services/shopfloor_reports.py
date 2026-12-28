"""Shop-floor reports with period, machine and reason filters (read-only, MES database).

Answers questions like "downtime for UMC500 in November", "breakdowns this month", "PM due this week",
"scrap rate last month", "NCR trend by month". Periods are plain words ("this week", "last month", "2026-11",
"november", "last 30 days"); machines are codes or names ("VMC-1", "HAAS UMC500").
"""

import calendar
import logging
import math
import re
from collections import defaultdict
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional, Tuple

from core.db import serialize_mongo
from core.identity import current_user, is_me, operator_names
from services.mes_tools import _mes_error_response, customer_by_code, get_mes_db, project_query_clauses, resolve_machine_codes

logger = logging.getLogger("make_ai_service.shopfloor")

_MONTHS = {m.lower(): i for i, m in enumerate(calendar.month_name) if m}
_MONTHS.update({m.lower(): i for i, m in enumerate(calendar.month_abbr) if m})


def _day(d: datetime) -> datetime:
    return datetime(d.year, d.month, d.day)


def ist_today() -> datetime:
    """Today's date in India, where the shop is. MES date filters read a picked date as that UTC calendar day."""
    return _day(datetime.utcnow() + timedelta(hours=5, minutes=30))


def _month_bounds(year: int, month: int) -> Tuple[datetime, datetime]:
    start = datetime(year, month, 1)
    return start, datetime(year + (month == 12), (month % 12) + 1, 1)


def parse_period(text: Optional[str], today: Optional[datetime] = None) -> Tuple[Optional[datetime], Optional[datetime], str]:
    """(start, end exclusive, label) for a plain-words period. (None, None, 'all time') when empty or not understood."""
    t = (text or "").strip().lower()
    now = _day(today or ist_today())
    if not t or t in ("all", "all time", "ever", "overall"):
        return None, None, "all time"
    if t == "today":
        return now, now + timedelta(days=1), "today"
    if t == "yesterday":
        return now - timedelta(days=1), now, "yesterday"
    if t == "tomorrow":
        return now + timedelta(days=1), now + timedelta(days=2), "tomorrow"
    wd = re.match(r"^(this |next |coming |on )?(monday|tuesday|wednesday|thursday|friday|saturday|sunday)$", t)
    if wd:  # "saturday" / "this saturday" = the next one (today counts); "next saturday" = the one in next week
        target = ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"].index(wd.group(2))
        if (wd.group(1) or "").strip() == "next":
            day = now - timedelta(days=now.weekday()) + timedelta(days=7 + target)
        else:
            day = now + timedelta(days=(target - now.weekday()) % 7)
        return day, day + timedelta(days=1), f"{day:%A} {day.day} {day:%B %Y}"
    week_start = now - timedelta(days=now.weekday())
    if t in ("this week", "week", "current week"):
        return week_start, week_start + timedelta(days=7), "this week (Monday to Sunday)"
    if t == "last week":
        return week_start - timedelta(days=7), week_start, "last week (Monday to Sunday)"
    if t == "next week":
        return week_start + timedelta(days=7), week_start + timedelta(days=14), "next week (Monday to Sunday)"
    if t == "next month":
        y, mth = (now.year, now.month + 1) if now.month < 12 else (now.year + 1, 1)
        s, e = _month_bounds(y, mth)
        return s, e, f"next month ({calendar.month_name[mth]} {y})"
    if t in ("this month", "month", "current month"):
        s, e = _month_bounds(now.year, now.month)
        return s, e, f"this month ({calendar.month_name[now.month]} {now.year})"
    if t == "last month":
        y, mth = (now.year, now.month - 1) if now.month > 1 else (now.year - 1, 12)
        s, e = _month_bounds(y, mth)
        return s, e, f"last month ({calendar.month_name[mth]} {y})"
    if t in ("this year", "year", "current year"):
        return datetime(now.year, 1, 1), datetime(now.year + 1, 1, 1), f"this year ({now.year})"
    if t == "last year":
        return datetime(now.year - 1, 1, 1), datetime(now.year, 1, 1), f"last year ({now.year - 1})"
    if t in ("this quarter", "quarter", "current quarter", "last quarter"):
        q = (now.month - 1) // 3 - (1 if t == "last quarter" else 0)
        y, q = now.year + q // 4, q % 4
        s, _ = _month_bounds(y, 3 * q + 1)
        e = _month_bounds(y, 3 * q + 3)[1]
        word = "last" if t == "last quarter" else "this"
        return s, e, f"{word} quarter ({calendar.month_abbr[3 * q + 1]} to {calendar.month_abbr[3 * q + 3]} {y})"
    m = re.match(r"^(?:last|past)\s+(\d{1,3})\s+(day|week|month)s?$", t)
    if m:
        n, unit = int(m.group(1)), m.group(2)
        days = n * {"day": 1, "week": 7, "month": 30}[unit]
        return now - timedelta(days=days - 1), now + timedelta(days=1), f"last {n} {unit}{'s' if n != 1 else ''}"
    m = re.match(r"^(\d{4})[-/](\d{1,2})$", t)
    if m and 1 <= int(m.group(2)) <= 12:
        s, e = _month_bounds(int(m.group(1)), int(m.group(2)))
        return s, e, f"{calendar.month_name[int(m.group(2))]} {m.group(1)}"
    m = re.match(r"^(\d{4})$", t)
    if m:
        y = int(m.group(1))
        return datetime(y, 1, 1), datetime(y + 1, 1, 1), str(y)
    m = re.match(r"^([a-z]{3,9})(?:\s+(\d{4}))?$", t)
    if m and m.group(1) in _MONTHS:
        mth = _MONTHS[m.group(1)]
        y = int(m.group(2)) if m.group(2) else (now.year if mth <= now.month else now.year - 1)
        s, e = _month_bounds(y, mth)
        return s, e, f"{calendar.month_name[mth]} {y}"
    return None, None, f"all time (period '{text}' not understood)"


def _date_filter(field: str, start: Optional[datetime], end: Optional[datetime]) -> Dict[str, Any]:
    if start is None or end is None:
        return {}
    return {field: {"$gte": start, "$lt": end}}


def _machine_names(db) -> Dict[str, str]:
    return {m.get("code"): m.get("name") for m in db["pl_machines"].find({}, {"code": 1, "name": 1}) if m.get("code")}


def get_downtime_report(
    period: Optional[str] = None,
    machine: Optional[str] = None,
    reason: Optional[str] = None,
    group_by: str = "reason",
    limit: int = 20,
) -> Dict[str, Any]:
    """
    Machine downtime for a period, machine and/or reason, grouped as asked. Use for "downtime this week by machine",
    "breakdowns this month", "total downtime for UMC500 in November", "hours lost waiting for material", "which machine
    had the most breakdowns", "how long was it down", "mean time between breakdowns".

    Args:
        period: Plain words: 'today', 'yesterday', 'this week', 'last week', 'this month', 'last month', 'last 30 days',
            'november', '2026-11', 'this year'. Empty means all time.
        machine: Machine code or name ('VMC-1', 'HAAS UMC500', 'umc500').
        reason: Part of a downtime reason ('breakdown', 'material', 'QC approval', 'tool', 'maintenance', 'power').
        group_by: 'reason', 'machine', 'day', 'month' or 'operator'.
        limit: Maximum groups and sample events to return.

    Returns:
        Totals (events, minutes, hours), the groups, the latest events, and for breakdowns the average days between them.
    """
    db_name = None
    try:
        db = get_mes_db()
        db_name = db.name
        start, end, label = parse_period(period)
        match: Dict[str, Any] = _date_filter("date", start, end)
        machine_note = None
        if machine and machine.strip():
            codes = resolve_machine_codes(db, machine)
            if codes:
                match["machineCode"] = {"$in": codes}
            else:
                match["machineCode"] = {"$regex": re.escape(machine.strip()), "$options": "i"}
                machine_note = f"No machine called '{machine}' was found in the machine list."
        if reason and reason.strip():
            match["reason"] = {"$regex": re.escape(reason.strip()), "$options": "i"}

        group_field = {
            "reason": "$reason", "machine": "$machineCode", "operator": "$operatorName",
            "day": {"$dateToString": {"format": "%Y-%m-%d", "date": "$date"}},
            "month": {"$dateToString": {"format": "%Y-%m", "date": "$date"}},
        }.get((group_by or "reason").lower(), "$reason")
        cap = max(1, min(int(limit or 20), 50))
        names = _machine_names(db)

        totals = list(db["downtimelogs"].aggregate([
            {"$match": match},
            {"$group": {"_id": None, "events": {"$sum": 1}, "minutes": {"$sum": {"$ifNull": ["$durationMinutes", 0]}}}},
        ]))
        groups = list(db["downtimelogs"].aggregate([
            {"$match": match},
            {"$group": {"_id": group_field, "events": {"$sum": 1}, "minutes": {"$sum": {"$ifNull": ["$durationMinutes", 0]}}}},
            {"$sort": {"minutes": -1}},
            {"$limit": cap},
        ]))
        recent = list(db["downtimelogs"].find(
            match, {"_id": 0, "date": 1, "machineCode": 1, "reason": 1, "durationMinutes": 1, "shift": 1, "operatorName": 1, "projectId": 1},
        ).sort("date", -1).limit(min(cap, 10)))

        # Breakdowns: average gap in days between successive breakdown events on the same machine
        bd_match = dict(match)
        bd_match["reason"] = {"$regex": "breakdown", "$options": "i"}
        by_machine: Dict[str, List[datetime]] = defaultdict(list)
        for d in db["downtimelogs"].find(bd_match, {"date": 1, "machineCode": 1}).sort("date", 1):
            if d.get("date") and d.get("machineCode"):
                by_machine[d["machineCode"]].append(d["date"])
        gaps = [(b - a).total_seconds() / 86400 for ds in by_machine.values() for a, b in zip(ds, ds[1:])]
        breakdown_events = sum(len(v) for v in by_machine.values())

        t = totals[0] if totals else {"events": 0, "minutes": 0}
        out = {
            "instance": "MES",
            "source_database": "MES",
            "database": db_name,
            "period": label,
            "machine_filter": machine or None,
            "reason_filter": reason or None,
            "total_events": t["events"],
            "total_minutes": t["minutes"],
            "total_hours": round(t["minutes"] / 60, 1),
            "grouped_by": group_by or "reason",
            "groups": [
                {"group": (g["_id"] if g["_id"] is not None else "Unspecified")
                 if group_by != "machine" else f"{g['_id']} ({names.get(g['_id'], 'unknown machine')})",
                 "events": g["events"], "minutes": g["minutes"], "hours": round(g["minutes"] / 60, 1)}
                for g in groups
            ],
            "latest_events": recent,
            "breakdown_events": breakdown_events,
            "average_days_between_breakdowns": round(sum(gaps) / len(gaps), 1) if gaps else None,
            "note": "Downtime comes from operator-logged downtime events. Average days between breakdowns uses successive breakdown events on the same machine; it is not a full mean-time-between-failures because running hours are not recorded.",
        }
        if machine_note:
            out["machine_note"] = machine_note
        return serialize_mongo(out)
    except Exception as e:  # noqa: BLE001
        return _mes_error_response("get_downtime_report", e, db_name)


def get_maintenance_report(machine: Optional[str] = None, period: Optional[str] = None, status: Optional[str] = None, limit: int = 20) -> Dict[str, Any]:
    """
    Preventive maintenance: plans, what is due or overdue, work orders by status, and the last completed maintenance.
    Use for "which PM is due this week", "overdue maintenance", "PM plan for VF2-SS", "when was the last PM on UMC500",
    "maintenance assigned to me".

    Args:
        machine: Machine code or name.
        period: When the work is scheduled or due ('this week', 'next 7 days' is not supported: use 'this month'). Empty = all.
        status: Work order status filter ('In Progress', 'Completed', 'Overdue', 'Open').
        limit: Maximum rows to return.

    Returns:
        Active plans with next due date, work orders with overdue flags, and counts.
    """
    db_name = None
    try:
        db = get_mes_db()
        db_name = db.name
        today = ist_today()
        start, end, label = parse_period(period)
        codes: List[str] = resolve_machine_codes(db, machine) if machine and machine.strip() else []
        cap = max(1, min(int(limit or 20), 50))

        plan_match: Dict[str, Any] = {"isActive": True}
        wo_match: Dict[str, Any] = {}
        if machine and machine.strip():
            plan_match["resourceCode"] = {"$in": codes} if codes else {"$regex": re.escape(machine.strip()), "$options": "i"}
            wo_match["resourceCode"] = plan_match["resourceCode"]
        wo_match.update(_date_filter("scheduledDate", start, end))
        plan_due = _date_filter("nextDueDate", start, end)

        plans = list(db["pl_pm_plans"].find({**plan_match, **plan_due}, {"_id": 0, "title": 1, "resourceCode": 1, "resourceName": 1,
                                                                          "frequencyValue": 1, "frequencyUnit": 1, "nextDueDate": 1, "priority": 1}).sort("nextDueDate", 1).limit(cap))
        for p in plans:
            nd = p.get("nextDueDate")
            p["overdue"] = bool(nd and nd < today)
        wos = list(db["pl_pm_work_orders"].find(wo_match, {"_id": 0, "title": 1, "resourceCode": 1, "resourceName": 1, "type": 1, "priority": 1,
                                                           "scheduledDate": 1, "status": 1, "startedAt": 1, "completedAt": 1}).sort("scheduledDate", 1).limit(cap * 2))
        done_words = ("complete", "closed", "done")
        for w in wos:
            sd = w.get("scheduledDate")
            w["overdue"] = bool(sd and sd < today and not any(x in str(w.get("status", "")).lower() for x in done_words))
        if status and status.strip():
            s_l = status.strip().lower()
            if s_l == "overdue":
                wos = [w for w in wos if w["overdue"]]
            elif s_l == "open":
                wos = [w for w in wos if not any(x in str(w.get("status", "")).lower() for x in done_words)]
            else:
                wos = [w for w in wos if s_l in str(w.get("status", "")).lower()]
        last_done = [
            {"machine": w.get("resourceCode"), "title": w.get("title"), "completed": w.get("completedAt")}
            for w in db["pl_pm_work_orders"].find({**({"resourceCode": wo_match["resourceCode"]} if "resourceCode" in wo_match else {}), "completedAt": {"$ne": None}},
                                                  {"resourceCode": 1, "title": 1, "completedAt": 1}).sort("completedAt", -1).limit(5)
        ]
        return serialize_mongo({
            "instance": "MES", "source_database": "MES", "database": db_name,
            "period": label, "machine_filter": machine or None,
            "active_plans_count": len(plans),
            "plans_overdue_count": sum(1 for p in plans if p["overdue"]),
            "work_orders_count": len(wos),
            "work_orders_overdue_count": sum(1 for w in wos if w["overdue"]),
            "plans": plans[:cap], "work_orders": wos[:cap],
            "last_completed_maintenance": last_done,
            "note": "Overdue means the scheduled or due date is before today and the work order is not completed.",
        })
    except Exception as e:  # noqa: BLE001
        return _mes_error_response("get_maintenance_report", e, db_name)


def _js_round_pct(x: float) -> float:
    """Math.round(x * 10000) / 100 as JavaScript rounds it: a fraction as a percent to 2 places."""
    return math.floor(x * 10000 + 0.5) / 100


def resolve_log_quantities(logs: List[Dict[str, Any]], finals: Dict[str, Tuple[float, float]]):
    """The MES Time Tracking report's JO-final-first rule (buildJoFinalScaler). A job with final produced and rejected counts
    shares them out over its logs in the window by each log's produced count, or by hours when no log has a count; a job
    with no final keeps each log's own counts. Returns resolve(log) -> (produced, rejected, scaled)."""
    sums: Dict[str, List[float]] = {}
    for log in logs:
        pid = log.get("projectId")
        if pid:
            cur = sums.setdefault(pid, [0.0, 0.0])
            cur[0] += log.get("qtyProduced") or 0
            cur[1] += log.get("totalHours") or 0

    def resolve(log: Dict[str, Any]) -> Tuple[float, float, bool]:
        lp, lr = log.get("qtyProduced") or 0, log.get("qtyRejected") or 0
        final = finals.get(log.get("projectId") or "")
        if not final:
            return lp, lr, False
        p_sum, h_sum = sums.get(log["projectId"], [0.0, 0.0])
        if p_sum > 0:
            share = lp / p_sum
        elif h_sum > 0:
            share = (log.get("totalHours") or 0) / h_sum
        else:
            return lp, lr, False
        return final[0] * share, final[1] * share, True
    return resolve


def yield_by_machine(logs: List[Dict[str, Any]], finals: Dict[str, Tuple[float, float]], names: Dict[str, str]) -> List[Dict[str, Any]]:
    """Per machine produced and rejected parts, first pass yield % and scrap % as the MES Time Tracking report's By Resource
    table works them out. Logs with no count of their own and no job final add hours only."""
    resolve = resolve_log_quantities(logs, finals)
    rows: Dict[str, Dict[str, Any]] = {}
    for log in logs:
        code = log.get("machineCode") or "No Resource"
        produced, rejected, scaled = resolve(log)
        has_qty = log.get("qtyProduced") is not None or scaled
        r = rows.setdefault(code, {"machine": code, "name": names.get(code), "hours": 0.0, "logs": 0, "produced": 0.0, "rejected": 0.0, "logs_with_quantities": 0})
        r["hours"] += log.get("totalHours") or 0
        r["logs"] += 1
        if has_qty:
            r["produced"] += produced
            r["rejected"] += rejected
            r["logs_with_quantities"] += 1
    out = []
    for r in rows.values():
        p, rej = r["produced"], r["rejected"]
        aware, n = r["logs_with_quantities"], r["logs"]
        out.append({**r, "hours": _js_round2(r["hours"]), "produced": _js_round2(p), "rejected": _js_round2(rej),
                    "first_pass_yield_percent": _js_round_pct((p - rej) / p) if p > 0 else None,
                    "scrap_percent": _js_round_pct(rej / p) if p > 0 else None,
                    "quantity_data": "complete" if aware == n else "partial" if aware else "legacy"})
    return sorted(out, key=lambda r: (-r["rejected"], -r["produced"], r["machine"]))


def get_quality_period_report(period: Optional[str] = None, machine: Optional[str] = None) -> Dict[str, Any]:
    """
    Quality figures for a period: inspections passed and failed by type, NCRs opened (by month and severity) and open
    NCR ages, CAPAs open and overdue, the reject rate from finished quantities, and per machine produced and rejected
    parts with first pass yield % and scrap % (by_machine, the MES Time Tracking report's By Resource rule). Use for
    "scrap rate this month", "NCR trend by month", "inspection pass rate", "how many open NCRs and how old", "overdue
    CAPAs", "first pass yield", "FPY by machine", "which machine made the most rejects".

    Args:
        period: Plain words ('this month', 'last month', 'this quarter', 'november', 'this year', 'last 90 days'). Empty = all time.
        machine: Optional machine code or name; limits the reject rate and by_machine to that machine.

    Returns:
        Counts and rates with the rule used for each.
    """
    db_name = None
    try:
        db = get_mes_db()
        db_name = db.name
        start, end, label = parse_period(period)
        today = ist_today()

        insp = list(db["qualityinspections"].aggregate([
            {"$match": {**_date_filter("inspectionDate", start, end), "deletedAt": None}},
            {"$group": {"_id": {"type": "$inspectionType", "status": "$status"}, "n": {"$sum": 1}}},
        ]))
        by_type: Dict[str, Dict[str, int]] = defaultdict(lambda: defaultdict(int))
        for r in insp:
            by_type[r["_id"].get("type") or "unknown"][r["_id"].get("status") or "unknown"] += r["n"]
        inspections = []
        for typ, st in by_type.items():
            decided = st.get("passed", 0) + st.get("failed", 0)
            inspections.append({"type": typ, **st, "pass_rate_percent": round(100 * st.get("passed", 0) / decided, 1) if decided else None})

        ncr_date = _date_filter("reportedDate", start, end)
        ncr_month = list(db["pl_ncrs"].aggregate([
            {"$match": ncr_date}, {"$group": {"_id": {"$dateToString": {"format": "%Y-%m", "date": "$reportedDate"}}, "n": {"$sum": 1}}}, {"$sort": {"_id": 1}},
        ]))
        ncr_sev = list(db["pl_ncrs"].aggregate([{"$match": ncr_date}, {"$group": {"_id": "$severity", "n": {"$sum": 1}}}]))
        open_ncrs = list(db["pl_ncrs"].find({"status": "open"}, {"_id": 0, "ncrNumber": 1, "severity": 1, "reportedDate": 1, "jobKey": 1, "defect": 1}).sort("reportedDate", 1).limit(25))
        for n in open_ncrs:
            rd = n.get("reportedDate")
            n["age_days"] = (today - _day(rd)).days if rd else None
        capas_open = list(db["pl_capas"].find({"status": "open"}, {"_id": 0, "capaNumber": 1, "title": 1, "targetDate": 1, "severity": 1}).sort("targetDate", 1).limit(25))
        for c in capas_open:
            td = c.get("targetDate")
            c["overdue"] = bool(td and td < today)

        # Finished as the MES dashboard counts it: Prod Complete Date, else when the final count was captured.
        proj_match: Dict[str, Any] = {"finalProducedQty": {"$gt": 0}}
        if start is not None and end is not None:
            proj_match["$or"] = [_date_filter("prodCompleteDate", start, end),
                                 {"prodCompleteDate": None, **_date_filter("finalQtyCapturedAt", start, end)}]
        if machine and machine.strip():
            codes = resolve_machine_codes(db, machine)
            proj_match["operations.machineCode"] = {"$in": codes} if codes else {"$regex": re.escape(machine.strip()), "$options": "i"}
        qty = list(db["pl_projects"].aggregate([
            {"$match": proj_match},
            {"$group": {"_id": None, "projects": {"$sum": 1}, "produced": {"$sum": "$finalProducedQty"},
                        "accepted": {"$sum": {"$ifNull": ["$finalAcceptedQty", 0]}}, "rejected": {"$sum": {"$ifNull": ["$finalRejectedQty", 0]}}}},
        ]))
        q = qty[0] if qty else {"projects": 0, "produced": 0, "accepted": 0, "rejected": 0}
        finished_jobs = list(db["pl_projects"].aggregate([
            {"$match": proj_match}, {"$addFields": {"finished": {"$ifNull": ["$prodCompleteDate", "$finalQtyCapturedAt"]}}},
            {"$sort": {"finished": -1}}, {"$limit": 25},
            {"$project": {"_id": 0, "projectId": 1, "partName": 1, "finalProducedQty": 1, "finalAcceptedQty": 1, "finalRejectedQty": 1, "finished": 1}},
        ]))

        logs = list(db["timelogs"].find({"clockOutTime": {"$exists": True}, **_date_filter("clockInTime", start, end)},
                                        {"projectId": 1, "machineCode": 1, "totalHours": 1, "qtyProduced": 1, "qtyRejected": 1}))
        ids = list({l["projectId"] for l in logs if l.get("projectId")})
        finals = {p["projectId"]: (p.get("finalProducedQty") or 0, p.get("finalRejectedQty") or 0) for p in db["pl_projects"].find(
            {"projectId": {"$in": ids}, "finalProducedQty": {"$exists": True, "$ne": None}}, {"projectId": 1, "finalProducedQty": 1, "finalRejectedQty": 1})}
        by_machine = yield_by_machine(logs, finals, _machine_names(db))
        machine_note = None
        if machine and machine.strip():
            wanted = set(resolve_machine_codes(db, machine))
            by_machine = [r for r in by_machine if r["machine"] in wanted]
            if not wanted:
                machine_note = f"No machine called '{machine}' was found in the machine list, so by_machine is empty."
        return serialize_mongo({
            "instance": "MES", "source_database": "MES", "database": db_name,
            "period": label, "machine_filter": machine or None,
            "inspections_by_type": inspections,
            "ncrs_opened_by_month": [{"month": r["_id"], "ncrs": r["n"]} for r in ncr_month],
            "ncrs_opened_by_severity": [{"severity": r["_id"] or "Unspecified", "ncrs": r["n"]} for r in ncr_sev],
            "open_ncrs_count": db["pl_ncrs"].count_documents({"status": "open"}),
            "open_ncrs_oldest_first": open_ncrs,
            "open_capas_count": len(capas_open),
            "overdue_capas_count": sum(1 for c in capas_open if c["overdue"]),
            "open_capas": capas_open,
            "finished_quantities": {
                "projects": q["projects"], "produced": q["produced"], "accepted": q["accepted"], "rejected": q["rejected"],
                "reject_rate_percent": round(100 * q["rejected"] / q["produced"], 2) if q["produced"] else None,
                "jobs": [{"job": j.get("projectId"), "part": j.get("partName"), "produced": j.get("finalProducedQty"), "accepted": j.get("finalAcceptedQty") or 0,
                          "rejected": j.get("finalRejectedQty") or 0, "finished": j.get("finished")} for j in finished_jobs],
                "about": "Final counts captured per job on jobs finished in the period (jobs lists up to 25 of them, latest finished first). MES does not record which machine these parts or rejects came from, so never name a machine (or No Resource) for them.",
            },
            "by_machine": by_machine,
            "by_machine_about": "Parts recorded on kiosk time logs clocked in during the period, per machine. Not the same parts as finished_quantities.",
            **({"machine_note": machine_note} if machine_note else {}),
            "rules": "Pass rate = passed / (passed + failed) inspections dated in the period. Reject rate = rejected quantity / produced quantity on jobs finished in the period (Prod Complete Date, else when the final count was captured). Open NCR and CAPA lists are current, not limited to the period. "
                     "by_machine follows the MES Time Tracking report's By Resource table, over finished time logs clocked in during the period (all time when no period is given; the Reports page defaults to the last 30 days): "
                     "a job with final counts shares them out over its logs by each log's produced count (or hours when no log has a count), otherwise each log's own counts are used. "
                     "First pass yield % = (produced - rejected) / produced; scrap % = rejected / produced; both are blank for a machine with no counts. "
                     "quantity_data is complete when every log has counts, partial when some do and legacy when none do: say so when it is not complete, because those figures cover only part of the machine's time. The Reports page opens with only jobs in five statuses selected, so its By Resource table can read lower; by_machine covers every job. "
                     "finished_quantities and by_machine are different figures: finished_quantities is the final counts captured on jobs finished in the period, by_machine is the parts recorded on kiosk time logs in the period. Name each for what it is; never add them together or put a finished_quantities figure on a machine.",
        })
    except Exception as e:  # noqa: BLE001
        return _mes_error_response("get_quality_period_report", e, db_name)


def _person_key(name: Optional[str]) -> str:
    """Roster uses user names (anil_yadav); time logs use display names (Anil Yadav). Compare on letters and digits only."""
    return re.sub(r"[^a-z0-9]", "", (name or "").lower())


def _display_name(name: Optional[str]) -> str:
    n = (name or "").strip()
    return re.sub(r"\s+", " ", n.replace("_", " ")).title() if "_" in n else re.sub(r"\s+", " ", n)


NOT_SIGNED_IN = {
    "error": "I don't know who is asking, so I can't tell what is yours.",
    "hint": "Ask for a named person (for example 'hours for Anil Yadav'), or sign in with a shop-floor account.",
}


def _operator_regex(db, operator: Optional[str]) -> Tuple[Optional[Dict[str, Any]], Optional[Dict[str, Any]]]:
    """(match clause for operatorName, error). 'me' is the signed-in person; anything else is a name fragment."""
    if not operator or not operator.strip():
        return None, None
    if is_me(operator):
        names = operator_names(db, current_user())
        if not names:
            return None, NOT_SIGNED_IN
        keys = ["[ _.-]*".join(re.escape(t) for t in re.findall(r"[A-Za-z0-9]+", n)) for n in names]
        return {"$regex": "^(" + "|".join(keys) + ")$", "$options": "i"}, None
    tokens = re.findall(r"[A-Za-z0-9]+", operator)
    return {"$regex": "[ _.-]*".join(re.escape(t) for t in tokens), "$options": "i"}, None


def get_shift_roster(
    period: Optional[str] = None,
    shift: Optional[str] = None,
    operator: Optional[str] = None,
    machine: Optional[str] = None,
    limit: int = 60,
) -> Dict[str, Any]:
    """
    Shift roster: who is assigned to which machine and shift, who is unavailable, and holidays. Use for "who is on
    night shift tomorrow", "who runs VMC-2 this week", "what is my shift", "who is absent today", "how many operators
    on each shift", "which machines have nobody assigned", "next holiday".

    Args:
        period: Plain words: 'today', 'tomorrow', 'yesterday', 'this week', 'last week', 'this month', 'november',
            '2026-12'. Empty means today and the next 6 days.
        shift: 'Day', 'DayOT' (day overtime) or 'Night'.
        operator: Part of a person's name or user name, or 'me' for the person asking.
        machine: Machine code or name.
        limit: Maximum roster rows.

    Returns:
        Roster rows by date, shift and machine, counts per shift, unavailable people in the period, and holidays.
    """
    db_name = None
    try:
        db = get_mes_db()
        db_name = db.name
        today = ist_today()
        if not operator and is_me(machine):
            operator = machine
        machine = None if is_me(machine) else machine
        if is_me(shift):
            operator, shift = shift, None
        if period and period.strip().lower() == "tomorrow":
            start, end, label = today + timedelta(days=1), today + timedelta(days=2), "tomorrow"
        elif period and period.strip():
            start, end, label = parse_period(period, today)
        else:
            start, end, label = today, today + timedelta(days=7), "today and the next 6 days"
        match: Dict[str, Any] = _date_filter("date", start, end)
        if shift and shift.strip():
            s_l = shift.strip().lower()
            wanted = "DayOT" if ("ot" in s_l or "overtime" in s_l) else ("Night" if "night" in s_l else ("Day" if "day" in s_l else shift.strip()))
            match["shift"] = wanted
        op_rx, op_err = _operator_regex(db, operator)
        if op_err:
            return op_err
        if op_rx:
            match["operatorName"] = op_rx
        machines = {str(m["_id"]): m.get("code") for m in db["pl_machines"].find({}, {"code": 1})}
        names = _machine_names(db)
        if machine and machine.strip():
            codes = resolve_machine_codes(db, machine)
            ids = [i for i, c in machines.items() if c in codes]
            match["machineId"] = {"$in": ids}
        cap = max(1, min(int(limit or 60), 200))

        rows = list(db["pl_shift_rosters"].find(match, {"_id": 0, "date": 1, "shift": 1, "machineId": 1, "operatorName": 1, "notes": 1}).sort([("date", 1), ("shift", 1)]).limit(2000))
        per_shift: Dict[str, set] = defaultdict(set)
        per_day: Dict[str, set] = defaultdict(set)
        out_rows = []
        for r in rows:
            code = machines.get(str(r.get("machineId")))
            who = _display_name(r.get("operatorName"))
            per_shift[r.get("shift") or "?"].add(_person_key(who))
            per_day[str(r["date"])[:10]].add(_person_key(who))
            out_rows.append({"date": str(r["date"])[:10], "shift": r.get("shift"), "machine": code, "machine_name": names.get(code), "operator": who, "notes": r.get("notes") or None})
        unavailable = [
            {"date": str(u["date"])[:10], "operator": _display_name(u.get("operatorName")), "reason": u.get("reason"), "notes": u.get("notes") or None}
            for u in db["pl_operator_unavailability"].find(_date_filter("date", start, end) if start else {}).sort("date", 1).limit(100)
            if not op_rx or re.search(op_rx["$regex"], str(u.get("operatorName") or ""), re.I)
        ]
        holidays = []
        for h in db["pl_holidays"].find({}):
            d = h["date"]
            if h.get("recurring"):  # repeats every year on the same day
                try:
                    d = d.replace(year=today.year)
                    if d < today:
                        d = d.replace(year=today.year + 1)
                except ValueError:  # 29 February
                    pass
            holidays.append({"date": str(d)[:10], "name": h.get("name"), "recurring": bool(h.get("recurring")), "upcoming": d >= today})
        holidays.sort(key=lambda x: x["date"])
        holidays = [h for h in holidays if h["upcoming"] or (start is not None and start <= datetime.fromisoformat(h["date"]) < end)]
        return serialize_mongo({
            "instance": "MES", "source_database": "MES", "database": db_name,
            "period": label, "shift_filter": shift or None, "operator_filter": operator or None, "machine_filter": machine or None,
            "roster_rows_matching": len(rows),
            "people_per_shift": {k: len(v) for k, v in per_shift.items()},
            "people_per_day": {k: len(v) for k, v in sorted(per_day.items())},
            "roster": out_rows[:cap],
            "unavailable": unavailable,
            "holidays": holidays,
            "note": "Roster rows are planned assignments, not attendance. For who actually clocked in use get_operator_hours.",
        })
    except Exception as e:  # noqa: BLE001
        return _mes_error_response("get_shift_roster", e, db_name)


def get_operator_hours(
    period: Optional[str] = None,
    operator: Optional[str] = None,
    machine: Optional[str] = None,
    project: Optional[str] = None,
    activity: Optional[str] = None,
    group_by: str = "operator",
    open_entries_hours: float = 12,
    limit: int = 25,
) -> Dict[str, Any]:
    """
    Hours worked from the operator time logs (clock in and out on the kiosk): by operator, activity, machine, project,
    shift or day, plus entries still open (forgot to clock out) and entries awaiting approval. Use for "hours this
    week", "how many hours did Anil log", "hours on project 1025BA", "who did not clock out", "programming hours",
    "who worked overtime", "time logs not approved".

    Args:
        period: Plain words ('today', 'this week', 'last month', 'november', 'last 30 days'). Empty = all time.
        operator: Part of the person's name, or 'me' for the person asking.
        machine: Machine code or name.
        project: MES project id or a MAKE order reference (S1003BA V-0 / 1003BA).
        activity: Activity type ('production', 'programming', 'qc', 'maintenance', 'job_fixturing', ...).
        group_by: 'operator', 'activity', 'machine', 'project', 'shift', 'day'.
        open_entries_hours: A clock-in with no clock-out older than this many hours is reported as forgotten (default 12).
        limit: Maximum groups.

    Returns:
        Total hours, groups, open (not clocked out) entries, and how many entries are not yet approved.
    """
    db_name = None
    try:
        db = get_mes_db()
        db_name = db.name
        # A model sometimes puts "me" or the period ("yesterday") in the wrong argument; neither is a project, machine or activity.
        if not operator:
            operator = next((v for v in (project, machine, activity) if is_me(v)), operator)
        project, machine, activity = (None if is_me(v) or parse_period(v)[0] else v for v in (project, machine, activity))
        start, end, label = parse_period(period)
        match: Dict[str, Any] = _date_filter("clockInTime", start, end)
        op_rx, op_err = _operator_regex(db, operator)
        if op_err:
            return op_err
        if op_rx:
            match["operatorName"] = op_rx
        if machine and machine.strip():
            codes = resolve_machine_codes(db, machine)
            match["machineCode"] = {"$in": codes} if codes else {"$regex": re.escape(machine.strip()), "$options": "i"}
        if project and project.strip():
            ids = [p["projectId"] for p in db["pl_projects"].find({"$or": project_query_clauses(project)}, {"projectId": 1}).limit(200)]
            match["projectId"] = {"$in": ids or ["__none__"]}
        if activity and activity.strip():
            match["activityType"] = {"$regex": re.escape(activity.strip().replace(" ", "_")), "$options": "i"}
        key = {"operator": "$operatorName", "activity": "$activityType", "machine": "$machineCode", "project": "$projectId", "shift": "$shiftType",
               "day": {"$dateToString": {"format": "%Y-%m-%d", "date": "$clockInTime"}}}.get((group_by or "operator").lower(), "$operatorName")
        cap = max(1, min(int(limit or 25), 60))
        closed = {**match, "clockOutTime": {"$ne": None}}
        tot = list(db["timelogs"].aggregate([{"$match": closed}, {"$group": {"_id": None, "n": {"$sum": 1}, "h": {"$sum": {"$ifNull": ["$totalHours", 0]}}}}]))
        groups = list(db["timelogs"].aggregate([
            {"$match": closed},
            {"$group": {"_id": key, "entries": {"$sum": 1}, "hours": {"$sum": {"$ifNull": ["$totalHours", 0]}}}},
            {"$sort": {"hours": -1}}, {"$limit": cap},
        ]))
        now = datetime.utcnow()
        open_rows = []
        for o in db["timelogs"].find({**match, "clockOutTime": None}, {"_id": 0, "operatorName": 1, "clockInTime": 1, "activityType": 1, "machineCode": 1, "projectId": 1}).sort("clockInTime", 1).limit(200):
            age = (now - o["clockInTime"]).total_seconds() / 3600 if o.get("clockInTime") else None
            open_rows.append({**o, "open_for_hours": round(age, 1) if age is not None else None, "likely_forgotten": bool(age is not None and age > (open_entries_hours or 12))})
        unapproved = db["timelogs"].count_documents({**closed, "approved": {"$ne": True}})
        t = tot[0] if tot else {"n": 0, "h": 0}
        forgotten = [r for r in open_rows if r["likely_forgotten"]]
        return serialize_mongo({
            "instance": "MES", "source_database": "MES", "database": db_name,
            "period": label, "operator_filter": operator or None, "machine_filter": machine or None, "project_filter": project or None, "activity_filter": activity or None,
            "completed_entries": t["n"], "total_hours": round(float(t["h"]), 1),
            "grouped_by": group_by or "operator",
            "groups": [{"group": (_display_name(g["_id"]) if group_by in (None, "operator") else (g["_id"] if g["_id"] is not None else "Unspecified")),
                        "entries": g["entries"], "hours": round(float(g["hours"]), 1)} for g in groups],
            "open_entries_count": len(open_rows),
            "likely_forgotten_clock_outs_count": len(forgotten),
            "people_with_likely_forgotten_clock_outs": len({_person_key(r.get("operatorName")) for r in forgotten}),
            "likely_forgotten_clock_outs": forgotten[:25],
            "open_entries_now": [r for r in open_rows if not r["likely_forgotten"]][:25],
            "entries_not_approved": unapproved,
            "likely_forgotten_rule": f"An open entry is a likely forgotten clock-out when it has been open more than {open_entries_hours or 12:g} hours; give each one's open_for_hours as it is.",
            "note": "Hours are summed from completed kiosk entries by clock-in date. Open entries are not counted in the totals. Operator names are the display names on the time logs.",
        })
    except Exception as e:  # noqa: BLE001
        return _mes_error_response("get_operator_hours", e, db_name)


JOB_QUANTITIES_RULE = (
    "As the MES kiosk counts them: made so far = the produced quantity on the job's finished time logs (a timer still running "
    "adds nothing until it is stopped); left to make = ordered - made so far. Rejected parts are part of made so far, so "
    "left_for_good_parts = ordered - (made - rejected) is how many more good parts are needed. When the job's final "
    "quantities are captured, those are the job's result and nothing is left to make on it.")


def job_quantities(job: Dict[str, Any], made: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    """Ordered, made so far and left to make for one job, by the MES kiosk's rule (JOB_QUANTITIES_RULE)."""
    ordered = job.get("totalQty") or 0
    out = {"project": job.get("projectId"), "part": job.get("partName"), "status": job.get("status"), "ordered": ordered}
    if job.get("finalProducedQty") is not None:
        return {**out, "final_produced": job["finalProducedQty"], "final_rejected": job.get("finalRejectedQty") or 0,
                "made_so_far": None, "left_to_make": 0, "left_for_good_parts": 0}
    produced, rejected = (made or {}).get("produced", 0), (made or {}).get("rejected", 0)
    return {**out, "made_so_far": produced, "rejected_so_far": rejected,
            "left_to_make": max(ordered - produced, 0), "left_for_good_parts": max(ordered - (produced - rejected), 0)}


def get_clocked_in_now(
    machine: Optional[str] = None,
    project: Optional[str] = None,
    operator: Optional[str] = None,
    running_hours: float = 24,
) -> Dict[str, Any]:
    """
    Who is working right now: people clocked in on the kiosk with no clock-out yet, with the job, machine and activity
    they started, and each job's parts ordered, made so far and left to make. Use for "who is working on the current
    parts", "who is on VMC-2 now", "who is clocked in", "is anyone working on 1031BA-1492", "who is running jobs right
    now", "how many parts are left on the job running on UMC500". The shift roster is a plan, not proof that
    someone is working; use this tool for what is actually happening.

    Args:
        machine: Machine code or name.
        project: MES project id or a MAKE order reference (S1003BA V-0 / 1003BA).
        operator: Part of the person's name, or 'me' for the person asking.
        running_hours: An open entry started within this many hours counts as working now (default 24, the same rule
            as the MES production report). Older open entries are listed as likely forgotten clock-outs.

    Returns:
        timers_running (every open timer, as the MES dashboard's Shop Floor Now panel lists them), working_now (open
        entries inside the window), likely_forgotten_clock_outs (older open entries), job_quantities, and, when a
        project or machine is given, the last completed entries on it.
    """
    db_name = None
    try:
        db = get_mes_db()
        db_name = db.name
        if not operator:
            operator = next((v for v in (project, machine) if is_me(v)), operator)
        project, machine = (None if is_me(v) else v for v in (project, machine))
        match: Dict[str, Any] = {}
        op_rx, op_err = _operator_regex(db, operator)
        if op_err:
            return op_err
        if op_rx:
            match["operatorName"] = op_rx
        if machine and machine.strip():
            codes = resolve_machine_codes(db, machine)
            match["machineCode"] = {"$in": codes} if codes else {"$regex": re.escape(machine.strip()), "$options": "i"}
        if project and project.strip():
            ids = [p["projectId"] for p in db["pl_projects"].find({"$or": project_query_clauses(project)}, {"projectId": 1}).limit(200)]
            match["projectId"] = {"$in": ids or ["__none__"]}
        names = _machine_names(db)
        now = datetime.utcnow()
        window = float(running_hours or 24)
        fields = {"_id": 0, "operatorName": 1, "clockInTime": 1, "activityType": 1, "machineCode": 1, "projectId": 1, "shiftType": 1}

        def row(o: Dict[str, Any]) -> Dict[str, Any]:
            age = (now - o["clockInTime"]).total_seconds() / 3600 if o.get("clockInTime") else None
            return {"operator": _display_name(o.get("operatorName")), "project": o.get("projectId"), "activity": o.get("activityType"),
                    "machine": o.get("machineCode"), "machine_name": names.get(o.get("machineCode")), "shift": o.get("shiftType"),
                    "clocked_in_at": o.get("clockInTime"), "open_for_hours": round(age, 1) if age is not None else None}

        open_rows = [row(o) for o in db["timelogs"].find({**match, "clockOutTime": None}, fields).sort("clockInTime", -1).limit(200)]
        working = [r for r in open_rows if r["open_for_hours"] is not None and r["open_for_hours"] <= window]
        forgotten = [r for r in open_rows if r not in working]
        result: Dict[str, Any] = {
            "instance": "MES", "source_database": "MES", "database": db_name,
            "machine_filter": machine or None, "project_filter": project or None, "operator_filter": operator or None,
            "timers_running_count": len(open_rows),
            "working_now_count": len(working), "people_working_now": len({_person_key(r["operator"]) for r in working}),
            "working_now": working[:50],
            "likely_forgotten_clock_outs_count": len(forgotten), "people_with_forgotten_clock_outs": len({_person_key(r["operator"]) for r in forgotten}),
            "likely_forgotten_clock_outs": forgotten[:50],
            "rule": f"Working now = clocked in on the kiosk within the last {window:g} hours with no clock-out (the MES production report rule). "
                    "Older open entries are probably missed clock-outs, not people working now. Counts are entries; one person can have several open entries. "
                    "The MES dashboard's Shop Floor Now panel lists every open timer (timers_running_count): asked who has a timer running, give that "
                    "count and name them, then say which are probably missed clock-outs; never say no timer is running when there are open ones.",
        }
        if match.get("projectId") or match.get("machineCode"):
            closed = {**match, "clockOutTime": {"$ne": None}}
            result["last_completed_entries"] = [
                {**row(o), "clocked_out_at": o.get("clockOutTime"), "open_for_hours": None}
                for o in db["timelogs"].find(closed, {**fields, "clockOutTime": 1}).sort("clockOutTime", -1).limit(5)
            ]
        ids = list(dict.fromkeys(r["project"] for r in working + result.get("last_completed_entries", []) if r.get("project")))[:20]
        if ids:
            made = {a["_id"]: a for a in db["timelogs"].aggregate([
                {"$match": {"projectId": {"$in": ids}, "clockOutTime": {"$exists": True}}},
                {"$group": {"_id": "$projectId", "produced": {"$sum": {"$ifNull": ["$qtyProduced", 0]}}, "rejected": {"$sum": {"$ifNull": ["$qtyRejected", 0]}}}},
            ])}
            jobs = db["pl_projects"].find({"projectId": {"$in": ids}}, {"projectId": 1, "partName": 1, "status": 1, "totalQty": 1, "finalProducedQty": 1, "finalRejectedQty": 1})
            running = {r["project"] for r in working}
            result["job_quantities"] = [{**job_quantities(j, made.get(j["projectId"])), "running_now": j["projectId"] in running} for j in jobs]
            result["job_quantities_rule"] = JOB_QUANTITIES_RULE
        return serialize_mongo(result)
    except Exception as e:  # noqa: BLE001
        return _mes_error_response("get_clocked_in_now", e, db_name)


def get_my_work(days_ahead: int = 3) -> Dict[str, Any]:
    """
    The signed-in person's own shop-floor picture: their shift and machine assignments today and the next few days,
    what they are clocked in on now, hours this week, and the active jobs on the machines they are rostered to,
    most urgent first. Use for "my next job", "what should I work on", "my machine today", "my shift", "what am I
    clocked in on", "my jobs", "my hours this week".

    Args:
        days_ahead: How many days after today to include in the roster (default 3, maximum 14). For a shift on a later week use get_shift_roster with operator='me' and period 'next week'.

    Returns:
        Who is asking, roster rows, the open clock-in if any, hours this week and jobs on their machines.
    """
    db_name = None
    try:
        db = get_mes_db()
        db_name = db.name
        user = current_user()
        names = operator_names(db, user)
        if not names:
            return NOT_SIGNED_IN
        today = ist_today()
        end = today + timedelta(days=1 + max(0, min(int(days_ahead or 3), 14)))
        rx, _ = _operator_regex(db, "me")
        machines = {str(m["_id"]): m.get("code") for m in db["pl_machines"].find({}, {"code": 1})}
        mnames = _machine_names(db)
        roster = [
            {"date": str(r["date"])[:10], "shift": r.get("shift"), "machine": machines.get(str(r.get("machineId"))),
             "machine_name": mnames.get(machines.get(str(r.get("machineId"))))}
            for r in db["pl_shift_rosters"].find({"operatorName": rx, "date": {"$gte": today, "$lt": end}}).sort([("date", 1), ("shift", 1)])
        ]
        week_start = today - timedelta(days=today.weekday())
        hours = list(db["timelogs"].aggregate([
            {"$match": {"operatorName": rx, "clockOutTime": {"$ne": None}, "clockInTime": {"$gte": week_start, "$lt": week_start + timedelta(days=7)}}},
            {"$group": {"_id": None, "h": {"$sum": {"$ifNull": ["$totalHours", 0]}}, "n": {"$sum": 1}}},
        ]))
        clocked_in = list(db["timelogs"].find({"operatorName": rx, "clockOutTime": None},
                                             {"_id": 0, "clockInTime": 1, "activityType": 1, "machineCode": 1, "projectId": 1}).sort("clockInTime", -1).limit(3))
        codes = sorted({r["machine"] for r in roster if r["machine"]})
        machines_basis = "rostered in this window"
        upcoming: List[Dict[str, Any]] = []
        if not roster:  # nothing planned in the window: show what is planned next, and fall back to the machines they last worked on
            upcoming = [
                {"date": str(r["date"])[:10], "shift": r.get("shift"), "machine": machines.get(str(r.get("machineId")))}
                for r in db["pl_shift_rosters"].find({"operatorName": rx, "date": {"$gte": end}}).sort("date", 1).limit(5)
            ]
            recent = db["timelogs"].distinct("machineCode", {"operatorName": rx, "clockInTime": {"$gte": today - timedelta(days=7)}})
            codes = sorted(c for c in recent if c)
            machines_basis = "machines you clocked in on in the last 7 days (nothing rostered in this window)"
        jobs = []
        if codes:
            jobs = list(db["pl_projects"].find(
                {"status": {"$in": ["In Production", "Ready for Production"]}, "operations.machineCode": {"$in": codes}},
                {"_id": 0, "projectId": 1, "partName": 1, "partNumber": 1, "status": 1, "priority": 1, "dueDate": 1, "totalQty": 1, "rmStatus": 1, "programAvailable": 1,
                 "material": 1, "grade": 1, "plannedRm": 1},
            ).sort([("dueDate", 1)]).limit(15))
        nothing_on_record = not (roster or upcoming or clocked_in or codes or hours)
        return serialize_mongo({
            "instance": "MES", "source_database": "MES", "database": db_name,
            "signed_in_as": {"name": (user or {}).get("name") or names[0], "role": (user or {}).get("role") or None, "matched_names": names},
            **({"nothing_on_record": f"You DO know who is asking: {(user or {}).get('name') or names[0]}. The shop-floor data has no shifts, clock-ins or machines for this person (common for office and administrator accounts), so there is no personal next job. Say exactly that, and offer to look at jobs by machine or at the production queue instead."} if nothing_on_record else {}),
            "roster": roster,
            "assigned_today": [r for r in roster if r["date"] == str(today)[:10]],
            "clocked_in_now": clocked_in,
            "hours_this_week": round(float(hours[0]["h"]), 1) if hours else 0.0,
            "entries_this_week": hours[0]["n"] if hours else 0,
            "active_jobs_on_my_machines": jobs,
            "next_rostered_after_window": upcoming,
            "machines_considered": codes,
            "machines_basis": machines_basis,
            "note": "Jobs are projects In Production or Ready for Production with an operation on those machines, earliest due date first. The roster is planned, not attendance.",
        })
    except Exception as e:  # noqa: BLE001
        return _mes_error_response("get_my_work", e, db_name)


# ---- MES dashboard figures (rules copied from precilayer-mes-system: shared/jobOrderStatus.ts,
# server/modules/preci/services/dashboardSummary.ts and dashboardAttention.ts)
_TERMINAL = ["Dispatched", "Cancelled"]
_EFFECTIVE_STATUS = {  # outsourced jobs show their supplier stage, not the production status
    "$cond": [
        {"$in": ["$status", _TERMINAL]}, "$status",
        {"$cond": [
            {"$eq": ["$manufacturingMode", "Outsourced"]},
            {"$cond": [
                {"$eq": [{"$ifNull": ["$externalStatus", ""]}, ""]},
                {"$cond": [{"$eq": ["$status", "Ready to Dispatch"]}, "$status", "Planned"]},
                "$externalStatus",
            ]},
            {"$cond": [{"$eq": [{"$ifNull": ["$status", ""]}, ""]}, "Unplanned", "$status"]},
        ]},
    ]
}
_NOT_OVERDUE = ["Unplanned", "On Hold", "Dispatched", "Cancelled"]


def overdue_job(now: datetime) -> Dict[str, Any]:
    """The MES dashboard's overdue rule as an expression: the due date has passed and the job is not Unplanned, On Hold,
    Dispatched or Cancelled (by its effective status)."""
    return {"$and": [{"$eq": [{"$type": "$dueDate"}, "date"]}, {"$lt": ["$dueDate", now]}, {"$not": [{"$in": [_EFFECTIVE_STATUS, _NOT_OVERDUE]}]}]}


_POST_PRODUCTION = ["In QC", "QC", "QC Rejected", "Ready to Dispatch", "Dispatched", "Cancelled"]


def get_mes_dashboard_summary() -> Dict[str, Any]:
    """
    The MES dashboard's headline numbers, computed with the dashboard's own rules: Active Jobs, In Production,
    Overdue, Production Overdue, Open Quality jobs, jobs needing attention (overdue, unplanned past due, on hold),
    and the job count per stage. Use for "how many active jobs", "how many jobs are overdue", "jobs in production",
    "jobs on hold", "what needs attention", "open rework / remake jobs".

    Returns:
        The figures with the rule used for each. These match the numbers on the MES dashboard page.
    """
    db_name = None
    try:
        db = get_mes_db()
        db_name = db.name
        now = datetime.utcnow()
        eff = _EFFECTIVE_STATUS
        past_due = {"dueDate": {"$type": "date", "$lt": now}}
        overdue = {**past_due, "$expr": {"$not": [{"$in": [eff, _NOT_OVERDUE]}]}}
        unplanned = {**past_due, "$expr": {"$eq": [eff, "Unplanned"]}}
        on_hold = {"$expr": {"$eq": [eff, "On Hold"]}}
        facet = {
            "statusCounts": [{"$group": {"_id": {"$ifNull": ["$s", "Unplanned"]}, "count": {"$sum": 1}}}],
            "overdue": [{"$match": overdue}, {"$count": "n"}],
            "unplanned_overdue": [{"$match": unplanned}, {"$count": "n"}],
            "on_hold": [{"$match": on_hold}, {"$count": "n"}],
            "attention": [{"$match": {"$or": [overdue, unplanned, on_hold]}}, {"$count": "n"}],
            "quality": [{"$match": {"repeatType": {"$in": ["Rework", "Remake", "Repair"]}, "status": {"$nin": _TERMINAL}}},
                        {"$group": {"_id": "$repeatType", "n": {"$sum": 1}}}],
            "production_overdue": [
                {"$match": {"productionDueDate": {"$type": "date"}, "prodCompleteDate": {"$in": [None]},
                            "finalQtyCapturedAt": {"$in": [None]}, "status": {"$nin": _POST_PRODUCTION}}},
                {"$match": {"$expr": {"$lte": [{"$add": ["$productionDueDate", 86_400_000]}, now]}}},
                {"$count": "n"},
            ],
        }
        res = list(db["pl_projects"].aggregate([{"$addFields": {"s": eff}}, {"$facet": facet}]))[0]
        counts = {r["_id"]: r["count"] for r in res["statusCounts"]}
        one = lambda k: (res[k][0]["n"] if res[k] else 0)  # noqa: E731
        quality = {r["_id"]: r["n"] for r in res["quality"]}
        return serialize_mongo({
            "instance": "MES", "source_database": "MES", "database": db_name,
            "active_jobs": sum(c for st, c in counts.items() if st not in ("Dispatched", "Cancelled", "Unplanned")),
            "in_production": sum(counts.get(st, 0) for st in ("In Production", "In QC", "QC", "Incoming QC", "In External Processing")),
            "overdue_jobs": one("overdue"),
            "production_overdue_jobs": one("production_overdue"),
            "open_quality_jobs": sum(quality.values()),
            "open_quality_by_type": quality,
            "on_hold_jobs": one("on_hold"),
            "unplanned_past_due_jobs": one("unplanned_overdue"),
            "needs_attention_jobs": one("attention"),
            "jobs_per_stage": dict(sorted(counts.items(), key=lambda kv: -kv[1])),
            "rules": {
                "active_jobs": "Every job whose stage is not Dispatched, Cancelled or Unplanned. Outsourced jobs are counted by their supplier stage (for example In Transit).",
                "in_production": "Jobs in the stages In Production, In QC, QC, Incoming QC or In External Processing.",
                "overdue_jobs": "Due date has passed and the job is not Unplanned, On Hold, Dispatched or Cancelled.",
                "production_overdue_jobs": "Production due date (whole day) has passed with no production completion or final count, and the job is not yet in QC, dispatch or cancelled.",
                "open_quality_jobs": "Rework, remake or repair jobs not yet dispatched or cancelled.",
                "needs_attention_jobs": "Overdue, unplanned past due, or on hold: the dashboard's Needs Attention panel (by board).",
                "needs_attention_label": "The dashboard shows two figures named Needs Attention: the top tile is overdue_jobs and the panel is "
                                         "needs_attention_jobs. Asked how many need attention, give both and say which is which.",
                "note": "This is not the same as 'projects in the production list'. The Project Tracker counts Unplanned jobs as active as well.",
            },
        })
    except Exception as e:  # noqa: BLE001
        return _mes_error_response("get_mes_dashboard_summary", e, db_name)


def get_mes_users_summary(role: Optional[str] = None, not_signed_in_days: Optional[int] = None) -> Dict[str, Any]:
    """
    MES user accounts: how many users there are, how many per role, who holds a role, and who has not signed in
    recently. Use for "how many users do we have and in which roles", "who has the administrator role in MES",
    "which users have not logged in for 30 days", "who is inactive". These are MES users, not MAKE (ERP) users.

    Args:
        role: Optional role name or label to list the people in it (for example 'administrator', 'QC Engineer').
        not_signed_in_days: Optional. Only list users whose last sign-in is older than this many days (never signed in counts).

    Returns:
        Counts by role and by active/inactive, and a user list (username, name, role, active, last sign-in, days since).
    """
    db_name = None
    try:
        db = get_mes_db()
        db_name = db.name
        labels = {r["name"]: r.get("label") or r["name"] for r in db["pl_roles"].find({}, {"name": 1, "label": 1})}
        today = datetime.utcnow()
        users = []
        for u in db["users"].find({}, {"username": 1, "firstName": 1, "lastName": 1, "role": 1, "isActive": 1, "lastLogin": 1}):
            last = u.get("lastLogin") if isinstance(u.get("lastLogin"), datetime) else None
            users.append({
                "username": u.get("username"),
                "name": f"{u.get('firstName') or ''} {u.get('lastName') or ''}".strip() or None,
                "role": labels.get(u.get("role"), u.get("role")), "role_key": u.get("role"),
                "active": u.get("isActive") is not False,
                "last_sign_in": last, "days_since_sign_in": (today - last).days if last else None,
            })
        by_role: Dict[str, int] = {}
        for u in users:
            by_role[u["role"]] = by_role.get(u["role"], 0) + 1
        shown = users
        if role and role.strip():
            key = re.sub(r"[^a-z0-9]", "", role.lower())
            shown = [u for u in shown if key in (re.sub(r"[^a-z0-9]", "", str(u["role"]).lower()), re.sub(r"[^a-z0-9]", "", str(u["role_key"]).lower()))]
        if not_signed_in_days is not None:
            shown = [u for u in shown if u["days_since_sign_in"] is None or u["days_since_sign_in"] > int(not_signed_in_days)]
        shown.sort(key=lambda u: (u["days_since_sign_in"] is None, -(u["days_since_sign_in"] or 0)))
        return serialize_mongo({
            "instance": "MES", "source_database": "MES", "database": db_name,
            "total_users": len(users),
            "active_users": sum(1 for u in users if u["active"]), "inactive_users": sum(1 for u in users if not u["active"]),
            "users_by_role": dict(sorted(by_role.items(), key=lambda kv: -kv[1])),
            "filter": {"role": role or None, "not_signed_in_days": not_signed_in_days},
            "users_listed": len(shown[:100]), "users": [{k: v for k, v in u.items() if k != "role_key"} for u in shown[:100]],
        })
    except Exception as e:  # noqa: BLE001
        return _mes_error_response("get_mes_users_summary", e, db_name)


def _js_round2(x: float) -> float:
    """Math.round(x * 100) / 100 as JavaScript rounds it (halves go up), so the figures equal the MES Reports page."""
    return math.floor(x * 100 + 0.5) / 100


def machine_run_hours(logs: List[Dict[str, Any]], window_start: datetime, window_end: datetime) -> Dict[str, float]:
    """Hours each machine had a timer running in the window. The MES Reports page merges overlapping timers on one machine
    (shift handover, crew members, a timer left running) and clips them to the window, so every hour counts once."""
    by_machine: Dict[str, List[List[datetime]]] = defaultdict(list)
    for log in logs:
        code, start, end = log.get("machineCode"), log.get("clockInTime"), log.get("clockOutTime")
        if not code or not isinstance(start, datetime) or not isinstance(end, datetime):
            continue
        s, e = max(start, window_start), min(end, window_end)
        if e <= s:
            continue
        by_machine[code].append([s, e])
    out: Dict[str, float] = {}
    for code, spans in by_machine.items():
        spans.sort(key=lambda x: x[0])
        total = timedelta(0)
        cur_s, cur_e = spans[0]
        for s, e in spans[1:]:
            if s > cur_e:
                total += cur_e - cur_s
                cur_s, cur_e = s, e
            elif e > cur_e:
                cur_e = e
        total += cur_e - cur_s
        out[code] = total.total_seconds() / 3600
    return out


def count_working_days(range_start: datetime, range_end: datetime, working_days: List[int], holidays: set) -> int:
    """Days from range_start's date to range_end's date (both included) that are working days and not holidays.
    working_days uses the MES setting's numbers (Sunday 0 ... Saturday 6); holidays are 'YYYY-MM-DD' strings."""
    count = 0
    day = datetime(range_start.year, range_start.month, range_start.day)
    last = datetime(range_end.year, range_end.month, range_end.day)
    while day <= last:
        if (day.weekday() + 1) % 7 in working_days and day.date().isoformat() not in holidays:
            count += 1
        day += timedelta(days=1)
    return count


def machine_utilisation(machines: List[Dict[str, Any]], logs: List[Dict[str, Any]], downtime: List[Dict[str, Any]],
                        range_start: datetime, range_end: datetime, working_day_count: int) -> Dict[str, Any]:
    """Per machine and fleet utilisation by the MES Reports page's rules (resource-utilization): logged run hours (overlaps once)
    over capacity hours (the machine's hours per day, 8 if unset, times working days); effective also takes off logged downtime."""
    run = machine_run_hours(logs, range_start, range_end)
    down_min: Dict[str, float] = defaultdict(float)
    for d in downtime:
        if d.get("machineCode"):
            down_min[d["machineCode"]] += d.get("durationMinutes") or 0
    rows = []
    for m in machines:
        code = m.get("code")
        logged = run.get(code, 0)
        downtime_h = _js_round2(down_min.get(code, 0) / 60)
        capacity = _js_round2((m.get("capacityHoursPerDay") or 8) * working_day_count)
        effective = max(logged - downtime_h, 0)
        rows.append({
            "code": code, "name": m.get("name"), "category": m.get("category"), "status": m.get("status"),
            "loggedHours": _js_round2(logged), "downtimeHours": downtime_h, "capacityHours": capacity, "workingDays": working_day_count,
            "utilizationPct": _js_round2(logged / capacity * 100) if capacity > 0 else 0,
            "effectiveUtilPct": _js_round2(effective / capacity * 100) if capacity > 0 else 0,
        })
    active = [r for r in rows if str(r.get("status") or "").lower() != "retired"]
    fleet_logged = sum(r["loggedHours"] for r in active)
    fleet_capacity = sum(r["capacityHours"] for r in active)
    return {"machines": rows, "fleet": {
        "activeMachineCount": len(active), "totalMachineCount": len(rows), "workingDays": working_day_count,
        "loggedHours": _js_round2(fleet_logged), "capacityHours": _js_round2(fleet_capacity),
        "utilizationPct": _js_round2(fleet_logged / fleet_capacity * 100) if fleet_capacity > 0 else 0,
    }}


# The Reports page opens with only jobs in these statuses selected, so its cards count time on those jobs alone.
REPORTS_PAGE_DEFAULT_STATUSES = ["In QC", "QC", "In External Processing", "Ready to Dispatch", "Dispatched"]


def get_machine_utilisation_report(period: Optional[str] = None, machine: Optional[str] = None, limit: int = 20) -> Dict[str, Any]:
    """
    Machine utilisation exactly as the MES Reports page (Time & Utilization, Resource Utilization) calculates it, per machine and
    for the whole fleet: run hours (overlapping timers on one machine counted once), capacity hours (the machine's hours per
    day times the working days, after weekends and holidays), utilisation %, downtime hours and effective utilisation %.
    Use for "machine utilisation", "how busy is each machine", "idle capacity", "which machine is least used", "fleet
    utilisation this month". Never work utilisation out from operator hours or logged hours yourself.
    OEE is not tracked in MES (it has no ideal cycle time per part); say so and give utilisation, downtime and the quality
    figures instead of calculating an OEE.

    Args:
        period: Plain words: 'this week', 'last week', 'this month', 'last month', 'last 30 days', 'november', '2026-11'.
            Empty or 'last 30 days' means exactly 30 days back from this moment until now, like the Reports page. A period that is still running counts up to now.
        machine: Optional machine code or name ('VMC-1', 'umc500').
        limit: Maximum machines to list (default 20, busiest first).

    Returns:
        fleet totals and per-machine logged hours, capacity hours, utilisation %, downtime and effective utilisation %.
    """
    db_name = None
    try:
        db = get_mes_db()
        db_name = db.name
        now = datetime.utcnow()
        start, end, label = parse_period(period)
        if not (period or "").strip() or (period or "").strip().lower() in ("last 30 days", "30 days", "past 30 days"):
            start, end, label = now - timedelta(days=30), now + timedelta(milliseconds=1), "last 30 days (from this time 30 days ago until now, as the Reports page counts it)"
        elif start is None or end is None:
            start, end, label = now - timedelta(days=30), now + timedelta(milliseconds=1), "last 30 days (from this time 30 days ago until now, as the Reports page counts it)"
        range_start, range_end = start, min(end - timedelta(milliseconds=1), now)
        if range_end < range_start:
            return {"period": label, "note": "That period has not started yet, so there is no utilisation to report."}
        settings = db["pl_settings"].find_one({}, {"workingDays": 1}) or {}
        working_days = settings.get("workingDays") or [1, 2, 3, 4, 5, 6]
        holidays = {h["date"].date().isoformat() for h in db["pl_holidays"].find({}, {"date": 1}) if isinstance(h.get("date"), datetime)}
        days = count_working_days(range_start, range_end, working_days, holidays)
        machines = list(db["pl_machines"].find({}, {"code": 1, "name": 1, "category": 1, "status": 1, "capacityHoursPerDay": 1}))
        logs = list(db["timelogs"].find({"clockOutTime": {"$exists": True, "$gt": range_start}, "clockInTime": {"$lte": range_end},
                                          "machineCode": {"$exists": True, "$ne": ""}}, {"machineCode": 1, "clockInTime": 1, "clockOutTime": 1, "projectId": 1}))
        downtime = list(db["downtimelogs"].find({"date": {"$gte": range_start, "$lte": range_end}, "machineCode": {"$exists": True, "$ne": ""}},
                                                 {"machineCode": 1, "durationMinutes": 1}))
        result = machine_utilisation(machines, logs, downtime, range_start, range_end, days)
        screen_ids = {p["projectId"] for p in db["pl_projects"].find({"status": {"$in": REPORTS_PAGE_DEFAULT_STATUSES}}, {"projectId": 1}) if p.get("projectId")}
        screen = machine_utilisation(machines, [l for l in logs if l.get("projectId") in screen_ids], downtime, range_start, range_end, days)
        rows = result["machines"]
        note = None
        if machine and machine.strip():
            codes = set(resolve_machine_codes(db, machine))
            rows = [r for r in rows if r["code"] in codes]
            if not codes:
                note = f"No machine called '{machine}' was found in the machine list."
        cap = max(1, min(int(limit or 20), 50))
        rows = sorted(rows, key=lambda r: r["utilizationPct"], reverse=True)[:cap]
        out = {
            "instance": "MES", "source_database": "MES", "database": db_name,
            "period": label, "window": f"{range_start:%Y-%m-%d} to {range_end:%Y-%m-%d}",
            "fleet": result["fleet"], "machines": rows,
            "reports_page_default_view": {
                "about": "The MES Reports page opens with only jobs in these statuses selected: " + ", ".join(REPORTS_PAGE_DEFAULT_STATUSES) + ". Its cards and table count time on those jobs only "
                         "(jobs still In Production are left out), so they read lower than the whole shop above. Report the whole-shop figures as the answer and say what the Reports "
                         "page shows by default when the user compares with it, or give these when they ask for what the Reports page shows.",
                "fleet": screen["fleet"],
                "machines": [{k: r[k] for k in ("code", "loggedHours", "utilizationPct", "effectiveUtilPct")} for r in screen["machines"] if not machine or r["code"] in {x["code"] for x in rows}],
            },
            "definition": "Utilisation % = run hours (overlapping timers on one machine counted once) / capacity hours (the machine's hours per "
                          "day, 8 if not set, times working days). Effective % also takes off logged downtime. This is the MES Reports page's own figure. "
                          "It can be over 100% when a machine runs more hours than its daily capacity setting (for example two shifts on an 8 hour "
                          "setting): say so and suggest checking the machine's capacity hours per day; do not change the number. "
                          "fleet covers all machines even when one machine is asked for.",
            "oee_note": "MES does not track OEE. Do not calculate it; report utilisation, downtime and quality instead.",
        }
        if note:
            out["machine_note"] = note
        return serialize_mongo(out)
    except Exception as e:  # noqa: BLE001
        return _mes_error_response("get_machine_utilisation_report", e, db_name)


def _person_name(u: Optional[Dict[str, Any]]) -> Optional[str]:
    if not u:
        return None
    return (" ".join(x for x in (u.get("firstName"), u.get("lastName")) if x).strip()) or u.get("username")


def inspection_pass_rate(passed: int, failed: int) -> Optional[float]:
    """Pass rate over inspections that have a result (passed + failed); pending and in progress are not counted."""
    decided = passed + failed
    return round(100 * passed / decided, 1) if decided else None


def get_inspection_report(period: Optional[str] = None, status: Optional[str] = None, inspection_type: Optional[str] = None,
                          job: Optional[str] = None, inspector: Optional[str] = None, limit: int = 10) -> Dict[str, Any]:
    """
    Quality inspections the way the MES Inspections list shows them (archived inspections are hidden): counts by result and type,
    the pass rate, and the matching inspections with inspector, job, date and notes. Use for "which inspection failed last",
    "who was the inspector", "failed inspections this month", "inspections for job 608TS-277", "how many inspections are pending",
    "inspections done by <name>", "failed receiving inspections and their suppliers" (inspection_type 'receiving': a receiving
    inspection names its supplier). Do not use a free-form query for inspections.

    Args:
        period: Plain words for the inspection date: 'today', 'this week', 'last month', 'november', '2026-11'. Empty means all time.
        status: 'passed', 'failed', 'pending' or 'in_progress'.
        inspection_type: 'receiving', 'in_process' or 'final'.
        job: Job or project reference (a part of the job key, such as '608TS-277' or '608TS').
        inspector: Part of the inspector's name or username.
        limit: Maximum inspections to list, newest first (default 10, at most 50).

    Returns:
        Totals by status and type, the pass rate, and the matching inspections (newest first).
    """
    db_name = None
    try:
        db = get_mes_db()
        db_name = db.name
        start, end, label = parse_period(period)
        match: Dict[str, Any] = {"deletedAt": None, **_date_filter("inspectionDate", start, end)}
        if status and status.strip():
            match["status"] = status.strip().lower().replace(" ", "_")
        if inspection_type and inspection_type.strip():
            match["inspectionType"] = inspection_type.strip().lower().replace(" ", "_").replace("-", "_")
        if job and job.strip():
            match["jobKey"] = {"$regex": re.escape(job.strip()), "$options": "i"}
        note = None
        if inspector and inspector.strip():
            rx = {"$regex": re.escape(inspector.strip()), "$options": "i"}
            ids = [u["_id"] for u in db["users"].find({"$or": [{"firstName": rx}, {"lastName": rx}, {"username": rx}]}, {"_id": 1})]
            if not ids:
                note = f"No MES user matches '{inspector}'."
            match["inspectorId"] = {"$in": ids}
        by_status: Dict[str, int] = defaultdict(int)
        by_type: Dict[str, Dict[str, int]] = defaultdict(lambda: defaultdict(int))
        for r in db["qualityinspections"].aggregate([{"$match": match}, {"$group": {"_id": {"type": "$inspectionType", "status": "$status"}, "n": {"$sum": 1}}}]):
            by_status[r["_id"].get("status") or "unknown"] += r["n"]
            by_type[r["_id"].get("type") or "unknown"][r["_id"].get("status") or "unknown"] += r["n"]
        cap = max(1, min(int(limit or 10), 50))
        rows = list(db["qualityinspections"].find(match, {"inspectionNumber": 1, "jobKey": 1, "inspectionType": 1, "status": 1, "overallResult": 1, "inspectionDate": 1,
                                                          "inspectorId": 1, "notes": 1, "isExternal": 1, "supplierName": 1}).sort([("inspectionDate", -1), ("createdAt", -1)]).limit(cap))
        users = {u["_id"]: u for u in db["users"].find({"_id": {"$in": [r.get("inspectorId") for r in rows if r.get("inspectorId")]}}, {"firstName": 1, "lastName": 1, "username": 1})}
        listed = [{"inspection": (re.match(r"INS-\d+", r.get("inspectionNumber") or "") or [r.get("inspectionNumber")])[0], "job": r.get("jobKey"), "type": r.get("inspectionType"), "status": r.get("status"),
                   "result": r.get("overallResult"), "date": r.get("inspectionDate"), "inspector": _person_name(users.get(r.get("inspectorId"))),
                   "supplier": r.get("supplierName") or None, "notes": (r.get("notes") or "")[:200] or None} for r in rows]
        out = {
            "instance": "MES", "source_database": "MES", "database": db_name, "period": label,
            "total": sum(by_status.values()), "by_status": dict(by_status),
            "pass_rate_percent": inspection_pass_rate(by_status.get("passed", 0), by_status.get("failed", 0)),
            "by_type": [{"type": t, **st, "pass_rate_percent": inspection_pass_rate(st.get("passed", 0), st.get("failed", 0))} for t, st in by_type.items()],
            "inspections": listed,
            "definition": "Archived (deleted) inspections are left out, as on the MES Inspections list. Pass rate = passed / (passed + failed); pending and in-progress ones are not counted.",
        }
        if note:
            out["inspector_note"] = note
        if not out["total"] and any((v or "").strip() for v in (status, inspection_type, job, inspector)):
            in_period = db["qualityinspections"].count_documents({"deletedAt": None, **_date_filter("inspectionDate", start, end)})
            out["no_match_note"] = (f"No inspection matches these filters; {in_period} inspections exist in this period without them. "
                                    "Say what was searched for, never that there are no inspections at all.")
        return serialize_mongo(out)
    except Exception as e:  # noqa: BLE001
        return _mes_error_response("get_inspection_report", e, db_name)


_RM_PAST = ("Fully Used", "Returned", "Rejected")


def _rm_on_hold(i: Dict[str, Any]) -> bool:
    return i.get("status") == "On Hold" or (i.get("inspection") or {}).get("decision") == "On Hold" or i.get("inheritedStockHold") is True


def _rm_stock_available(i: Dict[str, Any]) -> bool:
    return i.get("status") == "In Stock" and not _rm_on_hold(i) and not i.get("quarantineHold")


def rm_held_ids(lots: List[Dict[str, Any]]) -> set:
    """Stock on hold or quarantined, plus every split lot descended from it (the MES app's heldRmIds)."""
    held = {str(l["_id"]) for l in lots if _rm_on_hold(l) or l.get("quarantineHold")}
    by_stock = {l.get("stockId"): str(l["_id"]) for l in lots}
    changed = True
    while changed:
        changed = False
        for lot in lots:
            parent = str(lot["splitFromId"]) if lot.get("splitFromId") else by_stock.get(lot.get("parentStockId"))
            if parent and parent in held and str(lot["_id"]) not in held:
                held.add(str(lot["_id"]))
                changed = True
    return held


def raw_material_kpis(lots: List[Dict[str, Any]]) -> Dict[str, Any]:
    """The Raw Materials page's header cards: active items, ordered, pending inspection, in stock, partially used, quarantined,
    past items and active stock value, over all stock (the MES app's buildRawMaterialsAux)."""
    held = rm_held_ids(lots)
    kpi = {"ordered": 0, "pendingInsp": 0, "inStock": 0, "partial": 0, "past": 0, "quarantined": 0, "totalValue": 0, "total": 0}
    for row in lots:
        i = {**row, "inheritedStockHold": True} if str(row["_id"]) in held and not _rm_on_hold(row) and not row.get("quarantineHold") else row
        status = i.get("status")
        if status == "Ordered":
            kpi["ordered"] += 1
        elif status == "Pending Inspection":
            kpi["pendingInsp"] += 1
        elif _rm_stock_available(i):
            kpi["inStock"] += 1
        elif status == "Partially Used":
            kpi["partial"] += 1
        if status in _RM_PAST:
            kpi["past"] += 1
        if i.get("quarantineHold"):
            kpi["quarantined"] += 1
        if _rm_stock_available(i) or (status == "Returned" and not _rm_on_hold(i) and not i.get("quarantineHold")):
            kpi["totalValue"] += i.get("totalPrice") or 0
        if status not in _RM_PAST:
            kpi["total"] += 1
    return kpi


def get_raw_material_report(search: Optional[str] = None, job: Optional[str] = None, status: Optional[str] = None, period: Optional[str] = None,
                            limit: int = 15) -> Dict[str, Any]:
    """
    Raw material stock with its traceability: heat number, lot number, batch, material certificate number, test certificate
    documents, supplier, PO, rack and location, and the jobs it was linked to. Use for "what material is job 608TS-277 made from",
    "which heat or lot number", "material certificate for ...", "which stock came from supplier X", "what aluminium 6061 do we
    have", "material on hold", "stock ordered but not received", "which raw materials are below minimum stock", and with a
    period for material movements: stock received, issued to jobs and returned to the supplier ("material movements today").

    Args:
        search: Words from the stock id, material, grade, heat, lot, batch or certificate number, supplier, PO number, rack or location.
        job: Job reference the stock was linked to (such as '608TS-277').
        status: 'In Stock', 'Partially Used', 'Fully Used', 'Ordered' or 'Returned'.
        period: Plain words ('today', 'this week', 'last month') to list the stock received, issued and returned in it.
        limit: Maximum stock records to list, newest first (default 15, at most 50).

    Returns:
        Counts by status and the matching stock records with their traceability details.
    """
    db_name = None
    try:
        db = get_mes_db()
        db_name = db.name
        cap = max(1, min(int(limit or 15), 50))
        match: Dict[str, Any] = {}
        and_: List[Dict[str, Any]] = []
        if status and status.strip():
            and_.append({"status": {"$regex": "^" + re.escape(status.strip().replace("_", " ")) + "$", "$options": "i"}})
        if job and job.strip():
            and_.append({"$or": [{"linkedJobIds": {"$regex": re.escape(job.strip()), "$options": "i"}}, {"jobLinkHistory.jobId": {"$regex": re.escape(job.strip()), "$options": "i"}}]})
        if search and search.strip():
            rx = {"$regex": re.escape(search.strip()), "$options": "i"}
            and_.append({"$or": [{f: rx} for f in ("stockId", "material", "grade", "heatNumber", "lotNumber", "batchNumber", "materialCertNo", "supplier", "poNumber", "rack", "location", "invoiceNumber")]})
        if and_:
            match = {"$and": and_}
        counts = {str(r["_id"]): r["n"] for r in db["pl_raw_materials"].aggregate([{"$match": match}, {"$group": {"_id": "$status", "n": {"$sum": 1}}}])}
        lots = list(db["pl_raw_materials"].find({}, {"stockId": 1, "parentStockId": 1, "splitFromId": 1, "status": 1, "inspection.decision": 1, "quarantineHold": 1, "totalPrice": 1}))
        page = raw_material_kpis(lots)
        rows = list(db["pl_raw_materials"].find(match).sort("createdAt", -1).limit(cap))
        stock = [{
            "stock_id": r.get("stockId"), "material": r.get("material"), "grade": r.get("grade"), "type": r.get("stockType"), "dimensions": r.get("dimensions"),
            "quantity": r.get("quantity"), "unit": r.get("unit"), "withdrawn_quantity": r.get("withdrawnQuantity"), "status": r.get("status"),
            "on_quarantine_hold": bool(r.get("quarantineHold")), "heat_number": r.get("heatNumber") or None, "lot_number": r.get("lotNumber") or None,
            "batch_number": r.get("batchNumber") or None, "material_certificate_number": r.get("materialCertNo") or None,
            "test_certificate_documents": len(r.get("mtcDocuments") or []), "supplier": r.get("supplier") or None, "po_number": r.get("poNumber") or None,
            "received_date": r.get("receivedDate"), "location": r.get("location") or None, "rack": r.get("rack") or None, "linked_jobs": r.get("linkedJobIds") or [],
        } for r in rows]
        movements = None
        start, end, label = parse_period(period) if period and period.strip() else (None, None, None)
        if start is not None:
            # A partial withdrawal splits off a lot that copies the parent's received date: only original lots were received.
            received = {**match, "parentStockId": {"$in": [None, ""]}, **_date_filter("receivedDate", start, end)}
            returned = {**match, **_date_filter("returnedAt", start, end)}
            issued = [{"$match": match}, {"$unwind": "$withdrawals"}, {"$match": _date_filter("withdrawals.date", start, end)}]

            def lot(r: Dict[str, Any]) -> Dict[str, Any]:
                return {"stock_id": r.get("stockId"), "material": r.get("material"), "grade": r.get("grade"), "quantity": r.get("quantity"),
                        "unit": r.get("unit"), "supplier": r.get("supplier") or None}

            movements = {
                "period": label,
                "received_count": db["pl_raw_materials"].count_documents(received),
                "received": [{**lot(r), "received_date": r.get("receivedDate")} for r in db["pl_raw_materials"].find(received).sort("receivedDate", -1).limit(cap)],
                "issued_count": next(iter(db["pl_raw_materials"].aggregate(issued + [{"$count": "n"}])), {}).get("n", 0),
                "issued": [{"stock_id": r.get("stockId"), "material": r.get("material"), "grade": r.get("grade"),
                            "jobs": r["withdrawals"].get("jobIds") or [j for j in [r["withdrawals"].get("jobId")] if j],
                            "quantity": r["withdrawals"].get("quantityWithdrawn"), "whole_lot": bool(r["withdrawals"].get("isFullWithdrawal")),
                            "date": r["withdrawals"].get("date")}
                           for r in db["pl_raw_materials"].aggregate(issued + [{"$sort": {"withdrawals.date": -1}}, {"$limit": cap}])],
                "returned_to_supplier_count": db["pl_raw_materials"].count_documents(returned),
                "returned_to_supplier": [{**lot(r), "reason": r.get("returnReason") or None, "returned_at": r.get("returnedAt")}
                                         for r in db["pl_raw_materials"].find(returned).sort("returnedAt", -1).limit(cap)],
                "about": "Raw material moves as MES records them: lots received (by received date; a lot split off by a partial withdrawal "
                         "is not a new receipt), stock issued to jobs (withdrawals, by date) and lots returned to the supplier (by return "
                         "date). Lists are newest first; the counts are all of them in the period.",
            }
        return serialize_mongo({
            "instance": "MES", "source_database": "MES", "database": db_name, "matching_stock_records": sum(counts.values()), "by_status": counts,
            "page_summary": {"active_items": page["total"], "ordered": page["ordered"], "pending_inspection": page["pendingInsp"], "in_stock": page["inStock"],
                             "partially_used": page["partial"], "quarantined": page["quarantined"], "past_items": page["past"],
                             "active_stock_value": round(page["totalValue"], 2),
                             "about": "These are the Raw Materials page's header cards over ALL stock, whatever the search or filter. Active items exclude Fully Used, Returned and Rejected. Active stock value is the total price of stock that is available (In Stock and not on hold or quarantined; split lots of held stock are excluded too) plus returned stock. MES does hold this value: give it when asked and never say it is unavailable. Use this for any whole-stock count or value instead of adding up by_status."},
            "stock": stock,
            "note": "Heat, lot, batch and certificate numbers are shown as recorded; a blank means it was not entered for that stock. Never say a job has no material unless linked_jobs search returned nothing.",
            "minimum_stock_note": "MES keeps no minimum or reorder level for raw material, so it cannot say which materials are below minimum stock. Say so plainly and give the stock on hand instead; never invent a minimum.",
            **({"movements": movements} if movements else {}),
        })
    except Exception as e:  # noqa: BLE001
        return _mes_error_response("get_raw_material_report", e, db_name)


_TOOL_BUCKETS = (("qtyOnHand", "available"), ("qtyInUse", "in_use"), ("qtyAtRegrind", "at_regrind"), ("qtyAtRepair", "at_repair"), ("qtyScrapped", "scrapped"))


def tool_total_owned(d: Dict[str, Any]) -> float:
    """Cutting tools owned = the sum of the five status buckets (the Tool Library page's totalOwned)."""
    return sum((d.get(k) or 0) for k, _ in _TOOL_BUCKETS)


def tool_matches_status(d: Dict[str, Any], status: Optional[str]) -> bool:
    """The Tool Library page's status filter. Low stock is available <= reorder level (5 when none is set), so a tool with no stock counts."""
    s = (status or "").strip().upper().replace(" ", "_")
    if s == "IN_USE":
        return (d.get("qtyInUse") or 0) > 0
    if s == "AT_REGRIND":
        return (d.get("qtyAtRegrind") or 0) > 0
    if s == "AT_REPAIR":
        return (d.get("qtyAtRepair") or 0) > 0
    if s in ("SCRAPPED", "SCRAP"):
        return (d.get("qtyScrapped") or 0) > 0
    if s in ("LOW_STOCK", "LOW"):
        return (d.get("qtyOnHand") or 0) <= (d.get("reorderLevel") or 5)
    return True


def tool_assembly_location(assembly: Dict[str, Any], slot_by_assembly: Dict[str, Dict[str, Any]], machine_by_id: Dict[str, Dict[str, Any]]) -> Dict[str, Any]:
    """On Machine when a machine tool slot holds the assembly (the slot is the authority), otherwise In Spare at its crib location."""
    slot = slot_by_assembly.get(str(assembly.get("_id")))
    if slot:
        m = machine_by_id.get(str(slot.get("machineId"))) or {}
        return {"where": "On Machine", "machine": m.get("name") or m.get("code"), "machine_code": m.get("code"),
                "slot": slot.get("slotNumber"), "tool_number": slot.get("toolNumber")}
    return {"where": "In Spare", "crib_location": assembly.get("cribLocation") or None}


def get_tooling_report(search: Optional[str] = None, status: Optional[str] = None, machine: Optional[str] = None, limit: int = 20) -> Dict[str, Any]:
    """
    The Tool Library: cutting tool stock by status, where each tool assembly is (on which machine and slot, or in spare at which crib
    location), what is loaded on a machine, and recent tool movements (regrind, repair, scrap). Use for "how many end mills do we
    have", "tools out for regrind", "scrapped tools", "which tools are low in stock", "where is assembly EM-10 stored", "what tools
    are loaded on VMC-1", "tool crib stock value", "which tools are worn out". It uses the Tool Library page's own rules; do not add up tool counts yourself.

    Args:
        search: Words from a tool or assembly name, manufacturer, kind (DRILL, TAP, MILL_CUTTER...), assembly code or crib location.
        status: 'low_stock', 'in_use', 'at_regrind', 'at_repair' or 'scrapped' (tools with any quantity in that status).
        machine: Machine code or name to list the tool assemblies loaded in its slots.
        limit: Maximum tools and assemblies to list (default 20, at most 50).

    Returns:
        Totals by status over all cutting tools, the matching cutting tools with their quantities, matching assemblies with their
        location, loaded slots for a machine, and the latest tool movements.
    """
    db_name = None
    try:
        db = get_mes_db()
        db_name = db.name
        cap = max(1, min(int(limit or 20), 50))
        defs = list(db["pl_tool_definitions"].find({}))
        assemblies = list(db["pl_tool_assemblies"].find({}))
        slots = list(db["pl_machine_tool_slots"].find({}))
        machines = list(db["pl_machines"].find({}, {"code": 1, "name": 1}))
        machine_by_id = {str(m["_id"]): m for m in machines}
        def_by_id = {str(d["_id"]): d for d in defs}
        slot_by_assembly = {str(s["toolAssemblyId"]): s for s in slots if s.get("toolAssemblyId")}

        totals = {label: sum((d.get(k) or 0) for d in defs) for k, label in _TOOL_BUCKETS}
        totals["total_owned"] = sum(tool_total_owned(d) for d in defs)
        totals["stock_value"] = round(sum((d.get("unitCost") or 0) * tool_total_owned(d) for d in defs if d.get("unitCost") is not None), 2)
        summary = {"cutting_tool_types": len(defs), "assemblies": len(assemblies), "assemblies_on_machines": len(slot_by_assembly),
                   "low_stock_types": sum(1 for d in defs if tool_matches_status(d, "low_stock")), "quantities": totals}

        q = (search or "").strip().lower()

        def text_hit(*parts: Any) -> bool:
            return not q or any(q in str(p).lower() for p in parts if p)

        tools = [d for d in defs if tool_matches_status(d, status) and text_hit(d.get("name"), d.get("manufacturer"), d.get("manufacturerPartNo"), d.get("kind"), d.get("cribLocation"))]
        tools.sort(key=lambda d: str(d.get("name") or "").lower())
        tool_rows = [{
            "name": d.get("name"), "kind": d.get("kind"), "manufacturer": d.get("manufacturer"), "diameter_mm": d.get("diameterMm"),
            "available": d.get("qtyOnHand") or 0, "in_use": d.get("qtyInUse") or 0, "at_regrind": d.get("qtyAtRegrind") or 0,
            "at_repair": d.get("qtyAtRepair") or 0, "scrapped": d.get("qtyScrapped") or 0, "total_owned": tool_total_owned(d),
            "reorder_level": d.get("reorderLevel"), "low_stock": tool_matches_status(d, "low_stock"), "crib_location": d.get("cribLocation"),
            "unit_cost": d.get("unitCost"),
        } for d in tools[:cap]]

        asm_rows: List[Dict[str, Any]] = []
        if q or machine:
            for a in sorted(assemblies, key=lambda x: str(x.get("assemblyCode") or "")):
                td = def_by_id.get(str(a.get("toolDefinitionId"))) or {}
                if q and not text_hit(a.get("assemblyCode"), a.get("name"), td.get("name"), a.get("holderTaper"), a.get("holderName"), a.get("cribLocation")):
                    continue
                asm_rows.append({"assembly": a.get("assemblyCode"), "name": a.get("name"), "cutting_tool": td.get("name"), "holder": a.get("holderName") or a.get("holderType"),
                                 "holder_taper": a.get("holderTaper"), "location": tool_assembly_location(a, slot_by_assembly, machine_by_id),
                                 "nominal_gauge_length_mm": a.get("nominalGaugeLengthMm"),
                                 "cutting_tool_stock": {label: td.get(k) or 0 for k, label in _TOOL_BUCKETS} if td else None})
        note = None
        loaded: List[Dict[str, Any]] = []
        machine_ids: Optional[set] = None
        if machine and machine.strip():
            codes = set(resolve_machine_codes(db, machine))
            if not codes:
                note = f"No machine called '{machine}' was found in the machine list."
            machine_ids = {str(m["_id"]) for m in machines if m.get("code") in codes}
            asm_by_id = {str(a["_id"]): a for a in assemblies}
            for s in sorted((s for s in slots if str(s.get("machineId")) in machine_ids and s.get("toolAssemblyId")), key=lambda s: (s.get("toolNumber") or 0, s.get("slotNumber") or 0)):
                a = asm_by_id.get(str(s["toolAssemblyId"])) or {}
                loaded.append({"machine": (machine_by_id.get(str(s["machineId"])) or {}).get("code"), "slot": s.get("slotNumber"), "tool_number": s.get("toolNumber"),
                               "assembly": a.get("assemblyCode"), "name": a.get("name")})
            asm_rows = [r for r in asm_rows if r["location"].get("machine_code") in codes] if q else asm_rows[:0]

        mv_match: Dict[str, Any] = {}
        if q and tools:
            mv_match = {"toolDefinitionId": {"$in": [d["_id"] for d in tools[:200]]}}
        movements = []
        for m in db["pl_tool_movements"].find(mv_match).sort("createdAt", -1).limit(10):
            movements.append({"date": m.get("createdAt"), "tool": (def_by_id.get(str(m.get("toolDefinitionId"))) or {}).get("name"), "quantity": m.get("quantity"),
                              "from": m.get("fromStatus"), "to": m.get("toStatus"), "reason": m.get("reason"), "job": m.get("jobId"), "by": m.get("performedBy")})
        asm_code = {str(a["_id"]): a.get("assemblyCode") for a in assemblies}
        worn = [{"machine": (machine_by_id.get(str(s.get("machineId"))) or {}).get("code"), "slot": s.get("slotNumber"), "tool_number": s.get("toolNumber"),
                 "assembly": asm_code.get(str(s.get("toolAssemblyId"))), "edge_status": s["edgeStatus"]}
                for s in slots if s.get("edgeStatus") in ("WORN", "CHIPPED", "SPENT") and (machine_ids is None or str(s.get("machineId")) in machine_ids)]
        out = {
            "instance": "MES", "source_database": "MES", "database": db_name, "summary": summary,
            "matching_cutting_tools": len(tools), "cutting_tools": tool_rows, "assemblies": asm_rows[:cap], "loaded_on_machine": loaded,
            "latest_movements": movements, "worn_tools_on_machines": worn,
            "wear_note": "MES does not track tool life. Wear is recorded only as a machine slot's edge status (OK, worn, chipped or spent): "
                         f"{sum(1 for s in slots if s.get('edgeStatus'))} of {len(slots)} slots have one recorded. When worn_tools_on_machines is empty, "
                         "say no worn tools are recorded, not that none are worn, and give the tools at regrind, at repair and scrapped instead.",
            "definition": "Quantities are the Tool Library page's own: available, in use, at regrind, at repair, scrapped; total owned is their sum. "
                          "Low stock means available <= the reorder level (5 when none is set), so a tool with no stock counts. An assembly is On Machine only when a machine "
                          "slot holds it, otherwise In Spare at its crib location. Quantities belong to the cutting tool, not to each assembly.",
        }
        if note:
            out["machine_note"] = note
        return serialize_mongo(out)
    except Exception as e:  # noqa: BLE001
        return _mes_error_response("get_tooling_report", e, db_name)


_BULK_DISPATCH = re.compile(r"script", re.I)
_FIELD_CHANGE = re.compile(r"^(.+?): (.+?) → (.+?)(?: \(.*)?$", re.M)


def last_status_change(changelog: Optional[List[Dict[str, Any]]], to: str, field: str = "Status") -> Optional[Dict[str, Any]]:
    """The latest changelog entry that moved the job's `field` ("Status", or "External Stage" for an outsourced job) to `to`:
    when, who, from which value and the entry's note. MES writes one "Field: old → new" line per changed field."""
    for c in reversed(changelog or []):
        for m in _FIELD_CHANGE.finditer(c.get("note") or ""):
            if m.group(1) == field and m.group(3).strip() == to:
                return {"at": c.get("at"), "by": c.get("by"), "from_status": m.group(2).strip(), "note": c.get("note")}
    return None


def days_after_due(dispatched: Any, due: Any) -> Optional[int]:
    """Calendar days from the customer due date to the dispatch (above 0 = after it); None without both dates."""
    if not isinstance(dispatched, datetime) or not isinstance(due, datetime):
        return None
    return (dispatched.date() - due.date()).days


def get_dispatch_report(period: Optional[str] = None, project: Optional[str] = None, limit: int = 40) -> Dict[str, Any]:
    """
    Jobs dispatched in a period, by the date MES records as the job's dispatch (its completion date), with part, quantity,
    customer and any shipment details (invoice, carrier, tracking) from the dispatch schedule. Use for "what was
    dispatched yesterday", "dispatches this week", "how many jobs shipped last month", "when was 1031BA-1492 dispatched".
    Parts dispatched are not parts produced: for how many parts were made in a period use get_quality_period_report.

    Args:
        period: Plain words ('today', 'yesterday', 'this week', 'last month', 'november'). Empty = the last 7 days.
        project: Optional MES project id or MAKE order reference to look up one job's dispatch.
        limit: Maximum jobs to list (default 40, newest first).

    Returns:
        dispatched_count, quantity and the jobs; for one job that is not dispatched, its current status; for all time,
        how many dispatched jobs have no dispatch date.
    """
    db_name = None
    try:
        db = get_mes_db()
        db_name = db.name
        start, end, label = parse_period(period or "last 7 days")
        match: Dict[str, Any] = {"status": "Dispatched"}
        if project and project.strip():
            match["$or"] = project_query_clauses(project)
        else:
            match["completedAt"] = {"$gte": start, "$lt": end} if start else {"$type": "date"}
        jobs = list(db["pl_projects"].find(match, {"projectId": 1, "partName": 1, "partNumber": 1, "totalQty": 1, "fulfillment.dispatchedQty": 1, "dueDate": 1,
                                                   "completedAt": 1, "changelog": 1})
                    .sort("completedAt", -1))
        codes = {(j.get("projectId") or "").split("-")[0] for j in jobs}
        customers = customer_by_code(list(db["pl_project_codes"].find({"code": {"$in": list(codes)}}, {"code": 1, "customer": 1, "notes": 1})))
        shipments: Dict[str, Dict[str, Any]] = {}
        for fam in db["pl_project_family_dispatches"].find({"familyCode": {"$in": list(codes)}}, {"schedules": 1}):
            for sch in fam.get("schedules") or []:
                for it in sch.get("items") or []:
                    shipments[str(it.get("projectRef"))] = {"invoice": sch.get("invoiceNumber"), "carrier": sch.get("carrier"),
                                                            "tracking": (sch.get("trackingNumber") or "").strip() or None, "shipment_date": sch.get("dispatchDate")}
        rows = []
        for j in jobs:
            ev = last_status_change(j.get("changelog"), "Dispatched")
            bulk = bool(ev and _BULK_DISPATCH.search(str(ev.get("by") or "")))
            shipped = (j.get("fulfillment") or {}).get("dispatchedQty") or 0
            rows.append({"project": j.get("projectId"), "part": j.get("partName"), "part_number": j.get("partNumber"),
                         "quantity": shipped or j.get("totalQty") or 0, "ordered": j.get("totalQty") or 0,
                         "customer": customers.get((j.get("projectId") or "").split("-")[0]), "due": j.get("dueDate"), "dispatched_at": j.get("completedAt"),
                         "days_after_due": days_after_due(j.get("completedAt"), j.get("dueDate")),
                         "closed_by_bulk_script": bulk, **({"bulk_script_note": ev["note"]} if bulk else {}),
                         **({"shipment": shipments[str(j["_id"])]} if str(j["_id"]) in shipments else {})})
        cap = max(1, min(int(limit or 40), 100))
        out = {
            "instance": "MES", "source_database": "MES", "database": db_name,
            "period": None if project else label, "project_filter": project or None,
            "dispatched_count": len(rows), "quantity": sum(r["quantity"] for r in rows),
            "closed_by_bulk_script_count": sum(1 for r in rows if r["closed_by_bulk_script"]),
            "jobs": rows[:cap],
            "rule": "A job's dispatch date is the moment it moved to Dispatched (completedAt, the date MES shows as Dispatched on the job). "
                    "quantity is the dispatched quantity MES recorded from the dispatch schedule, or the ordered quantity when none was recorded. "
                    "Jobs dispatched before MES recorded that date have none and cannot be placed in a period. "
                    "closed_by_bulk_script marks jobs a clean-up script moved to Dispatched with an estimated date (its note says how it was dated): "
                    "say these were closed in bulk, not shipped that day. Shipment details exist only where a dispatch schedule was entered. "
                    "days_after_due is the dispatch day minus the customer due day: above 0 means dispatched that many days after the due date, 0 or below by the due date, "
                    "blank when a date is missing. Use it, never work it out yourself, and do not call it the MES on time delivery figure: "
                    "the Reports page judges on time by when production finished against the production due date, not by dispatch. "
                    "Periods are whole days in UTC.",
        }
        if project and not rows:
            out["not_dispatched"] = [{"project": j.get("projectId"), "part": j.get("partName"), "status": j.get("status")}
                                     for j in db["pl_projects"].find({"$or": project_query_clauses(project)}, {"projectId": 1, "partName": 1, "status": 1}).limit(10)]
        elif start is None and not project:
            out["dispatched_jobs_without_a_dispatch_date"] = db["pl_projects"].count_documents({"status": "Dispatched", "completedAt": {"$not": {"$type": "date"}}})
        return serialize_mongo(out)
    except Exception as e:  # noqa: BLE001
        return _mes_error_response("get_dispatch_report", e, db_name)


def get_on_hold_jobs(limit: int = 30) -> Dict[str, Any]:
    """
    Jobs on hold now and why: jobs On Hold, counted as the MES dashboard counts them (when, by whom and from which status
    they were put on hold, their notes and open NCRs) and QC holds on the QC board with the reason QC entered. Use for
    "which projects are on hold and why", "why is 1031BA-1498 on hold", "what is held in QC".

    Args:
        limit: Maximum jobs to list in each group (default 30).

    Returns:
        on_hold_jobs and qc_holds with what MES records about each.
    """
    db_name = None
    try:
        db = get_mes_db()
        db_name = db.name
        cap = max(1, min(int(limit or 30), 100))
        jobs = list(db["pl_projects"].aggregate([
            {"$addFields": {"_effective": _EFFECTIVE_STATUS}}, {"$match": {"_effective": "On Hold"}}, {"$sort": {"statusChangedAt": -1}},
            {"$project": {"projectId": 1, "partName": 1, "totalQty": 1, "dueDate": 1, "statusChangedAt": 1, "notes": 1, "changelog": 1, "manufacturingMode": 1, "supplierName": 1}},
        ]))
        ids = [j["projectId"] for j in jobs if j.get("projectId")]
        ncrs: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
        for n in db["pl_ncrs"].find({"jobKey": {"$in": ids}, "status": {"$in": ["open", "investigating", "action_pending"]}}, {"_id": 0, "ncrNumber": 1, "jobKey": 1, "status": 1, "defect": 1}):
            ncrs[n["jobKey"]].append({k: n.get(k) for k in ("ncrNumber", "status", "defect")})
        rows = []
        for j in jobs[:cap]:
            outsourced = j.get("manufacturingMode") == "Outsourced"
            ev = last_status_change(j.get("changelog"), "On Hold", "External Stage" if outsourced else "Status")
            rows.append({"project": j.get("projectId"), "part": j.get("partName"), "quantity": j.get("totalQty"), "due": j.get("dueDate"),
                         "on_hold_since": (ev or {}).get("at") or j.get("statusChangedAt"), "put_on_hold_by": (ev or {}).get("by"),
                         "previous_status": (ev or {}).get("from_status"), "notes": (j.get("notes") or "").strip() or None,
                         **({"outsourced_to": j.get("supplierName")} if outsourced else {}),
                         "open_ncrs": ncrs.get(j.get("projectId"), [])})
        held = list(db["qualityinspections"].find({"qcBoardStage": "on_hold", "deletedAt": None}, {"_id": 0, "inspectionNumber": 1, "jobKey": 1, "inspectionType": 1, "qcHold": 1})
                    .sort("qcHold.at", -1).limit(cap))
        qc = [{"project": i.get("jobKey"), "inspection": i.get("inspectionNumber"), "type": i.get("inspectionType"),
               "reason": ((i.get("qcHold") or {}).get("reason") or "").strip() or None, "held_at": (i.get("qcHold") or {}).get("at"),
               "held_by": (i.get("qcHold") or {}).get("byLabel")} for i in held]
        return serialize_mongo({
            "instance": "MES", "source_database": "MES", "database": db_name,
            "on_hold_jobs_count": len(jobs), "on_hold_jobs": rows, "qc_holds_count": len(qc), "qc_holds": qc,
            "rule": "MES has no hold-reason field for a job put On Hold, so never invent a reason: give when, by whom and from which status "
                    "it was put on hold, its notes and any open NCRs, and say no reason was recorded. QC holds carry the reason QC entered: quote it.",
        })
    except Exception as e:  # noqa: BLE001
        return _mes_error_response("get_on_hold_jobs", e, db_name)


_DISPOSITIONS = {"UseAsIs": "Use as-is", "ReturnToSupplier": "Return to supplier"}  # the others read as they are stored


def disposition_label(code: Optional[str]) -> str:
    return _DISPOSITIONS.get(code or "", code or "Not decided")


def get_material_disposition_report(search: Optional[str] = None, status: Optional[str] = None, disposition: Optional[str] = None,
                                    limit: int = 15) -> Dict[str, Any]:
    """
    The MES Scrap / disposition register: material or parts set aside to scrap, rework, repair, use as-is or return to the
    supplier, with quantity, reason, NCR, status and who raised and reviewed it. Use for "which dispositions are waiting for
    QC review", "why was 957BA-1273 scrapped", "what was returned to the supplier". For the scrap or reject rate of a period
    use get_quality_period_report.

    Args:
        search: Words from the job, part, material, reason or record number.
        status: 'Draft', 'QC Review' or 'Closed'.
        disposition: 'Scrap', 'Rework', 'Repair', 'Use as-is' or 'Return to supplier'.
        limit: Maximum records to list, newest first (default 15, at most 50).

    Returns:
        Counts by status and by disposition, and the matching records.
    """
    db_name = None
    try:
        db = get_mes_db()
        db_name = db.name
        match: Dict[str, Any] = {}
        if status and status.strip():
            match["status"] = {"$regex": "^" + re.escape(status.strip()) + "$", "$options": "i"}
        if disposition and disposition.strip():
            match["disposition"] = {"$regex": "^" + re.sub(r"[^a-z]", "", disposition.lower()) + "$", "$options": "i"}
        if search and search.strip():
            rx = {"$regex": re.escape(search.strip()), "$options": "i"}
            match["$or"] = [{f: rx} for f in ("recordNumber", "reason", "snapshot.jobId", "snapshot.projectCode", "snapshot.partName", "snapshot.partNumber",
                                              "snapshot.material", "snapshot.grade")]
        rows = list(db["pl_material_dispositions"].find(match, {"history": 0}).sort("_id", -1))
        listed = rows[:max(1, min(int(limit or 15), 50))]
        ncrs = {n["_id"]: n.get("ncrNumber") for n in db["pl_ncrs"].find({"_id": {"$in": [r["ncrRef"] for r in listed if r.get("ncrRef")]}}, {"ncrNumber": 1})}
        by_status: Dict[str, int] = defaultdict(int)
        by_disposition: Dict[str, int] = defaultdict(int)
        for r in rows:
            by_status[r.get("status") or "Draft"] += 1
            by_disposition[disposition_label(r.get("disposition"))] += 1
        return serialize_mongo({
            "instance": "MES", "source_database": "MES", "database": db_name, "total": len(rows), "by_status": dict(by_status),
            "by_disposition": dict(by_disposition),
            "records": [{
                "job": (r.get("snapshot") or {}).get("jobId") or (r.get("snapshot") or {}).get("projectCode"), "part": (r.get("snapshot") or {}).get("partName"),
                "material": (r.get("snapshot") or {}).get("material"), "disposition": disposition_label(r.get("disposition")), "quantity": r.get("quantity"),
                "unit": r.get("unit"), "status": r.get("status"), "reason": (r.get("reason") or "")[:400] or None, "ncr": ncrs.get(r.get("ncrRef")),
                "raised_by": r.get("createdBy"), "raised": r.get("createdAt"), "submitted_by": r.get("submittedBy"), "reviewed_by": r.get("reviewedBy"),
                "qc_remarks": r.get("qcRemarks") or None,
            } for r in listed],
            "note": "A Draft is not submitted yet, QC Review waits for QC, Closed is done. A null ncr means no NCR is linked. The register is a "
                    "record only: it does not change the stock.",
        })
    except Exception as e:  # noqa: BLE001
        return _mes_error_response("get_material_disposition_report", e, db_name)


SHOPFLOOR_TOOLS = [get_material_disposition_report, get_mes_users_summary, get_downtime_report, get_machine_utilisation_report, get_tooling_report, get_inspection_report, get_raw_material_report, get_maintenance_report, get_quality_period_report, get_shift_roster, get_operator_hours, get_clocked_in_now, get_my_work, get_mes_dashboard_summary, get_dispatch_report, get_on_hold_jobs]
