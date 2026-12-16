import logging
import re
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


def get_mes_production_and_wip_summary(
    status: Optional[str] = None,
    machine_code: Optional[str] = None,
    project_query: Optional[str] = None,
    limit: int = 15,
) -> Dict[str, Any]:
    """
    Retrieve shop-floor production, active WIP jobs/projects, operator timelogs,
    and machine downtime logs from the read-only MES database.
    Use this tool whenever the user asks about shop-floor jobs, WIP status,
    production delays, machining downtime reasons, or operator logged hours.

    Args:
        status: Optional job/project status filter (e.g. 'Dispatched', 'Production', 'InQC', 'Open').
        machine_code: Optional machine code filter (e.g. 'VMC-1', 'VMC-6', 'HAAS').
        project_query: Optional project ID, part number, or part name keyword to filter.
        limit: Max matching projects to return (default 15, max 40).

    Returns:
        Structured WIP status counts, matching MES projects/jobs, timelog summary, and top downtime reasons.
    """
    db_name: Optional[str] = None
    try:
        db = get_mes_db()
        db_name = db.name

        proj_coll = "pl_projects"
        match_stage: Dict[str, Any] = {}
        if status and status.strip():
            match_stage["status"] = {"$regex": re.escape(status.strip()), "$options": "i"}
        if machine_code and machine_code.strip():
            match_stage["operations.machineCode"] = {"$regex": re.escape(machine_code.strip()), "$options": "i"}
        if project_query and project_query.strip():
            q_esc = re.escape(project_query.strip())
            match_stage["$or"] = [
                {"projectId": {"$regex": q_esc, "$options": "i"}},
                {"baseProjectId": {"$regex": q_esc, "$options": "i"}},
                {"partNumber": {"$regex": q_esc, "$options": "i"}},
                {"partName": {"$regex": q_esc, "$options": "i"}},
                {"drawingNumber": {"$regex": q_esc, "$options": "i"}},
            ]

        total_projects = db[proj_coll].count_documents(match_stage)
        status_breakdown = list(
            db[proj_coll].aggregate([
                {"$match": match_stage},
                {"$group": {"_id": "$status", "count": {"$sum": 1}, "total_qty": {"$sum": {"$ifNull": ["$totalQty", 0]}}}},
                {"$sort": {"count": -1}},
                {"$limit": 20},
            ])
        )

        capped = max(1, min(limit, 40))
        proj_docs = list(
            db[proj_coll].find(
                match_stage,
                {
                    "_id": 0, "projectId": 1, "partNumber": 1, "partName": 1,
                    "material": 1, "grade": 1, "totalQty": 1, "priority": 1,
                    "status": 1, "rmStatus": 1, "startDate": 1, "dueDate": 1,
                    "finalProducedQty": 1, "finalAcceptedQty": 1, "finalRejectedQty": 1,
                    "operations.opId": 1, "operations.machineCode": 1, "operations.estimatedMinutes": 1,
                },
            ).sort("_id", -1).limit(capped)
        )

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
            "total_matching_projects": total_projects,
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


def get_mes_quality_and_ncr_insights(
    search_query: Optional[str] = None,
    status: Optional[str] = None,
    severity: Optional[str] = None,
    limit: int = 15,
) -> Dict[str, Any]:
    """
    Retrieve shop-floor quality control data: NCRs (`pl_ncrs`), CAPAs (`pl_capas`),
    and inspection results (`qualityinspections`) from the read-only MES database.
    Use this tool whenever the user asks about quality issues, defects, rejections,
    nonconformances (NCR), corrective actions (CAPA), or inspection pass/fail rates.

    Args:
        search_query: Optional keyword matching part number, defect text, NCR/CAPA number, or root cause.
        status: Optional NCR status filter (e.g. 'open', 'closed').
        severity: Optional severity filter (e.g. 'Critical', 'Major', 'Minor').
        limit: Max NCR/CAPA items to return per list (default 15, max 40).

    Returns:
        Structured NCR counts, CAPA corrective actions, and inspection summary.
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
        if search_query and search_query.strip():
            q_reg = {"$regex": re.escape(search_query.strip()), "$options": "i"}
            ncr_filter["$or"] = [
                {"ncrNumber": q_reg},
                {"externalJobRef": q_reg},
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
                    "_id": 0, "ncrNumber": 1, "source": 1, "externalJobRef": 1,
                    "extPartNumber": 1, "extPartName": 1, "eventType": 1,
                    "defect": 1, "severity": 1, "status": 1, "disposition": 1,
                    "quantityAffected": 1, "rootCause": 1, "reportedDate": 1, "dueDate": 1,
                },
            ).sort("_id", -1).limit(capped)
        )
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
                {"$group": {"_id": {"status": "$status", "result": "$overallResult"}, "count": {"$sum": 1}}},
                {"$sort": {"count": -1}},
                {"$limit": 15},
            ])
        )

        return serialize_mongo({
            "instance": settings.INSTANCE_NAME,
            "source_database": "MES",
            "database": db_name,
            "ncr_total_matching": db["pl_ncrs"].count_documents(ncr_filter),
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
    Use this tool whenever the user asks about machine capacity/availability, maintenance schedules,
    raw metal bar/plate stock in MES, or CNC endmill/holder tool crib inventory.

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
