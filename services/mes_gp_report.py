"""MES GP Analysis by Account: the Reports page tab of that name, with the page's own figures. Read-only.

The tab takes the Project Cost report (MES server/modules/preci/routes/reports.ts, GET /project-cost) and groups it by
account (client/src/components/reports/GpByAccountTab.tsx). job_costs follows the first for the fields the tab reads,
lot_cost_for_job the shared raw-material rules (shared/rmCost.ts) and gp_by_account the second, so the figures equal the
page for the same filters. tests/page_parity/gp_by_account.js runs the MES code itself to check that.
"""
import math
import re
from datetime import datetime, timedelta
from decimal import ROUND_HALF_UP, Decimal
from typing import Any, Dict, List, Optional, Set, Tuple

from services.mes_tools import _mes_error_response, account_from_project_code, customer_by_code, get_mes_db
from services.shopfloor_reports import _js_round2, parse_period

PAGE_DEFAULT_STATUSES = ["In QC", "QC", "In External Processing", "Ready to Dispatch", "Dispatched"]
_QUALITY_REPEATS = ("Rework", "Remake", "Repair")
_SELLING_PRICE_FACTOR = 0.7  # the tab's selling price: target cost marked up to a 30% margin

_PROJECT_FIELDS = {f: 1 for f in ("projectId", "totalQty", "rmCost", "rmManualOverride", "externalProcCost", "additionalCosts.totalCost",
                                   "partTargetCost", "repeatType", "finalProducedQty")}
_LOG_FIELDS = {f: 1 for f in ("projectId", "operatorName", "machineCode", "totalHours", "laborRate", "machineRate", "clockInTime", "qtyProduced")}
_LOT_FIELDS = {f: 1 for f in ("pricingMode", "ratePerUnit", "ratePerKg", "totalPrice", "originalWeightKg", "weightKg", "quantity", "linkedJobIds", "withdrawals")}


def _num(v: Any) -> float:
    """shared/rmCost.ts num(): the number when it is finite, else 0."""
    return float(v) if isinstance(v, (int, float)) and math.isfinite(v) else 0.0


def lot_total_value(lot: Dict[str, Any]) -> float:
    if lot.get("totalPrice") is not None and lot.get("totalPrice") != "":
        return _num(lot["totalPrice"])
    mode = lot.get("pricingMode")
    if mode == "per_kg":
        weight = lot.get("originalWeightKg")
        return _num(lot.get("ratePerKg")) * _num(weight if weight is not None else lot.get("weightKg"))
    if mode == "per_unit":
        return _num(lot.get("ratePerUnit")) * _num(lot.get("quantity"))
    return 0.0


def lot_cost_for_job(lot: Dict[str, Any], job_id: str) -> Tuple[float, bool]:
    """(cost of this lot's material the job consumed, whether it was issued to the job rather than only linked)."""
    withdrawals = lot.get("withdrawals") if isinstance(lot.get("withdrawals"), list) else []
    for_job = [w for w in withdrawals if isinstance(w, dict) and (w.get("jobId") == job_id or (isinstance(w.get("jobIds"), list) and job_id in w["jobIds"]))]
    if for_job:
        mode, total = lot.get("pricingMode"), lot_total_value(lot)
        lot_qty = _num(lot.get("quantity"))
        if lot_qty <= 0:
            lot_qty = sum(_num(w.get("quantityWithdrawn")) for w in withdrawals if isinstance(w, dict))
        cost = 0.0
        for w in for_job:
            qw = _num(w.get("quantityWithdrawn"))
            if mode == "per_unit" and _num(lot.get("ratePerUnit")) > 0:
                cost += qw * _num(lot.get("ratePerUnit"))
            elif mode == "per_kg" and _num(w.get("weightWithdrawn")) > 0:
                cost += _num(w.get("weightWithdrawn")) * _num(lot.get("ratePerKg"))
            elif lot_qty > 0:
                cost += total * (qw / lot_qty)
            else:
                cost += total if w.get("isFullWithdrawal") else 0
        return cost, True
    linked = lot.get("linkedJobIds") if isinstance(lot.get("linkedJobIds"), list) else []
    if job_id in linked:
        return lot_total_value(lot) / (len(linked) or 1), False
    return 0.0, False


