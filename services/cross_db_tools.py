"""Cross-database read-only analytical tools joining MAKE (ERP), Supply Chain (SC), and MES.

Provides:
1. Quoted-vs-Actual Variance (`get_quoted_vs_actual_variance`): Compares MAKE quoted
   machining estimates (`master_part_data_cncs` / `quotes`) with MES `pl_projects`
   operation estimates and `timelogs` actual hours + scrap/rejection counts.
2. Supplier Scorecard & Delay Radar (`get_supplier_scorecard_and_delay_radar`): Ranks
   SC vendors (`suppliercompanies`) by PO volume, overdue/late deliveries, billed spend,
   and open PO issues (`purchaseorders`, `bills`, `poissues`).
"""

from __future__ import annotations

import logging
import re
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional

from core.db import db_manager, serialize_mongo
from services.analytics_tools import get_org_currency
from services.mes_tools import project_query_clauses

logger = logging.getLogger(__name__)

_DEFAULT_LIMIT = 15
_MAX_LIMIT = 50


def _clamp_limit(limit: Optional[int], default: int = _DEFAULT_LIMIT) -> int:
    try:
        val = int(limit) if limit is not None else default
    except (TypeError, ValueError):
        val = default
    return max(1, min(val, _MAX_LIMIT))


def _to_float(val: Any, default: float = 0.0) -> float:
    if val is None or isinstance(val, bool):
        return default
    try:
        return float(val)
    except (TypeError, ValueError):
        return default


def _parse_dt(val: Any) -> Optional[datetime]:
    if isinstance(val, datetime):
        return val if val.tzinfo else val.replace(tzinfo=timezone.utc)
    if isinstance(val, str) and val.strip():
        raw = val.strip().replace("Z", "+00:00")
        try:
            dt = datetime.fromisoformat(raw)
            return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)
        except ValueError:
            return None
    return None


def po_due_date(po: Dict[str, Any], lead_days: Any) -> Optional[datetime]:
    """When a PO is due to ship, as the SC dashboard's ESD tracker has it: the expected shipping date the supplier
    updated last, else the PO acceptance date plus the offer's lead time. (deliveryDate is when it was delivered.)"""
    esds = [e for e in po.get("expectedShippingDates") or [] if isinstance(e, dict)]
    if esds:
        latest = max(esds, key=lambda e: _parse_dt(e.get("updatedDate")) or datetime.min.replace(tzinfo=timezone.utc))
        return _parse_dt(latest.get("updateValue"))
    accepted = _parse_dt(po.get("poAcceptanceDate"))
    if accepted is None:
        return None
    return accepted + timedelta(days=_to_float(lead_days))


def po_shipped_date(po: Dict[str, Any], bill_shipped: List[Any]) -> Optional[datetime]:
    """The latest shipped date of the PO's bills (the dashboard's late-PO rule), else the PO's own shipped date."""
    dates = [d for d in (_parse_dt(v) for v in bill_shipped) if d]
    return max(dates) if dates else _parse_dt(po.get("shippedDate"))


def _error_payload(tool_name: str, error: Exception) -> Dict[str, Any]:
    return {
        "status": "error",
        "tool": tool_name,
        "error": str(error),
        "hint": "Check database connectivity and read-only credentials.",
    }


def _extract_make_cnc_minutes(doc: Dict[str, Any]) -> Dict[str, Any]:
    """Extract per-part and total quoted machining minutes from master_part_data_cncs."""
    qty = max(1.0, _to_float(doc.get("cnc_qty"), 1.0))
    rough_min = _to_float(doc.get("cnc_roughing_time_min"), 0.0)
    finish_min = _to_float(doc.get("cnc_finishing_time_min"), 0.0)
    setup_min = _to_float(doc.get("cnc_setup_time_min"), 0.0)
    per_part_min = rough_min + finish_min
    total_min = per_part_min * qty + setup_min
    return {
        "ref": doc.get("cnc_refId_version_filename") or "",
        "material": doc.get("cnc_material_grade") or "",
        "quoted_qty": qty,
        "quoted_hours_per_part": round(per_part_min / 60.0, 2),
        "quoted_total_hours": round(total_min / 60.0, 2),
    }


