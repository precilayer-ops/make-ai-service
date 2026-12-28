"""What is holding a job or an order up, in one answer: material, approvals, holds, NCRs, QC, dispatch paperwork, late
suppliers and the due date.

The rules are the ones MES itself enforces when a job is moved (server/modules/preci/routes/projects.ts, feasibilityLock.ts,
qcReviewDispatchGuard.ts, pdiDispatchGuard.ts, postReworkVerification.ts, shared/jobRmAvailability.ts), so the answer names
what MES would refuse on. get_job_blockers reads MES only; get_order_blockers adds the order and its supplier POs (MAKE chat).
"""

import re
from collections import Counter, defaultdict
from datetime import datetime
from typing import Any, Dict, List, Optional

from core.db import serialize_mongo
from services.analytics_tools import _reference_base, trace_reference
from services.mes_tools import _mes_error_response, get_mes_db, project_query_clauses
from services.shopfloor_reports import _EFFECTIVE_STATUS, days_after_due, last_status_change, rm_held_ids

_JOB_NUMBER = re.compile(r"^\d+[A-Z]{2,3}-\d+$", re.I)
_PROJECT_REF = re.compile(r"^S?\d+[A-Z]{2,3}(?:[ -]+V-?\d+)?$", re.I)
_FINISHED = ("Dispatched", "Cancelled")
_BEFORE_PRODUCTION = ("Unplanned", "Planned", "In Programming", "Ready for Production")
_AFTER_PRODUCTION = ("QC", "In QC", "Incoming QC", "Ready to Dispatch")
_QC_STAGES = {"waiting": "waiting for inspection", "in_inspection": "in inspection", "pdi_filing": "waiting for the PDI", "in_review": "in review",
              "on_hold": "on hold in QC", "qc_rejected": "rejected by QC"}
_WAITING_PO = ("Draft", "Awaiting PO acceptance", "Order processing", "Issues")
_OPEN_NCR = ["open", "investigating", "action_pending"]


def _material(job: Dict[str, Any], lots: List[Dict[str, Any]], held: set) -> Optional[str]:
    """Why MES shows the job's material as missing, or None when it shows it as available (jobRmAvailability)."""
    number = job.get("projectId")

    def issued(lot: Dict[str, Any]) -> bool:
        return any(w.get("jobId") == number or number in (w.get("jobIds") or []) for w in lot.get("withdrawals") or [])

    linked = [lot for lot in lots if issued(lot) or number in (lot.get("linkedJobIds") or [])]
    if not linked:
        status = job.get("rmStatus")
        if status in ("Available", "In Stock", "Partially Used", "Fully Used", "Not Required"):
            return None
        return f"the job's material status is '{status}' and no stock is linked to it" if status else "no stock is linked to the job and no material status is set"

    def stopped(lot: Dict[str, Any]) -> bool:
        return str(lot["_id"]) in held or bool(lot.get("stockHold"))

    if any(not stopped(lot) and (lot.get("status") in ("In Stock", "Available", "Partially Used") or (issued(lot) and lot.get("status") == "Fully Used"))
           for lot in linked):
        return None
    return "; ".join(f"{lot.get('stockId')} is {'on hold' if stopped(lot) else lot.get('status')}"
                     + (f" (from {lot['supplier']})" if lot.get("supplier") else "") for lot in linked[:5])


def _pdi(job: Dict[str, Any]) -> Optional[str]:
    """Why MES would refuse to dispatch on the Pre-Delivery Inspection, or None (pdiDispatchError)."""
    records = sorted(job.get("pdiRecords") or [], key=lambda r: r.get("createdAt") or datetime.min)
    if not records:
        return "no Pre-Delivery Inspection (PDI) is filed" + (" (it was deferred)" if job.get("pdiDeferred") else "")
    latest = records[-1]
    if latest.get("result") not in ("Pass", "Conditional"):
        return f"the latest PDI (#{latest.get('pdiNumber')}) failed"
    if latest["result"] == "Conditional" and not (latest.get("concessionNote") or "").strip():
        return f"the latest PDI (#{latest.get('pdiNumber')}) is conditional with no concession note"
    return None


