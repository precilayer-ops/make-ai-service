"""MES Actual vs Planned: the Reports page tab of that name, with the page's own figures. Read-only.

The tab shows GET /actual-vs-planned (MES server/modules/preci/routes/reports.ts) as it returns it: its cards and a row per
job (client/src/pages/reports-page.tsx). actual_vs_planned follows the handler, and the hours come from the handler's own
aggregation (services/reportReadModels.ts hoursByJobPipeline), so the figures equal the page for the same filters.
tests/page_parity/actual_vs_planned.js runs the MES code itself to check that.
"""
import math
from typing import Any, Dict, List, Optional

from services.mes_gp_report import (
    _num, in_production_window, jobs_in_production_window, log_window, page_filters, project_filter, shown_filters,
)
from services.mes_tools import _mes_error_response, get_mes_db
from services.shopfloor_reports import _js_round2

_PROJECT_FIELDS = {f: 1 for f in ("projectId", "partName", "partNumber", "totalQty", "status", "dueDate", "operations.estimatedMinutes")}


def mcs_query(project_ids: List[Any]) -> Dict[str, Any]:
    """The jobs' MCS sheets that are not superseded."""
    return {"projectId": {"$in": project_ids}, "status": {"$ne": "SUPERSEDED"}}


def log_query(job_ids: List[str], f: Dict[str, Any]) -> Dict[str, Any]:
    """The finished time logs of the jobs, clocked in inside the date filters when any is set."""
    q: Dict[str, Any] = {"clockOutTime": {"$exists": True}, "projectId": {"$in": job_ids}}
    win = log_window(f)
    if win:
        q["clockInTime"] = {k: v for k, v in (("$gte", win[0]), ("$lte", win[1])) if v}
    return q


def hours_pipeline(match: Dict[str, Any]) -> List[Dict[str, Any]]:
    """hoursByJobPipeline: hours logged per job."""
    return [{"$match": match}, {"$group": {"_id": "$projectId", "totalHours": {"$sum": {"$ifNull": ["$totalHours", 0]}}}}]


def actual_vs_planned(projects: List[Dict[str, Any]], mcs: List[Dict[str, Any]], hours: List[Dict[str, Any]]) -> Dict[str, Any]:
    """The handler's rows and cards, from the jobs on the page, their MCS sheets and the hours pipeline's result."""
    mcs_minutes: Dict[str, float] = {}
    for m in mcs:
        pid = str(m.get("projectId"))
        mcs_minutes[pid] = mcs_minutes.get(pid, 0.0) + sum(_num(sp.get("cycleTimeMin")) for sp in m.get("setupPlan") or [])
    actual_by_job = {h["_id"]: h.get("totalHours") or 0 for h in hours if h.get("_id")}
    rows = []
    for p in projects:
        op_minutes = sum(_num(op.get("estimatedMinutes")) for op in p.get("operations") or [])
        per_part_mcs = mcs_minutes.get(str(p.get("_id")), 0.0)
        qty = p.get("totalQty") if p.get("totalQty") is not None else 0
        planned = _js_round2((per_part_mcs if per_part_mcs > 0 else op_minutes) * (qty or 1) / 60)
        actual = _js_round2(actual_by_job.get(p.get("projectId"), 0))
        variance = _js_round2(actual - planned) if actual > 0 and planned > 0 else None
        pct = math.floor(variance / planned * 10000 + 0.5) / 100 if variance is not None else None
        rows.append({"projectId": p.get("projectId"), "partName": p.get("partName") or p.get("partNumber") or "", "status": p.get("status"),
                     "qty": qty, "plannedHrs": planned, "actualHrs": actual, "varianceHrs": variance, "variancePct": pct,
                     "dueDate": p.get("dueDate")})
    both = [r for r in rows if r["plannedHrs"] > 0 and r["actualHrs"] > 0]
    return {"totalJobs": len(rows), "jobsWithBothData": len(both),
            "overEstimate": sum(1 for r in both if (r["varianceHrs"] or 0) > 0),
            "underEstimate": sum(1 for r in both if (r["varianceHrs"] or 0) <= 0),
            "avgVariancePct": _js_round2(sum(r["variancePct"] or 0 for r in both) / len(both)) if both else None,
            "rows": rows}