def job_rm_cost_from_lots(lots: List[Dict[str, Any]], job_id: str) -> float:
    """Issued lots only when any was issued to the job, else the lots linked to it at ordering."""
    rows = [(lot, *lot_cost_for_job(lot, job_id)) for lot in lots]
    used = [r for r in rows if r[2]] or [r for r in rows if isinstance(r[0].get("linkedJobIds"), list) and job_id in r[0]["linkedJobIds"]]
    cost = 0.0
    for r in used:
        cost += r[1]
    return cost


def lots_by_job(lots: List[Dict[str, Any]]) -> Dict[str, List[Dict[str, Any]]]:
    """Every job a lot was linked or issued to -> its lots (services/rmLots.ts buildRmLotsByJob; a stock hold changes
    only the status the page shows, not the cost)."""
    by_job: Dict[str, List[Dict[str, Any]]] = {}
    for lot in lots:
        jobs = dict.fromkeys(j for j in lot.get("linkedJobIds") or [] if j)
        for w in lot.get("withdrawals") or []:
            if w and w.get("jobId"):
                jobs[w["jobId"]] = None
            jobs.update(dict.fromkeys(j for j in (w or {}).get("jobIds") or [] if j))
        for j in jobs:
            by_job.setdefault(j, []).append(lot)
    return by_job


def log_window(f: Dict[str, Any]) -> Optional[Tuple[Optional[datetime], Optional[datetime]]]:
    """The project-date and production-date windows intersected (buildLogWindow); None when neither is set."""
    starts = [d for d in (f["proj_start"], f["prod_start"]) if d]
    ends = [d for d in (f["proj_end"], f["prod_end"]) if d]
    if not starts and not ends:
        return None
    return (max(starts) if starts else None, min(ends) if ends else None)


def _in(d: Any, start: Optional[datetime], end: Optional[datetime]) -> bool:
    return isinstance(d, datetime) and (start is None or d >= start) and (end is None or d <= end)


def project_filter(f: Dict[str, Any]) -> Dict[str, Any]:
    """The page's job filter (buildProjectFilter): statuses, project start date and a project code's jobs."""
    q: Dict[str, Any] = {}
    if f["statuses"]:
        q["status"] = {"$in": f["statuses"]}
    if f["proj_start"] or f["proj_end"]:
        q["startDate"] = {k: v for k, v in (("$gte", f["proj_start"]), ("$lte", f["proj_end"])) if v}
    if f.get("project_code"):
        q["projectId"] = {"$regex": f"^{re.escape(f['project_code'])}-"}
    return q


def page_filters(db: Any, period: Optional[str], date_basis: str, statuses: Optional[str]) -> Tuple[Dict[str, Any], str]:
    """The Reports page's filters from plain words: the statuses (the page's default five when none are named, 'all' for
    none), and the period as its Project Date (jobs started in it) or Production Date filter, from 00:00 on the first day
    to 23:59:59.999 on the last (UTC), as the page sends them. Returns (filters, the period's label)."""
    wanted = (statuses or "").strip()
    if not wanted:
        status_list: Optional[List[str]] = PAGE_DEFAULT_STATUSES
    elif wanted.lower() == "all":
        status_list = None
    else:
        known = {str(s).lower(): s for s in db["pl_projects"].distinct("status") if s}
        status_list = [known.get(s.strip().lower(), s.strip()) for s in wanted.split(",") if s.strip()]
    start, end, label = parse_period(period)
    by_project = not (date_basis or "").strip().lower().startswith("prod")
    first = last = None
    if start is not None and end is not None:
        first, last = start, end - timedelta(milliseconds=1)
    f = {"statuses": status_list, "proj_start": first if by_project else None, "proj_end": last if by_project else None,
         "prod_start": None if by_project else first, "prod_end": None if by_project else last}
    if first is not None:
        label += ", by project start date" if by_project else ", by production date"
    return f, label


def shown_filters(f: Dict[str, Any]) -> Dict[str, Any]:
    """The filters as set on the page."""
    shown: Dict[str, Any] = {"statuses": f["statuses"] or "all"}
    for name, start, end in (("project_date", f["proj_start"], f["proj_end"]), ("production_date", f["prod_start"], f["prod_end"])):
        if start is not None:
            shown[name] = {"from": f"{start:%Y-%m-%d}", "to": f"{end:%Y-%m-%d}"}
    return shown