def _rework_check(job: Dict[str, Any], inspections: List[Dict[str, Any]]) -> Optional[str]:
    """The passing re-inspection MES wants before a rework, repair or remake job leaves (getPostReworkVerificationStatus)."""
    item = next((i for i in job.get("qcpItems") or [] if i.get("isPostReworkVerification")), None)
    if job.get("repeatType") not in ("Rework", "Repair", "Remake") or not item:
        return None
    passing = [i for i in inspections if str(i.get("qcpItemRef")) == str(item.get("_id")) and not i.get("qcSupersededBy")
               and (i.get("status") == "passed" or i.get("overallResult") == "pass")]
    verified, total = sum(i.get("quantityPassed") or 0 for i in passing), job.get("totalQty") or 0
    if job["repeatType"] == "Remake" and total:
        return None if verified >= total else f"post-rework verification has passed {verified:g} of {total:g} pieces"
    return None if passing else "no passing post-rework verification inspection"


def job_blockers(job: Dict[str, Any], *, now: datetime, lots: List[Dict[str, Any]], held: set, ncrs: List[Dict[str, Any]],
                 inspections: List[Dict[str, Any]], approval: Optional[str], setup_sheet_released: bool) -> Dict[str, Any]:
    """One job's stage and dates, what stops it now and what must still be cleared before dispatch. job["stage"] is the stage
    MES shows; approval is where the project's feasibility approval stands when it is not finished."""
    stage, outsourced = job["stage"], job.get("manufacturingMode") == "Outsourced"
    stops: List[Dict[str, Any]] = []
    later: List[Dict[str, Any]] = []

    def add(to: List[Dict[str, Any]], what: str, detail: str) -> None:
        to.append({"what": what, "detail": detail})

    if stage == "On Hold":
        ev = last_status_change(job.get("changelog"), "On Hold", "External Stage" if outsourced else "Status") or {}
        since = ev.get("at") or job.get("statusChangedAt")
        add(stops, "on hold", "put on hold" + (f" on {since.date()}" if isinstance(since, datetime) else "") + (f" by {ev['by']}" if ev.get("by") else "")
            + (f" while {ev['from_status']}" if ev.get("from_status") else "") + "; MES records no reason"
            + (f"; job notes: {job['notes'].strip()[:300]}" if (job.get("notes") or "").strip() else ""))
    if approval:
        add(stops, "feasibility approval", f"the project is locked until its PO Review & Feasibility Check is approved ({approval})")
    if not job.get("manufacturingMode"):
        add(stops, "not classified", "the job is not marked In-house or Outsourced, so it is on neither production board")
    if stage == "Unplanned" and not job.get("operations") and not setup_sheet_released:
        add(stops, "not planned", "it has no operations and no released setup sheet (MCS)")
    if not outsourced and stage in _BEFORE_PRODUCTION:
        material = _material(job, lots, held)
        if material:
            add(stops, "material", material)
    if outsourced and stage not in ("Incoming QC", "Ready to Dispatch"):
        supplier, late = job.get("supplierName"), days_after_due(now, job.get("supplierEtd"))
        if not supplier:
            add(stops, "supplier", "no supplier is assigned")
        elif late and late > 0:
            add(stops, "supplier", f"{supplier} promised it for {job['supplierEtd'].date()}, {late} days ago")

    at_the_end = stage in _AFTER_PRODUCTION
    for i in inspections:
        lane = i.get("qcBoardStage")
        active = i.get("qcReviewWorkStatus") == "active"
        if i.get("isExternal") or i.get("qcSupersededBy") or not (lane in _QC_STAGES or active) or (
                i.get("qcPurpose") == "intermediate" and i.get("qcRequestState") != "active"):
            continue
        reason = ((i.get("qcHold") or {}).get("reason") or "").strip() if lane == "on_hold" else ""
        add(stops if at_the_end or lane in ("on_hold", "qc_rejected") else later, "QC",
            f"an inspection is {_QC_STAGES.get(lane, 'open for repair or rework')}" + (f": {reason}" if reason else ""))
    for n in ncrs:
        add(stops if at_the_end else later, "open NCR", f"{n.get('ncrNumber')} ({n.get('status')}): {(n.get('defect') or '').strip()[:200]}")
    if at_the_end:
        for what, detail in (("PDI", _pdi(job)), ("rework check", _rework_check(job, inspections))):
            if detail:
                add(stops if stage == "Ready to Dispatch" else later, what, detail)

    late = days_after_due(now, job.get("dueDate"))
    since = job.get("statusChangedAt")
    ends = [o["plannedEndDate"] for o in job.get("operations") or [] if isinstance(o.get("plannedEndDate"), datetime)]
    return {"job": job.get("projectId"), "part": job.get("partName"), "quantity": job.get("totalQty"), "stage": stage,
            **({"sales_order": job["erpSalesOrderId"]} if job.get("erpSalesOrderId") else {}),
            "in_stage_since": since.date().isoformat() if isinstance(since, datetime) else None,
            **({"supplier": job.get("supplierName")} if outsourced else {}),
            "due": job["dueDate"].date().isoformat() if isinstance(job.get("dueDate"), datetime) else None,
            **({"days_past_due": late} if late and late > 0 else {}),
            **({"machining_planned_until": max(ends).date().isoformat()} if ends and not at_the_end else {}),
            "blocking_now": stops, "to_clear_before_dispatch": later}