def get_quoted_vs_actual_variance(
    project_query: Optional[str] = None,
    limit: int = 15,
) -> Dict[str, Any]:
    """Compare quoted MAKE estimates vs MES shop-floor actual timelog hours and scrap.

    Args:
        project_query: Optional filter matching projectId, partNumber, partName, or material.
        limit: Max projects to analyze (1-50, default 15).
    """
    n = _clamp_limit(limit)
    try:
        mes_db = db_manager.get_sync_mes_db()
        make_db = db_manager.get_sync_erp_db()
        currency = get_org_currency()
    except Exception as exc:
        logger.warning("cross_db_tools.get_quoted_vs_actual_variance connection failed: %s", exc)
        return _error_payload("get_quoted_vs_actual_variance", exc)

    try:
        proj_filter: Dict[str, Any] = {}
        if project_query and project_query.strip():
            rx = re.compile(re.escape(project_query.strip()), re.IGNORECASE)
            # MES project id, part, or a MAKE order/project reference ("S1003BA V-0", "1003BA")
            proj_filter = {"$or": project_query_clauses(project_query) + [{"material": rx}]}

        projects = list(
            mes_db["pl_projects"]
            .find(
                proj_filter,
                {
                    "_id": 1,
                    "projectId": 1,
                    "baseProjectId": 1,
                    "partNumber": 1,
                    "partName": 1,
                    "material": 1,
                    "status": 1,
                    "totalQty": 1,
                    "operations": 1,
                    "finalProducedQty": 1,
                    "finalRejectedQty": 1,
                    "partTargetCost": 1,
                    "updatedAt": 1,
                },
            )
            .sort("updatedAt", -1)
            .limit(n)
        )

        if not projects:
            return {
                "status": "ok",
                "currency": currency,
                "matched_projects": 0,
                "items": [],
                "summary": "No MES projects matched the filter.",
            }

        # Aggregate actual timelog hours per project (supports ObjectId or string projectId)
        proj_ids = [p["_id"] for p in projects]
        proj_str_ids = [str(p.get("projectId") or "") for p in projects if p.get("projectId")]
        timelog_match: Dict[str, Any] = {
            "$or": [
                {"projectId": {"$in": proj_ids}},
                {"projectId": {"$in": proj_str_ids}},
            ]
        }
        timelog_rows = list(
            mes_db["timelogs"].aggregate(
                [
                    {"$match": timelog_match},
                    {
                        "$group": {
                            "_id": "$projectId",
                            "actual_hours": {"$sum": {"$ifNull": ["$totalHours", 0]}},
                            "log_count": {"$sum": 1},
                        }
                    },
                ]
            )
        )
        hours_by_key: Dict[str, Dict[str, Any]] = {}
        for row in timelog_rows:
            hours_by_key[str(row["_id"])] = {
                "actual_hours": round(_to_float(row.get("actual_hours")), 2),
                "log_count": int(row.get("log_count") or 0),
            }

        # Fetch candidate MAKE CNC master part records for matched partNumbers / projectIds
        search_tokens = []
        for p in projects:
            for key in ("partNumber", "projectId", "baseProjectId"):
                val = str(p.get(key) or "").strip()
                if val:
                    search_tokens.append(re.escape(val))

        make_cnc_docs: List[Dict[str, Any]] = []
        if search_tokens:
            token_rx = re.compile("|".join(search_tokens[:30]), re.IGNORECASE)
            make_cnc_docs = list(
                make_db["master_part_data_cncs"]
                .find(
                    {"cnc_refId_version_filename": token_rx},
                    {
                        "cnc_refId_version_filename": 1,
                        "cnc_material_grade": 1,
                        "cnc_qty": 1,
                        "cnc_roughing_time_min": 1,
                        "cnc_finishing_time_min": 1,
                        "cnc_setup_time_min": 1,
                    },
                )
                .limit(100)
            )

        items: List[Dict[str, Any]] = []
        total_mes_est_hrs = 0.0
        total_actual_hrs = 0.0
        total_overrun_count = 0

        for p in projects:
            pid_oid = str(p["_id"])
            pid_code = str(p.get("projectId") or "")
            part_num = str(p.get("partNumber") or "")
            base_pid = str(p.get("baseProjectId") or "")

            ops = p.get("operations") or []
            mes_est_min = sum(_to_float(op.get("estimatedMinutes")) for op in ops if isinstance(op, dict))
            mes_est_hrs = round(mes_est_min / 60.0, 2)

            tlog = hours_by_key.get(pid_oid) or hours_by_key.get(pid_code) or {"actual_hours": 0.0, "log_count": 0}
            actual_hrs = _to_float(tlog["actual_hours"])

            # Match MAKE CNC quote estimate if filename/ref contains partNumber or projectId
            make_match: Optional[Dict[str, Any]] = None
            for doc in make_cnc_docs:
                ref = str(doc.get("cnc_refId_version_filename") or "")
                ref_low = ref.lower()
                if (part_num and part_num.lower() in ref_low) or (pid_code and pid_code.lower() in ref_low) or (base_pid and base_pid.lower() in ref_low):
                    make_match = _extract_make_cnc_minutes(doc)
                    break

            baseline_hrs = make_match["quoted_total_hours"] if (make_match and make_match["quoted_total_hours"] > 0) else mes_est_hrs
            variance_hrs = round(actual_hrs - baseline_hrs, 2) if baseline_hrs > 0 else None
            variance_pct = round((variance_hrs / baseline_hrs) * 100.0, 1) if (variance_hrs is not None and baseline_hrs > 0) else None
            if variance_hrs is not None and variance_hrs > 0:
                total_overrun_count += 1

            total_mes_est_hrs += mes_est_hrs
            total_actual_hrs += actual_hrs

            produced = _to_float(p.get("finalProducedQty"))
            rejected = _to_float(p.get("finalRejectedQty"))
            scrap_pct = round((rejected / (produced + rejected)) * 100.0, 1) if (produced + rejected) > 0 else 0.0

            items.append(
                {
                    "projectId": pid_code or pid_oid,
                    "partNumber": part_num,
                    "partName": p.get("partName"),
                    "material": p.get("material"),
                    "status": p.get("status"),
                    "totalQty": p.get("totalQty"),
                    "producedQty": produced,
                    "rejectedQty": rejected,
                    "scrap_pct": scrap_pct,
                    "partTargetCost": p.get("partTargetCost"),
                    "mes_estimated_hours": mes_est_hrs,
                    "make_quoted_match": make_match,
                    "actual_timelog_hours": actual_hrs,
                    "timelog_entries": tlog["log_count"],
                    "variance_hours": variance_hrs,
                    "variance_pct": variance_pct,
                }
            )

        return serialize_mongo(
            {
                "status": "ok",
                "currency": currency,
                "matched_projects": len(items),
                "totals": {
                    "mes_estimated_hours": round(total_mes_est_hrs, 2),
                    "actual_timelog_hours": round(total_actual_hrs, 2),
                    "projects_over_estimate": total_overrun_count,
                },
                "items": items,
            }
        )
    except Exception as exc:
        logger.exception("Error in get_quoted_vs_actual_variance")
        return _error_payload("get_quoted_vs_actual_variance", exc)