def jobs_in_production_window(db: Any, projects: List[Dict[str, Any]], f: Dict[str, Any]) -> Optional[Set[str]]:
    """With a production date set, the jobs with a clock-in inside the window (buildJobsInProductionWindow), else None."""
    if not (f["prod_start"] or f["prod_end"]):
        return None
    win = log_window(f)
    ids = [p["projectId"] for p in projects if p.get("projectId")]
    clock_in = {k: v for k, v in (("$gte", win[0]), ("$lte", win[1])) if v}
    return {str(j) for j in db["timelogs"].distinct("projectId", {"projectId": {"$in": ids}, "clockInTime": clock_in})}


def in_production_window(projects: List[Dict[str, Any]], jobs_in_window: Optional[Set[str]], f: Dict[str, Any]) -> List[Dict[str, Any]]:
    """With a production date set, only jobs with a clock-in inside the window (filterByLogsInWindow)."""
    if not (f["prod_start"] or f["prod_end"]) or jobs_in_window is None:
        return projects
    return [p for p in projects if isinstance(p.get("projectId"), str) and p["projectId"] and p["projectId"] in jobs_in_window]


def job_costs(projects: List[Dict[str, Any]], logs: List[Dict[str, Any]], machines: List[Dict[str, Any]], operators: List[Dict[str, Any]],
              lots: List[Dict[str, Any]], codes: List[Dict[str, Any]], f: Dict[str, Any]) -> List[Dict[str, Any]]:
    """The Project Cost report's row for each job, with the fields the GP tab reads. With a production date set, a job's
    target, RM and external cost are prorated by its production inside the window, like the page."""
    machine_rates = {m.get("code"): m.get("hourlyRate") or 0 for m in machines}
    op_rates = {o.get("label"): o.get("hourlyRate") or 0 for o in operators}
    logs_by_job: Dict[str, List[Dict[str, Any]]] = {}
    for log in logs:
        logs_by_job.setdefault(log.get("projectId") or "", []).append(log)
    job_lots = lots_by_job(lots)
    customers = customer_by_code(codes)
    win = log_window(f)
    has_prod_win = bool(f["prod_start"] or f["prod_end"])
    rows = []
    for p in projects:
        job_id = p.get("projectId")
        all_logs = logs_by_job.get(job_id) or []
        clipped = [log for log in all_logs if _in(log.get("clockInTime"), *win)] if win else all_logs
        qty = p.get("totalQty") or 1
        share = 1
        if has_prod_win:
            from_logs = sum(float(log.get("qtyProduced") or 0) for log in all_logs if log.get("qtyProduced") is not None)
            final_qty = float(p.get("finalProducedQty") or 0)
            denom_qty = final_qty if final_qty > 0 else from_logs
            in_prod = [log for log in all_logs if _in(log.get("clockInTime"), f["prod_start"], f["prod_end"])]
            qty_logs = [log for log in in_prod if log.get("qtyProduced") is not None]
            full_hours = sum(float(log.get("totalHours") or 0) for log in all_logs)
            if qty_logs and denom_qty > 0:
                share = min(1, sum(float(log.get("qtyProduced") or 0) for log in qty_logs) / denom_qty)
            elif full_hours > 0:
                share = min(1, sum(float(log.get("totalHours") or 0) for log in in_prod) / full_hours)
            elif not all_logs:
                share = 0
        if p.get("rmManualOverride") is True:
            rm_full = (p.get("rmCost") or 0) * qty
        else:
            rm_full = job_rm_cost_from_lots(job_lots.get(job_id) or [], job_id)
        ext_full = p.get("externalProcCost") or 0
        if isinstance(p.get("additionalCosts"), list) and p["additionalCosts"]:
            ext_full = sum(c.get("totalCost") or 0 for c in p["additionalCosts"])
        resource = crew = 0.0
        for log in clipped:
            hours = log.get("totalHours") or 0
            if log.get("machineCode"):
                resource += hours * (log["machineRate"] if log.get("machineRate") is not None else machine_rates.get(log["machineCode"]) or 0)
            if log.get("operatorName"):
                crew += hours * (log["laborRate"] if log.get("laborRate") is not None else op_rates.get(log["operatorName"]) or 0)
        no_target = not p.get("partTargetCost") or p["partTargetCost"] <= 0
        quality = p.get("repeatType") in _QUALITY_REPEATS
        target = 0 if no_target or quality else (p.get("partTargetCost") or 0) * qty * share
        rows.append({"projectId": job_id, "customerName": customers.get(str(job_id or "").split("-")[0]) or "",
                     "rmCost": _js_round2(rm_full * share), "totalCost": _js_round2(ext_full * share + resource + crew),
                     "targetCost": _js_round2(target), "noTarget": no_target, "isQualityCost": quality})
    return rows