def _find_jobs(db: Any, reference: str, base: Optional[str]) -> List[Dict[str, Any]]:
    """The job with this number, else the jobs of this project or order, else the jobs whose part matches."""
    exact = {"projectId": {"$regex": f"^{re.escape(reference)}$", "$options": "i"}}
    searches = [exact]
    if not _JOB_NUMBER.match(reference):
        if base:
            searches.append({"$or": [{"baseProjectId": {"$regex": f"^{base}$", "$options": "i"}},
                                     {"erpSalesOrderId": {"$regex": f"^S?{base}( |$)", "$options": "i"}}]})
        if not _PROJECT_REF.match(reference):  # a project with no jobs has none: a text search would find 9GN inside 19GN
            searches.append({"$or": project_query_clauses(reference)})
    for match in searches:
        jobs = list(db["pl_projects"].aggregate([
            {"$match": match}, {"$addFields": {"stage": _EFFECTIVE_STATUS}}, {"$sort": {"projectId": 1}}, {"$limit": 300},
            {"$project": {k: 1 for k in (
                "projectId", "baseProjectId", "erpSalesOrderId", "partName", "totalQty", "stage", "statusChangedAt", "changelog", "notes", "manufacturingMode", "operations.plannedEndDate",
                "rmStatus", "supplierName", "supplierEtd", "dueDate", "pdiRecords", "pdiDeferred", "repeatType", "qcpItems._id",
                "qcpItems.isPostReworkVerification", "intakeApproval.feasibilityStatus")}}]))
        if jobs:
            return jobs
    return []