def get_supplier_scorecard_and_delay_radar(
    search_query: Optional[str] = None,
    limit: int = 15,
) -> Dict[str, Any]:
    """Rank Supply Chain vendors by PO spend, overdue/late deliveries, bills, and PO issues.
    Use for overdue or late purchase orders: delay_radar lists POs past the date they were due to ship (the supplier's
    latest expected shipping date, else acceptance date plus lead time) and not shipped (overdue_open), or shipped
    after it (shipped_late), with the days; delayed_pos_count is the full number. Cancelled POs are left out.

    Args:
        search_query: Optional filter matching vendor companyName or supplierRefId.
        limit: Max suppliers and delayed POs to return (1-50, default 15).
    """
    n = _clamp_limit(limit)
    try:
        sc_db = db_manager.get_sync_sc_db()
        currency = get_org_currency()
    except Exception as exc:
        logger.warning("cross_db_tools.get_supplier_scorecard_and_delay_radar connection failed: %s", exc)
        return _error_payload("get_supplier_scorecard_and_delay_radar", exc)

    try:
        sup_filter: Dict[str, Any] = {}
        if search_query and search_query.strip():
            rx = re.compile(re.escape(search_query.strip()), re.IGNORECASE)
            sup_filter = {"$or": [{"companyName": rx}, {"supplierRefId": rx}]}

        suppliers = list(
            sc_db["suppliercompanies"]
            .find(
                sup_filter,
                {
                    "_id": 1,
                    "supplierRefId": 1,
                    "companyName": 1,
                    "status": 1,
                    "rating": 1,
                    "capabilities": 1,
                },
            )
            .limit(200)
        )
        sup_by_id: Dict[str, Dict[str, Any]] = {str(s["_id"]): s for s in suppliers}

        po_match: Dict[str, Any] = {}
        if sup_filter:
            po_match = {"supplierId": {"$in": [s["_id"] for s in suppliers]}}

        pos = list(
            sc_db["purchaseorders"]
            .find(
                po_match,
                {
                    "_id": 1,
                    "pORefId": 1,
                    "supplierId": 1,
                    "status": 1,
                    "totalAmount": 1,
                    "deliveryDate": 1,
                    "shippedDate": 1,
                    "createdAt": 1,
                    "isCompleted": 1,
                    "expectedShippingDates": 1,
                    "poAcceptanceDate": 1,
                    "supplierRfqOfferId": 1,
                },
            )
            .limit(1000)
        )
        lead_days = {o["_id"]: o.get("leadTime") for o in sc_db["supplierrfqoffers"].find(
            {"_id": {"$in": [p["supplierRfqOfferId"] for p in pos if p.get("supplierRfqOfferId")]}}, {"leadTime": 1})}
        bill_shipped: Dict[Any, List[Any]] = {}
        for b in sc_db["bills"].find({"purchaseOrderId": {"$in": [p["_id"] for p in pos]}, "shippedDate": {"$nin": [None, ""]}},
                                     {"purchaseOrderId": 1, "shippedDate": 1}):
            bill_shipped.setdefault(b["purchaseOrderId"], []).append(b["shippedDate"])

        # Aggregate bills and poissues by supplierId / purchaseOrderId where present
        issues_count_by_sup: Dict[str, int] = {}
        try:
            for row in sc_db["poissues"].aggregate(
                [{"$group": {"_id": "$supplierId", "cnt": {"$sum": 1}}}]
            ):
                if row.get("_id") is not None:
                    issues_count_by_sup[str(row["_id"])] = int(row.get("cnt") or 0)
        except Exception:
            pass

        billed_by_sup: Dict[str, float] = {}
        try:
            for row in sc_db["bills"].aggregate(
                [
                    {
                        "$group": {
                            "_id": "$supplierId",
                            "billed_total": {"$sum": {"$ifNull": ["$totalAmount", 0]}},
                        }
                    }
                ]
            ):
                if row.get("_id") is not None:
                    billed_by_sup[str(row["_id"])] = round(_to_float(row.get("billed_total")), 2)
        except Exception:
            pass

        now = datetime.now(timezone.utc)
        closed_statuses = {"completed", "closed", "delivered", "cancelled", "canceled"}
        vendor_stats: Dict[str, Dict[str, Any]] = {}
        delayed_pos: List[Dict[str, Any]] = []

        for po in pos:
            sid = str(po.get("supplierId") or "")
            sup = sup_by_id.get(sid, {})
            if sid not in vendor_stats:
                vendor_stats[sid] = {
                    "supplierId": sid,
                    "supplierRefId": sup.get("supplierRefId"),
                    "companyName": sup.get("companyName") or f"Supplier {sid[:8]}",
                    "status": sup.get("status"),
                    "rating": sup.get("rating"),
                    "po_count": 0,
                    "total_po_amount": 0.0,
                    "billed_amount": billed_by_sup.get(sid, 0.0),
                    "overdue_open_pos": 0,
                    "late_shipped_pos": 0,
                    "po_issues": issues_count_by_sup.get(sid, 0),
                }

            st = vendor_stats[sid]
            st["po_count"] += 1
            st["total_po_amount"] = round(st["total_po_amount"] + _to_float(po.get("totalAmount")), 2)

            status_low = str(po.get("status") or "").strip().lower()
            if status_low in ("cancelled", "canceled"):
                continue
            due_dt = po_due_date(po, lead_days.get(po.get("supplierRfqOfferId")))
            ship_dt = po_shipped_date(po, bill_shipped.get(po["_id"], []))
            done = status_low in closed_statuses or po.get("isCompleted") or po.get("deliveryDate")

            if due_dt and ship_dt and ship_dt.date() > due_dt.date():
                st["late_shipped_pos"] += 1
                days_late = (ship_dt - due_dt).days
                delayed_pos.append(
                    {
                        "pORefId": po.get("pORefId") or str(po["_id"]),
                        "companyName": st["companyName"],
                        "status": po.get("status"),
                        "totalAmount": _to_float(po.get("totalAmount")),
                        "due_to_ship": due_dt.date().isoformat(),
                        "shippedDate": ship_dt.date().isoformat(),
                        "days_delayed": days_late,
                        "delay_type": "shipped_late",
                    }
                )
            elif due_dt and not ship_dt and not done and now > due_dt:
                st["overdue_open_pos"] += 1
                days_overdue = (now - due_dt).days
                delayed_pos.append(
                    {
                        "pORefId": po.get("pORefId") or str(po["_id"]),
                        "companyName": st["companyName"],
                        "status": po.get("status"),
                        "totalAmount": _to_float(po.get("totalAmount")),
                        "due_to_ship": due_dt.date().isoformat(),
                        "shippedDate": None,
                        "days_delayed": days_overdue,
                        "delay_type": "overdue_open",
                    }
                )

        ranked_vendors = sorted(
            vendor_stats.values(),
            key=lambda x: (x["total_po_amount"], x["po_count"]),
            reverse=True,
        )[:n]
        delayed_pos_sorted = sorted(
            delayed_pos,
            key=lambda x: x["days_delayed"],
            reverse=True,
        )[:n]

        return serialize_mongo(
            {
                "status": "ok",
                "currency": currency,
                "total_suppliers_matched": len(suppliers),
                "total_pos_scanned": len(pos),
                "delayed_pos_count": len(delayed_pos),
                "top_vendors": ranked_vendors,
                "delay_radar": delayed_pos_sorted,
            }
        )
    except Exception as exc:
        logger.exception("Error in get_supplier_scorecard_and_delay_radar")
        return _error_payload("get_supplier_scorecard_and_delay_radar", exc)


CROSS_DB_TOOLS = [
    get_quoted_vs_actual_variance,
    get_supplier_scorecard_and_delay_radar,
]
