import logging
import re
from datetime import datetime
from typing import Any, Dict, List, Optional
from config import settings
from core.db import db_manager, serialize_mongo

logger = logging.getLogger("make_ai_service.mes")


def get_mes_db():
    """Return read-only MES database proxy via centralized DatabaseManager."""
    return db_manager.get_sync_mes_db()


def _mes_error_response(tool_name: str, exc: Exception, db_name: Optional[str] = None) -> Dict[str, Any]:
    """Return a clean diagnostic error dict when MES queries fail (e.g., Atlas ACL restrictions)."""
    logger.warning(f"MES tool '{tool_name}' error on '{db_name or 'mes'}': {exc}")
    err = {
        "error": str(exc),
        "instance": settings.INSTANCE_NAME,
        "source_database": "MES",
    }
    if db_name:
        err["database"] = db_name
    if "not allowed" in str(exc).lower() or "unauthorized" in str(exc).lower():
        err["hint"] = "Verify read / listCollections Atlas permissions on this instance's MES database."
    return err


# Real MES project statuses (pl_projects.status). Models and people use looser words; map them before filtering.
MES_STATUSES = [
    "Unplanned", "Planned", "In Programming", "Ready for Production", "In Production", "In External Processing",
    "In QC", "QC", "Ready to Dispatch", "Dispatched", "On Hold", "Cancelled",
]
# Same set the MES project tracker counts as active (project-tracker-page.tsx)
ACTIVE_STATUSES = [x for x in MES_STATUSES if x not in ("Dispatched", "Cancelled", "QC")]
_STATUS_WORDS = [  # (pattern on the lowercased request, statuses)
    (r"^(open|active|wip|running|in progress|current|live)$", ACTIVE_STATUSES),
    (r"program", ["In Programming"]),
    (r"ready.*(production|prod)", ["Ready for Production"]),
    (r"external|outside|outsourc", ["In External Processing"]),
    (r"ready.*(dispatch|ship)", ["Ready to Dispatch"]),
    (r"dispatch|shipped|delivered|complete|done|finished", ["Dispatched"]),
    (r"(^|[^a-z])(in ?)?qc|quality|inspect", ["In QC", "QC"]),
    (r"production|machining|manufactur", ["In Production"]),
    (r"hold|paused", ["On Hold"]),
    (r"cancel", ["Cancelled"]),
    (r"unplanned|new|not started|waiting", ["Unplanned"]),
    (r"plan", ["Planned"]),
]


def normalize_status(text: Optional[str]) -> List[str]:
    """Real MES status values for a loose request ("Open", "Production", "InQC", "programming"). Empty = no filter."""
    t = (text or "").strip().lower()
    if not t:
        return []
    exact = [x for x in MES_STATUSES if x.lower() == t]
    if exact:
        return exact
    for pattern, statuses in _STATUS_WORDS:
        if re.search(pattern, t):
            return list(statuses)
    return []


def resolve_machine_codes(db, text: str) -> List[str]:
    """Machine codes for a code ("VMC-1") or a name ("HAAS UMC500", "umc500", "VF2-SS"); spaces and dashes are interchangeable,
    and so is no separator at all: "vmc1" finds VMC-1 and "vf2ss" finds VF2-SS (letters and digits are matched as separate runs)."""
    tokens = re.findall(r"[A-Za-z]+|[0-9]+", text or "")
    if not tokens:
        return []
    rx = {"$regex": r"[\s-]*".join(re.escape(t) for t in tokens), "$options": "i"}
    return [m["code"] for m in db["pl_machines"].find({"$or": [{"code": rx}, {"name": rx}]}, {"code": 1}) if m.get("code")]


_ORDER_REF = re.compile(r"^S?(\d+[A-Za-z]+)(?:[\s_]*V-?\d+)?$", re.I)


def project_query_clauses(query: str) -> List[Dict[str, Any]]:
    """Match clauses for an MES project id, part, or a MAKE order/project reference ("S1003BA V-0", "1003BA")."""
    q_esc = re.escape(query.strip())
    clauses: List[Dict[str, Any]] = [
        {"projectId": {"$regex": q_esc, "$options": "i"}},
        {"baseProjectId": {"$regex": q_esc, "$options": "i"}},
        {"partNumber": {"$regex": q_esc, "$options": "i"}},
        {"partName": {"$regex": q_esc, "$options": "i"}},
        {"drawingNumber": {"$regex": q_esc, "$options": "i"}},
        {"erpSalesOrderId": {"$regex": q_esc, "$options": "i"}},
        {"erpProjectId": {"$regex": q_esc, "$options": "i"}},
    ]
    m = _ORDER_REF.match(query.strip())
    if m:
        code = re.escape(m.group(1))
        clauses.append({"projectId": {"$regex": "^" + code + "-", "$options": "i"}})
        clauses.append({"erpSalesOrderId": {"$regex": "^S?" + code + "( |$)", "$options": "i"}})
    return clauses