def _check_jobs(db: Any, jobs: List[Dict[str, Any]], now: datetime) -> List[Dict[str, Any]]:
    numbers, ids = [j["projectId"] for j in jobs], [j["_id"] for j in jobs]
    orders = {o["_id"]: o for o in db["pl_job_orders"].find({"$or": [{"projectRef": {"$in": ids}}, {"projectId": {"$in": numbers}}]},
                                                            {"projectRef": 1, "projectId": 1, "jobKey": 1})}
    keys = {o.get("jobKey"): o for o in orders.values() if o.get("jobKey")}

    def of(record: Dict[str, Any]) -> List[Dict[str, Any]]:
        """The jobs a quality record belongs to: by job, by job order or by job key."""
        order = orders.get(record.get("jobOrderId")) or keys.get(record.get("jobKey")) or {}
        return [j for j in jobs if record.get("projectRef") == j["_id"] or record.get("jobKey") == j["projectId"]
                or order.get("projectRef") == j["_id"] or order.get("projectId") == j["projectId"]]

    linked = {"$or": [{"projectRef": {"$in": ids}}, {"jobOrderId": {"$in": list(orders)}}, {"jobKey": {"$in": numbers + list(keys)}}]}
    ncrs, inspections = defaultdict(list), defaultdict(list)
    for n in db["pl_ncrs"].find({**linked, "status": {"$in": _OPEN_NCR}}, {"ncrNumber": 1, "status": 1, "defect": 1, "projectRef": 1, "jobOrderId": 1, "jobKey": 1}):
        for j in of(n):
            ncrs[j["_id"]].append(n)
    for i in db["qualityinspections"].find({**linked, "deletedAt": None}, {k: 1 for k in (
            "projectRef", "jobOrderId", "jobKey", "qcBoardStage", "qcReviewWorkStatus", "qcPurpose", "qcRequestState", "qcSupersededBy", "isExternal",
            "qcHold.reason", "qcpItemRef", "status", "overallResult", "quantityPassed")}):
        for j in of(i):
            inspections[j["_id"]].append(i)
    lots = list(db["pl_raw_materials"].find({"$or": [{"linkedJobIds": {"$in": numbers}}, {"withdrawals.jobId": {"$in": numbers}}, {"withdrawals.jobIds": {"$in": numbers}}]},
                                            {"stockId": 1, "status": 1, "supplier": 1, "stockHold": 1, "linkedJobIds": 1, "withdrawals.jobId": 1, "withdrawals.jobIds": 1}))
    held = rm_held_ids(list(db["pl_raw_materials"].find({}, {
        "stockId": 1, "parentStockId": 1, "splitFromId": 1, "status": 1, "inspection.decision": 1, "quarantineHold": 1, "inheritedStockHold": 1}))) if lots else set()
    codes = {c["code"]: c for c in db["pl_project_codes"].find({"code": {"$in": [j.get("baseProjectId") for j in jobs]}, "feasibilityStatus": {"$in": ["pending", "submitted"]}},
                                                               {"code": 1, "feasibilityStatus": 1, "feasibilityStage": 1})}
    released = {m["projectId"] for m in db["pl_mcs"].find({"projectId": {"$in": ids}, "status": "RELEASED"}, {"projectId": 1})}

    downtime = defaultdict(list)
    for d in db["downtimelogs"].aggregate([{"$match": {"projectId": {"$in": numbers}}},
                                           {"$group": {"_id": {"job": "$projectId", "reason": "$reason"}, "minutes": {"$sum": {"$ifNull": ["$durationMinutes", 0]}}}},
                                           {"$match": {"minutes": {"$gt": 0}}}, {"$sort": {"minutes": -1}}]):
        downtime[d["_id"]["job"]].append({"reason": d["_id"].get("reason") or "not given", "hours": round(d["minutes"] / 60, 1)})

    def approval(j: Dict[str, Any]) -> Optional[str]:
        code = codes.get(j.get("baseProjectId"))
        status = (code or {}).get("feasibilityStatus") or (j.get("intakeApproval") or {}).get("feasibilityStatus")
        if status == "submitted":
            stage = (code or {}).get("feasibilityStage")
            return "submitted, waiting for approval" + (f" by the {stage.replace('_', ' ')}" if stage else "")
        return "not submitted yet" if status == "pending" else None

    return [{**job_blockers(j, now=now, lots=lots, held=held, ncrs=ncrs[j["_id"]], inspections=inspections[j["_id"]], approval=approval(j),
                         setup_sheet_released=j["_id"] in released),
             **({"downtime_logged_on_this_job": downtime[j["projectId"]][:4]} if downtime[j["projectId"]] else {})} for j in jobs]


def _order_side(traced: Dict[str, Any], today: str) -> Dict[str, Any]:
    """What the order itself and its supplier POs are waiting for, from the MAKE and Supply Chain records. A PO raised from the
    order's quotation counts for the order only when the ERP links it to that order."""
    def days_late(due: Optional[str]) -> int:
        return (datetime.fromisoformat(today) - datetime.fromisoformat(due)).days if due else 0

    orders = []
    for o in traced.get("orders") or []:
        late = days_late(o.get("customer_expected_delivery")) if {"In Progress", "Hold"} & set(o.get("on_page_cards") or []) else 0
        orders.append({**{k: o.get(k) for k in ("order", "status_on_page", "customer_expected_delivery")}, **({"days_past_due": late} if late > 0 else {})})
    waiting: List[Dict[str, Any]] = []
    not_linked: List[Dict[str, Any]] = []
    for p in traced.get("supplier_pos") or []:
        if p.get("delivery_date") or not set(p["on_page_cards"]) & set(_WAITING_PO):
            continue
        linked = p.get("sales_order")
        if linked and linked not in [o["order"] for o in orders]:
            continue
        due = p.get("due_to_ship")
        late = days_late(due)
        (waiting if linked else not_linked).append({
            "purchase_order": p["purchase_order"], "supplier": p["supplier"], "waiting_at": p["status"], "due_to_ship": due,
            **({"part_shipped": p["part_shipped"]} if p.get("part_shipped") else {}),
            **({"days_late": late} if late > 0 else {})})
    return {"orders": orders, "supplier_pos_waiting": waiting, "supplier_pos_not_linked_to_the_order": not_linked}