def _totals() -> Dict[str, Any]:
    return {"jobs": 0, "sales": 0.0, "rmCost": 0.0, "convCost": 0.0, "qualityCost": 0.0, "noTarget": 0}


def _add_job(t: Dict[str, Any], row: Dict[str, Any]) -> None:
    rm, conv = float(row["rmCost"] or 0), float(row["totalCost"] or 0)
    if row["isQualityCost"]:
        t["jobs"] += 1
        t["qualityCost"] += rm + conv
    elif row["noTarget"]:
        t["noTarget"] += 1
    else:
        t["jobs"] += 1
        t["sales"] += (row["targetCost"] or 0) / _SELLING_PRICE_FACTOR
        t["rmCost"] += rm
        t["convCost"] += conv


def gp_by_account(rows: List[Dict[str, Any]]) -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
    """(accounts with their project codes, highest sales value first; the tab's total row)."""
    groups: Dict[str, Dict[str, Any]] = {}
    for row in rows:
        code = str(row.get("projectId") or "").split("-")[0] or "Unknown"
        name = account_from_project_code(code)
        a = groups.setdefault(name, {"account": name, "names": {}, "codes": {}, **_totals()})
        if row["customerName"]:
            a["names"][row["customerName"]] = a["names"].get(row["customerName"], 0) + 1
        _add_job(a, row)
        _add_job(a["codes"].setdefault(code, {"code": code, **_totals()}), row)
    accounts = []
    for a in groups.values():
        names = a.pop("names")
        a["customer"] = max(names, key=names.get) if names else ""
        a["codes"] = sorted(a["codes"].values(), key=lambda c: -c["sales"])
        accounts.append(a)
    accounts.sort(key=lambda a: -a["sales"])
    total = _totals()
    for a in accounts:
        for k in total:
            total[k] += a[k]
    return accounts, total


def _shown_money(x: float) -> float:
    """Money as the page shows it: toLocaleString rounds the number's shortest decimal form half away from zero (2.675 -> 2.68)."""
    return float(Decimal(repr(x)).quantize(Decimal("0.01"), ROUND_HALF_UP))


def _shown_pct(x: float) -> float:
    """GP % as the page shows it: toFixed(1) rounds the exact binary value half away from zero."""
    return float(Decimal(x).quantize(Decimal("0.1"), ROUND_HALF_UP))


def page_figures(t: Dict[str, Any]) -> Dict[str, Any]:
    """One row of the tab (or its cards) as the page shows it: money to 2 decimals, GP % to 1."""
    total_cost = t["rmCost"] + t["convCost"] + t["qualityCost"]
    gp = t["sales"] - total_cost
    return {"jobs": t["jobs"], "sales_value": _shown_money(t["sales"]), "rm_cost": _shown_money(t["rmCost"]),
            "conversion_cost": _shown_money(t["convCost"]), "quality_cost": _shown_money(t["qualityCost"]),
            "total_cost": _shown_money(total_cost), "gross_profit": _shown_money(gp),
            "gp_pct": _shown_pct(gp / t["sales"] * 100) if t["sales"] > 0 else None, "jobs_without_target": t["noTarget"]}