def get_mes_production_and_wip_summary(
    status: Optional[str] = None,
    machine_code: Optional[str] = None,
    project_query: Optional[str] = None,
    limit: int = 15,
    count_by_account: bool = False,
) -> Dict[str, Any]:
    """
    Retrieve shop-floor production, active WIP jobs/projects, operator timelogs,
    and machine downtime logs from the read-only MES database.
    Use this tool whenever the user asks about shop-floor jobs, WIP status,
    production delays, which jobs are overdue or ready to ship (status 'Ready to Dispatch'), or operator logged hours. For downtime by period, machine or reason use get_downtime_report.

    Args:
        status: Optional status filter. Real statuses: Unplanned, Planned, In Programming, Ready for Production,
            In Production, In External Processing, In QC, QC, Ready to Dispatch, Dispatched, On Hold, Cancelled.
            Loose words work too: 'open'/'active' (everything not dispatched or cancelled), 'programming', 'production', 'QC'.
        machine_code: Optional machine code or name (e.g. 'VMC-1', 'HAAS UMC500', 'UMC500').
        project_query: Optional MES project id, part number or part name, or a MAKE order/project reference
            (e.g. 'S1003BA V-0' or '1003BA'): MES projects carry the MAKE order reference.
        limit: Max matching projects to return (default 15, max 40).
        count_by_account: True to count the matching jobs per customer account (the letters of the project code, as GP
            Analysis by Account groups jobs), most first: for which customer has the most jobs on hold, in QC or open.

    Returns:
        Structured WIP status counts, matching MES projects/jobs, timelog summary, and top downtime reasons.
    """
    db_name: Optional[str] = None
    try:
        db = get_mes_db()
        db_name = db.name

        proj_coll = "pl_projects"
        match_stage: Dict[str, Any] = {}
        if status and status.strip() and status.strip().lower() not in ("all", "any", "every", "everything"):
            wanted = normalize_status(status)
            match_stage["status"] = {"$in": wanted} if wanted else {"$regex": re.escape(status.strip()), "$options": "i"}
        if machine_code and machine_code.strip():
            codes = resolve_machine_codes(db, machine_code)
            if codes:
                match_stage["operations.machineCode"] = {"$in": codes}
            else:
                match_stage["operations.machineCode"] = {"$regex": re.escape(machine_code.strip()), "$options": "i"}
        status_note = None
        if project_query and project_query.strip():
            match_stage["$or"] = project_query_clauses(project_query)
            # Looking up one job, the model also guessed a status ('In QC' for a job in 'QC') and then said the job did not exist.
            if "status" in match_stage and not db[proj_coll].count_documents(match_stage):
                without_status = {k: v for k, v in match_stage.items() if k != "status"}
                if db[proj_coll].count_documents(without_status):
                    match_stage = without_status
                    status_note = (f"No project matching '{project_query}' has status '{status}', so the status filter was dropped: "
                                   "these are the matching projects at the status they are actually in.")

        total_projects = db[proj_coll].count_documents(match_stage)
        status_breakdown = list(
            db[proj_coll].aggregate([
                {"$match": match_stage},
                {"$group": {"_id": "$status", "count": {"$sum": 1}, "total_qty": {"$sum": {"$ifNull": ["$totalQty", 0]}}}},
                {"$sort": {"count": -1}},
                {"$limit": 20},
            ])
        )

        from services.shopfloor_reports import overdue_job  # imported here: shopfloor_reports imports this module

        now = datetime.utcnow()
        capped = max(1, min(limit, 40))
        proj_docs = list(
            db[proj_coll].aggregate([
                {"$match": match_stage}, {"$sort": {"_id": -1}}, {"$limit": capped},
                {"$project": {
                    "_id": 0, "projectId": 1, "partNumber": 1, "partName": 1,
                    "material": 1, "grade": 1, "totalQty": 1, "priority": 1,
                    "status": 1, "rmStatus": 1, "startDate": 1, "dueDate": 1, "overdue": overdue_job(now),
                    "finalProducedQty": 1, "finalAcceptedQty": 1, "finalRejectedQty": 1,
                    "operations.opId": 1, "operations.machineCode": 1, "operations.estimatedMinutes": 1,
                }},
            ])
        )
        overdue_matching = db[proj_coll].count_documents({"$and": [match_stage, {"$expr": overdue_job(now)}]})
        by_account = {}
        if count_by_account:
            from services.analytics_tools import count_by_name  # imported here: analytics_tools imports this module
            jobs = list(db[proj_coll].find(match_stage, {"projectId": 1}))
            by_account = {"by_account": count_by_name(
                jobs, lambda j: account_from_project_code(j["projectId"].split("-")[0]) if j.get("projectId") else None)}

        downtime_summary = list(
            db["downtimelogs"].aggregate([
                {"$group": {
                    "_id": "$reason",
                    "events": {"$sum": 1},
                    "total_minutes": {"$sum": {"$ifNull": ["$durationMinutes", 0]}},
                }},
                {"$sort": {"total_minutes": -1}},
                {"$limit": 8},
            ])
        )

        timelog_summary = list(
            db["timelogs"].aggregate([
                {"$group": {
                    "_id": "$activityType",
                    "entries": {"$sum": 1},
                    "total_hours": {"$sum": {"$ifNull": ["$totalHours", 0]}},
                }},
                {"$sort": {"total_hours": -1}},
                {"$limit": 8},
            ])
        )

        return serialize_mongo({
            "instance": settings.INSTANCE_NAME,
            "source_database": "MES",
            "database": db_name,
            **({"status_filter_note": status_note} if status_note else {}),
            **by_account,
            "total_matching_projects": total_projects,
            "overdue_matching_projects": overdue_matching,
            "overdue_rule": "overdue = the due date has passed and the job is not Unplanned, On Hold, Dispatched or Cancelled (the MES "
                            "dashboard's rule). Only jobs marked overdue are overdue; a job due later is not.",
            "status_breakdown": [
                {"status": row.get("_id") or "Unknown", "projects": row.get("count", 0), "total_qty": row.get("total_qty", 0)}
                for row in status_breakdown
            ],
            "projects": proj_docs,
            "downtime_by_reason": [
                {"reason": row.get("_id") or "Unspecified", "events": row.get("events", 0), "total_minutes": row.get("total_minutes", 0)}
                for row in downtime_summary
            ],
            "timelogs_by_activity": [
                {"activity": row.get("_id") or "Unspecified", "entries": row.get("entries", 0), "total_hours": round(float(row.get("total_hours", 0)), 2)}
                for row in timelog_summary
            ],
        })
    except Exception as e:
        return _mes_error_response("get_mes_production_and_wip_summary", e, db_name)