def get_mes_actual_vs_planned(period: Optional[str] = None, date_basis: str = "project", statuses: Optional[str] = None,
                              project_code: Optional[str] = None, limit: int = 20) -> Dict[str, Any]:
    """
    The MES Reports page's Actual vs Planned tab, with its own figures: each job's planned hours, the hours logged on it and
    the variance, and the tab's cards (jobs over and under estimate, average variance %). Use for planned (or estimated) vs
    actual hours, which jobs ran over or under their planned hours, and how long a job or project took against its plan. In
    the MES chat, quoted vs actual hours means this: MES holds the planned time, not the quotation.

    Args:
        period: Plain words ('last month', 'this year', 'november'). Empty = all dates, as the tab opens.
        date_basis: 'project' (default; the Project Date filter: jobs started in the period) or 'production' (the Production
            Date filter: jobs with production in the period).
        statuses: Leave empty unless the user names statuses: the tab's default five (In QC, QC, In External Processing,
            Ready to Dispatch, Dispatched). Else comma-separated statuses, or 'all'.
        project_code: A project code such as '1003BA' for its jobs only (the tab's project code filter).
        limit: Maximum jobs to list (default 20), most over plan first.
    """
    db_name = None
    try:
        db = get_mes_db().on_primary()
        db_name = db.name
        f, label = page_filters(db, period, date_basis, statuses)
        f["project_code"] = (project_code or "").strip().upper() or None
        projects = list(db["pl_projects"].find(project_filter(f), _PROJECT_FIELDS))
        projects = in_production_window(projects, jobs_in_production_window(db, projects, f), f)
        mcs = list(db["pl_mcs"].find(mcs_query([p["_id"] for p in projects]), {"projectId": 1, "setupPlan.cycleTimeMin": 1}))
        hours = list(db["timelogs"].aggregate(hours_pipeline(log_query([p["projectId"] for p in projects if p.get("projectId")], f))))
        page = actual_vs_planned(projects, mcs, hours)

        jobs = sorted(page["rows"], key=lambda r: (r["varianceHrs"] is None, -(r["varianceHrs"] or 0)))
        shown = shown_filters(f)
        if f["project_code"]:
            shown["project_code"] = f["project_code"]
        return {
            "report": "MES Reports > Actual vs Planned",
            "period": label,
            "page_filters": shown,
            "cards": {"total_jobs": page["totalJobs"], "jobs_with_both": page["jobsWithBothData"], "over_estimate": page["overEstimate"],
                      "under_or_on_target": page["underEstimate"], "avg_variance_pct": page["avgVariancePct"]},
            "jobs": [{"job": r["projectId"], "part": r["partName"] or None, "status": "Final QC" if r["status"] == "In QC" else r["status"],
                      "qty": r["qty"], "planned_hours": r["plannedHrs"] or None, "actual_hours": r["actualHrs"] or None,
                      "variance_hours": r["varianceHrs"], "variance_pct": r["variancePct"], "due_date": r["dueDate"]}
                     for r in jobs[:max(1, int(limit or 20))]],
            "rules": ("These are the tab's own figures for the page_filters shown; say which statuses and dates they cover. Planned hours "
                      "= the job's MCS cycle time per part (its setup plan), or else its operations' estimated minutes, times the job "
                      "quantity. Actual hours = hours on the job's finished time logs" + (", clocked in inside the dates shown" if log_window(f) else "")
                      + ". Variance = actual - planned; a job is over estimate when it is above 0, and avg_variance_pct is the average of "
                      "the jobs with both figures. planned_hours null means the job has no planned time; actual_hours null means no time "
                      "logs (the page shows 'No time logs'); neither has a variance. Jobs are listed most over plan first. Planned time is "
                      "MES's plan for the job, not the MAKE quotation's hours."),
        }
    except Exception as e:  # noqa: BLE001
        return _mes_error_response("get_mes_actual_vs_planned", e, db_name)