def get_mes_gp_by_account(period: Optional[str] = None, date_basis: str = "project", statuses: Optional[str] = None,
                          account: Optional[str] = None, limit: int = 20) -> Dict[str, Any]:
    """
    The MES Reports page's GP Analysis by Account tab, with its own figures: sales value (target cost ÷ 0.7), RM,
    conversion and quality cost, gross profit and GP % per customer account, and the tab's cards. Use for sales value,
    gross profit, GP %, margin or profit from MES. In the MAKE chat, invoiced sales come from the MAKE tools.

    Args:
        period: Plain words ('this year', 'last month', 'november', '2026'). Empty = all dates, as the tab opens.
        date_basis: 'project' (default; the Project Date filter: jobs started in the period, in full) or 'production'
            (the Production Date filter: production in the period, prorated).
        statuses: Leave empty unless the user names statuses: the tab's default five (In QC, QC, In External Processing,
            Ready to Dispatch, Dispatched) are jobs with their costs in. Else comma-separated statuses, or 'all'.
        account: An account such as 'BA' to list its project codes.
        limit: Maximum accounts to list (default 20, highest sales first).
    """
    db_name = None
    try:
        db = get_mes_db().on_primary()  # the page reads the primary; its rate tables keep the last row of a name, so order matters
        db_name = db.name
        f, label = page_filters(db, period, date_basis, statuses)
        projects = list(db["pl_projects"].find(project_filter(f), _PROJECT_FIELDS))
        projects = in_production_window(projects, jobs_in_production_window(db, projects, f), f)
        ids = [p["projectId"] for p in projects if p.get("projectId")]
        logs = list(db["timelogs"].find({"clockOutTime": {"$exists": True}, "projectId": {"$in": ids}}, _LOG_FIELDS))
        lots = list(db["pl_raw_materials"].find({"$or": [{"linkedJobIds": {"$in": ids}}, {"withdrawals.jobId": {"$in": ids}},
                                                         {"withdrawals.jobIds": {"$in": ids}}]}, _LOT_FIELDS))
        code_ids = list(dict.fromkeys(i.split("-")[0] for i in ids if i.split("-")[0]))
        codes = list(db["pl_project_codes"].find({"code": {"$in": code_ids}}, {"code": 1, "customer": 1, "notes": 1}))
        machines = list(db["pl_machines"].find({}, {"code": 1, "hourlyRate": 1}))
        operators = list(db["pl_master_data"].find({"category": "operator"}, {"label": 1, "hourlyRate": 1}))
        accounts, total = gp_by_account(job_costs(projects, logs, machines, operators, lots, codes, f))

        out: Dict[str, Any] = {
            "report": "MES Reports > GP Analysis by Account",
            "period": label,
            "page_filters": shown_filters(f),
            "cards": page_figures(total),
            "accounts_count": len(accounts),
            "accounts": [{"account": a["account"], "customer": a["customer"] or None, **page_figures(a)} for a in accounts[:max(1, int(limit or 20))]],
            "rules": ("These are the tab's own figures for the page_filters shown; say which statuses and dates they cover, and that the "
                      "same filters on the Reports page show the same figures (the tab opens on the default five statuses with no dates). "
                      "Sales value is each job's target cost ÷ 0.7, the target marked up to a 30% margin: MES's estimate from target costs, "
                      "not invoiced sales. Total cost = RM + conversion + quality cost; quality cost is the RM and conversion cost of rework, "
                      "remake and repair jobs; gross profit = sales value - total cost. Jobs without a target cost are left out of sales and "
                      "cost and counted in jobs_without_target: mention them when there are any. Jobs not yet made carry their sales value "
                      "but little cost, so with statuses beyond the default five GP reads high: say so."
                      + (" By project start date, each job counts in full in the period it started." if f["proj_start"] else
                         " By production date, a job counts only its production inside the period (its target, RM and external cost are "
                         "prorated) and jobs with no time logs in it are left out, as the Production Date filter does." if f["prod_start"] else "")),
        }
        if account:
            hit = next((a for a in accounts if a["account"] == account.strip().upper()), None)
            if hit is None:
                out["account_note"] = f"No jobs for account {account.strip().upper()} with these filters."
            else:
                out["account"] = {"account": hit["account"], "customer": hit["customer"] or None, **page_figures(hit),
                                  "project_codes": [{"code": c["code"], **page_figures(c)} for c in hit["codes"]]}
        return out
    except Exception as e:  # noqa: BLE001
        return _mes_error_response("get_mes_gp_by_account", e, db_name)