def _answer(reference: str, limit: int) -> Dict[str, Any]:
    """The unfinished jobs of this reference with what blocks each, blocked and latest first."""
    db = get_mes_db()
    now = datetime.utcnow()
    jobs = _find_jobs(db, reference, _reference_base(reference))
    unfinished = [j for j in jobs if j["stage"] not in _FINISHED]
    rows = sorted(_check_jobs(db, unfinished, now), key=lambda r: (not r["blocking_now"], -r.get("days_past_due", 0))) if unfinished else []
    return {
        "reference": reference, "today": now.date().isoformat(), "jobs_found": len(jobs), "jobs_dispatched_or_cancelled": len(jobs) - len(unfinished),
        "jobs_blocked_now": sum(bool(r["blocking_now"]) for r in rows),
        "jobs_blocked_by": dict(Counter(what for r in rows for what in {b["what"] for b in r["blocking_now"]}).most_common()),
        "jobs": rows[:max(1, min(int(limit or 15), 40))],
        "rules": "blocking_now is what MES or the supplier stops the job on today; to_clear_before_dispatch does not stop the work, only the "
                 "dispatch. Give the blockers with their details, then the due date and how late it is. A job with an empty blocking_now has nothing "
                 "recorded against it: say which stage it is at, since when, and that MES records no blocker, and never guess a cause such as machine "
                 "load or manpower. downtime_logged_on_this_job is time already lost on it, a recorded cause of delay, not a stop now. For several "
                 "jobs summarise with jobs_blocked_by (jobs per kind of blocker) first.",
    }


def get_job_blockers(reference: str, limit: int = 15) -> Dict[str, Any]:
    """
    What is holding up ONE shop-floor job or project: what stops it now (on hold, feasibility approval, material, not planned,
    QC, open NCRs, a late or missing supplier), what must still be cleared before dispatch, and how late it is. Use for "what is
    blocking 1051BA-1691", "why is this job delayed", "what is job 1003BA-1362 waiting for", "can this job be dispatched". Not
    for lists of all late or held jobs (get_mes_production_and_wip_summary, get_on_hold_jobs).

    Args:
        reference: A job number (1051BA-1691), a project (1051BA) or a part name.
        limit: Maximum jobs to list, blocked ones first (default 15).

    Returns:
        Each unfinished job's stage, due date, blocking_now and to_clear_before_dispatch.
    """
    try:
        ref = (reference or "").strip()
        if not ref:
            return {"found": False, "error": "Give a job number or a project reference."}
        got = _answer(ref, limit)
        return serialize_mongo({"found": True, **got}) if got["jobs_found"] else {"found": False, "reference": ref, "note": "No MES job or project matches this reference."}
    except Exception as e:  # noqa: BLE001
        return _mes_error_response("get_job_blockers", e)


def get_order_blockers(reference: str, limit: int = 15) -> Dict[str, Any]:
    """
    What is holding up ONE sales order: every unfinished shop-floor job of the order with what blocks it (as get_job_blockers
    gives it), and the order's supplier purchase orders still to be shipped in full, with the late ones marked. Use for "why is
    order S9GN late", "what is blocking 1003BA", "what is this order waiting for". For one job number use get_job_blockers.

    Args:
        reference: The order (S9GN V-0), quotation (9GN), invoice or customer PO number.
        limit: Maximum jobs to list, blocked ones first (default 15).

    Returns:
        The order's status and days_past_due, its jobs with their blockers, supplier_pos_waiting and supplier_pos_not_linked_to_the_order.
    """
    try:
        ref = (reference or "").strip()
        traced = trace_reference(ref, limit=25)
        if not traced.get("found"):
            return traced
        got = _answer(traced["base_reference"], limit)
        got["rules"] += (" Start with the order's expected delivery and, when days_past_due is there, how many days late the order is."
                         " supplier_pos_waiting are the order's own purchase orders. supplier_pos_not_linked_to_the_order were raised from the same "
                         "quotation, but the ERP links them to no sales order: list them apart and say they are not linked, so they may not be for this order."
                         " The supplier purchase orders are for the whole order, not one job; one with part_shipped sent a shipment that day and "
                         "still owes the rest: never say it has not shipped. When jobs_found is 0, the order has no MES job yet.")
        return serialize_mongo({"found": True, **_order_side(traced, got["today"]), **got, "reference": ref})
    except Exception as e:  # noqa: BLE001
        return _mes_error_response("get_order_blockers", e)