def customer_by_code(codes: List[Dict[str, Any]]) -> Dict[str, str]:
    """Project code -> customer name, falling back to the 'Customer:' line of its notes."""
    out: Dict[str, str] = {}
    for d in codes:
        m = re.search(r"^Customer:[ \t]*(.+)$", d.get("notes") or "", re.M)
        name = re.sub(r"\s+", " ", str(d.get("customer") or (m.group(1) if m else ""))).strip()
        if name:
            out[d["code"]] = name
    return out


def account_from_project_code(code: str) -> str:
    """Project codes are '<serial><account>', e.g. 885BA -> BA."""
    m = re.fullmatch(r"\d*(.+)", code or "")
    return (m.group(1) if m else code or "Unknown").upper()


def ncr_project_code(ncr: Dict[str, Any]) -> Optional[str]:
    """The MES project code an NCR was raised against: its job key before the dash (904AG-1196 -> 904AG), else the code
    leading its external job reference (106TF26121 - Cover block -> 106TF)."""
    key = ncr.get("jobKey") or ""
    if key:
        return key.split("-")[0].upper()
    m = re.match(r"\s*(\d+[A-Za-z]+)", ncr.get("externalJobRef") or "")
    return m.group(1).upper() if m else None


def ncrs_by_account(ncrs: List[Dict[str, Any]], codes: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """NCR count per account (the letters of the project code, as GP Analysis by Account groups jobs), most first, with the
    customer names recorded on its project codes and the count per code."""
    customers = customer_by_code(codes)
    groups: Dict[str, Dict[str, Any]] = {}
    for n in ncrs:
        code = ncr_project_code(n)
        name = account_from_project_code(code) if code else "no project recorded"
        g = groups.setdefault(name, {"account": name, "ncrs": 0, "customers": set(), "project_codes": {}})
        g["ncrs"] += 1
        if code:
            g["project_codes"][code] = g["project_codes"].get(code, 0) + 1
            if code in customers:
                g["customers"].add(customers[code])
    return [{**g, "customers": sorted(g["customers"])} for g in sorted(groups.values(), key=lambda g: (-g["ncrs"], g["account"]))]


def _count_by(coll: Any, match: Dict[str, Any], field: str, label: str) -> Dict[str, int]:
    """Count of the matching records per value of a field, largest first; a missing value is 'no <label> recorded'."""
    rows = coll.aggregate([{"$match": match}, {"$group": {"_id": f"${field}", "n": {"$sum": 1}}}, {"$sort": {"n": -1, "_id": 1}}])
    return {str(r["_id"]) if r["_id"] not in (None, "") else f"no {label} recorded": r["n"] for r in rows}


def get_mes_quality_and_ncr_insights(
    search_query: Optional[str] = None,
    status: Optional[str] = None,
    severity: Optional[str] = None,
    limit: int = 15,
    year: Optional[int] = None,
) -> Dict[str, Any]:
    """
    Retrieve shop-floor quality control data: NCRs (`pl_ncrs`), CAPAs (`pl_capas`),
    and inspection results (`qualityinspections`) from the read-only MES database.
    Use this tool whenever the user asks about quality issues, defects, rejections,
    nonconformances (NCR), corrective actions (CAPA), or inspection pass/fail rates.

    Args:
        search_query: Optional keyword matching part number, defect text, NCR/CAPA number, or root cause.
        status: Optional NCR status filter (e.g. 'open', 'closed'), only when the question names a status.
        severity: Optional severity filter (e.g. 'Critical', 'Major', 'Minor').
        limit: Max NCR/CAPA items to return per list (default 15, max 40).
        year: Optional calendar year of the NCR reported date, for 'this year' questions.

    Returns:
        NCR counts (all by status; matching ones by category, disposition and customer account), matching NCRs newest
        first, CAPAs, inspections.
    """
    db_name: Optional[str] = None
    try:
        db = get_mes_db()
        db_name = db.name

        ncr_filter: Dict[str, Any] = {}
        capa_filter: Dict[str, Any] = {}
        if status and status.strip():
            s_reg = {"$regex": re.escape(status.strip()), "$options": "i"}
            ncr_filter["status"] = s_reg
            capa_filter["status"] = s_reg
        if severity and severity.strip():
            sev_reg = {"$regex": re.escape(severity.strip()), "$options": "i"}
            ncr_filter["severity"] = sev_reg
            capa_filter["severity"] = sev_reg
        if year:
            ncr_filter["reportedDate"] = {"$gte": datetime(int(year), 1, 1), "$lt": datetime(int(year) + 1, 1, 1)}
        if search_query and search_query.strip():
            q_reg = {"$regex": re.escape(search_query.strip()), "$options": "i"}
            ref = _ORDER_REF.match(search_query.strip())
            code_reg = {"$regex": "^S?" + re.escape(ref.group(1)) + "([ -]|$)", "$options": "i"} if ref else q_reg
            ncr_filter["$or"] = [
                {"ncrNumber": q_reg},
                {"externalJobRef": code_reg},
                {"extPartNumber": q_reg},
                {"extPartName": q_reg},
                {"defect": q_reg},
                {"rootCause": q_reg},
                {"dispositionNotes": q_reg},
            ]
            capa_filter["$or"] = [
                {"capaNumber": q_reg},
                {"title": q_reg},
                {"description": q_reg},
                {"rootCause": q_reg},
                {"correctiveAction": q_reg},
            ]

        capped = max(1, min(limit, 40))
        ncr_docs = list(
            db["pl_ncrs"].find(
                ncr_filter,
                {
                    "_id": 0, "ncrNumber": 1, "source": 1, "jobKey": 1, "externalJobRef": 1,
                    "extPartNumber": 1, "extPartName": 1, "eventType": 1,
                    "defect": 1, "severity": 1, "status": 1, "disposition": 1,
                    "quantityAffected": 1, "rootCause": 1, "reportedDate": 1, "dueDate": 1,
                    "ownerId": 1, "createdById": 1,
                },
            ).sort("_id", -1).limit(capped)
        )
        person_ids = {i for d in ncr_docs for i in (d.get("ownerId"), d.get("createdById")) if i}
        people = {
            u["_id"]: (f"{u.get('firstName') or ''} {u.get('lastName') or ''}".strip() or u.get("username"))
            for u in db["users"].find({"_id": {"$in": list(person_ids)}}, {"username": 1, "firstName": 1, "lastName": 1})
        } if person_ids else {}
        for d in ncr_docs:  # names instead of ids; None when the record has no owner, so the model cannot guess one
            d["owner"] = people.get(d.pop("ownerId", None))
            d["raised_by"] = people.get(d.pop("createdById", None))
            d["project_code"] = ncr_project_code(d)
            d["account"] = account_from_project_code(d["project_code"]) if d["project_code"] else None
        capa_docs = list(
            db["pl_capas"].find(
                capa_filter,
                {
                    "_id": 0, "capaNumber": 1, "title": 1, "severity": 1, "status": 1,
                    "effectivenessVerified": 1, "rootCause": 1,
                    "correctiveAction": 1, "preventiveAction": 1, "targetDate": 1,
                },
            ).sort("_id", -1).limit(capped)
        )
        inspection_summary = list(
            db["qualityinspections"].aggregate([
                {"$match": {"deletedAt": None}},
                {"$group": {"_id": {"status": "$status", "result": "$overallResult"}, "count": {"$sum": 1}}},
                {"$sort": {"count": -1}},
                {"$limit": 15},
            ])
        )

        status_counts = {
            str(r["_id"]): r["n"] for r in db["pl_ncrs"].aggregate([{"$group": {"_id": {"$toLower": {"$ifNull": ["$status", "unknown"]}}, "n": {"$sum": 1}}}])
        }
        closed_days = [
            (d["closedDate"] - d["reportedDate"]).total_seconds() / 86400
            for d in db["pl_ncrs"].find({"closedDate": {"$type": "date"}, "reportedDate": {"$type": "date"}}, {"closedDate": 1, "reportedDate": 1})
            if d["closedDate"] >= d["reportedDate"]
        ]
        matching = list(db["pl_ncrs"].find(ncr_filter, {"jobKey": 1, "externalJobRef": 1}))
        code_ids = sorted({c for c in map(ncr_project_code, matching) if c})
        codes = list(db["pl_project_codes"].find({"code": {"$in": code_ids}}, {"code": 1, "customer": 1, "notes": 1}))
        return serialize_mongo({
            "instance": settings.INSTANCE_NAME,
            "source_database": "MES",
            "database": db_name,
            "all_ncrs_by_status": {**status_counts, "total": sum(status_counts.values())},
            "average_days_to_close_ncr": round(sum(closed_days) / len(closed_days), 1) if closed_days else None,
            "closed_ncrs_measured": len(closed_days),
            "note": "all_ncrs_by_status counts the whole register and ignores the filters above; ncr_total_matching applies them. "
                    "Never say there are no open NCRs because a filtered search matched nothing: use all_ncrs_by_status. "
                    "For the most common causes give matching_ncrs_by_category with the counts, and quote the root cause text of "
                    "the listed NCRs; an NCR without a disposition has not been dispositioned yet. "
                    "An NCR's owner and raised_by are given by name; when owner is null the NCR has no owner recorded: say so, never guess one. "
                    "For which customer has the most NCRs give matching_ncrs_by_account: the account is the letters of the "
                    "project code (as GP Analysis by Account groups jobs), with the customer names recorded on its project codes.",
            "ncr_total_matching": db["pl_ncrs"].count_documents(ncr_filter),
            "matching_ncrs_by_category": _count_by(db["pl_ncrs"], ncr_filter, "eventType", "category"),
            "matching_ncrs_by_disposition": _count_by(db["pl_ncrs"], ncr_filter, "disposition", "disposition"),
            "matching_ncrs_by_account": ncrs_by_account(matching, codes),
            "ncrs": ncr_docs,
            "capa_total_matching": db["pl_capas"].count_documents(capa_filter),
            "capas": capa_docs,
            "inspection_summary": [
                {
                    "status": (row.get("_id") or {}).get("status"),
                    "overall_result": (row.get("_id") or {}).get("result"),
                    "count": row.get("count", 0),
                }
                for row in inspection_summary
            ],
        })
    except Exception as e:
        return _mes_error_response("get_mes_quality_and_ncr_insights", e, db_name)


def get_mes_resources_and_inventory(
    resource_type: str = "all",
    search_query: Optional[str] = None,
    limit: int = 20,
) -> Dict[str, Any]:
    """
    Query shop-floor machines, preventive maintenance work orders, raw material inventory,
    and cutting tool assemblies from the read-only MES database.
    Use this tool whenever the user asks about machine capacity/availability, raw metal bar/plate stock in MES,
    or CNC endmill/holder tool crib inventory. It does NOT report downtime or breakdowns (use get_downtime_report)
    and is not the place for maintenance due dates (use get_maintenance_report).

    Args:
        resource_type: 'machines', 'maintenance', 'materials', 'tooling', or 'all' (default).
        search_query: Optional keyword (e.g. 'Haas', 'VMC', '6061', 'CAT40', 'EM1').
        limit: Max records per resource category (default 20, max 40).

    Returns:
        Structured MES machines, PM work orders, raw material stock, and/or tool crib assemblies.
    """
    db_name: Optional[str] = None
    try:
        db = get_mes_db()
        db_name = db.name
        rt = (resource_type or "all").strip().lower()
        capped = max(1, min(limit, 40))
        q_esc = re.escape(search_query.strip()) if search_query and search_query.strip() else None

        result: Dict[str, Any] = {
            "instance": settings.INSTANCE_NAME,
            "source_database": "MES",
            "database": db_name,
            "resource_type": rt,
        }

        if rt in ("all", "machines", "machine"):
            m_filt = (
                {"$or": [{"code": {"$regex": q_esc, "$options": "i"}}, {"name": {"$regex": q_esc, "$options": "i"}}, {"manufacturer": {"$regex": q_esc, "$options": "i"}}]}
                if q_esc else {}
            )
            result["machines"] = list(
                db["pl_machines"].find(
                    m_filt,
                    {"_id": 0, "code": 1, "name": 1, "category": 1, "status": 1, "capacityHoursPerDay": 1, "hourlyRate": 1, "controllerBrand": 1, "manufacturer": 1, "model": 1},
                ).limit(capped)
            )

        if rt in ("all", "maintenance", "pm"):
            pm_filt = (
                {"$or": [{"resourceCode": {"$regex": q_esc, "$options": "i"}}, {"resourceName": {"$regex": q_esc, "$options": "i"}}, {"title": {"$regex": q_esc, "$options": "i"}}]}
                if q_esc else {}
            )
            result["pm_work_orders"] = list(
                db["pl_pm_work_orders"].find(
                    pm_filt,
                    {"_id": 0, "resourceCode": 1, "resourceName": 1, "title": 1, "type": 1, "priority": 1, "status": 1, "scheduledDate": 1},
                ).sort("_id", -1).limit(capped)
            )

        if rt in ("all", "materials", "raw_materials", "inventory"):
            mat_filt = (
                {"$or": [{"stockId": {"$regex": q_esc, "$options": "i"}}, {"material": {"$regex": q_esc, "$options": "i"}}, {"grade": {"$regex": q_esc, "$options": "i"}}]}
                if q_esc else {}
            )
            result["raw_materials"] = list(
                db["pl_raw_materials"].find(
                    mat_filt,
                    {"_id": 0, "stockId": 1, "material": 1, "grade": 1, "stockType": 1, "dimensions": 1, "quantity": 1, "unit": 1, "status": 1, "location": 1, "rack": 1},
                ).sort("_id", -1).limit(capped)
            )

        if rt in ("all", "tooling", "tools"):
            tool_filt = (
                {"$or": [{"assemblyCode": {"$regex": q_esc, "$options": "i"}}, {"name": {"$regex": q_esc, "$options": "i"}}, {"holderTaper": {"$regex": q_esc, "$options": "i"}}]}
                if q_esc else {}
            )
            result["tool_assemblies"] = list(
                db["pl_tool_assemblies"].find(
                    tool_filt,
                    {"_id": 0, "assemblyCode": 1, "name": 1, "holderType": 1, "holderTaper": 1, "colletInfo": 1, "reachClass": 1, "qtyAvailable": 1, "qtyInUse": 1, "cribLocation": 1},
                ).limit(capped)
            )

        return serialize_mongo(result)
    except Exception as e:
        return _mes_error_response("get_mes_resources_and_inventory", e, db_name)


MES_TOOLS = [
    get_mes_production_and_wip_summary,
    get_mes_quality_and_ncr_insights,
    get_mes_resources_and_inventory,
]
