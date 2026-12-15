"""CAM Setup, Machine Envelope & Tool Crib Advisor (MAKE + MES Read-Only).

Combines:
- MAKE `staging_part_datas` geometry, hole/bore features, and DFM flags
- MAKE `cnc_material_machine_mrrs` / `material_specs` (`lookup_material`, `lookup_machine_and_mrr`)
- MES `pl_machines` (live machine availability & travel envelope)
- MES `pl_tool_assemblies` (tool crib stock & reach check)
"""

from __future__ import annotations

import logging
import re
from typing import Any, Dict, List, Optional

from core.db import db_manager, serialize_mongo
from services.cad_estimator import (
    _extract_staging_geometry,
    lookup_machine_and_mrr,
    lookup_material,
)

logger = logging.getLogger(__name__)


def _to_float(val: Any, default: float = 0.0) -> float:
    if val is None or isinstance(val, bool):
        return default
    try:
        return float(val)
    except (TypeError, ValueError):
        return default


def get_cam_setup_and_tooling_advice(
    part_or_project_query: str,
    material: str = "Aluminum 6061-T6",
    machine_code: Optional[str] = None,
) -> Dict[str, Any]:
    """Recommend CAM setups, CNC machine fit, MRR parameters, and MES crib tools for a part.

    Args:
        part_or_project_query: Part filename, name, or MES projectId/partNumber to inspect.
        material: Target material grade (default 'Aluminum 6061-T6').
        machine_code: Optional MES machine code/name filter.
    """
    if not part_or_project_query or not str(part_or_project_query).strip():
        return {"status": "error", "error": "part_or_project_query is required."}

    query = str(part_or_project_query).strip()
    try:
        make_db = db_manager.get_sync_erp_db()
        mes_db = db_manager.get_sync_mes_db()
    except Exception as exc:
        logger.warning("cam_advisor connection failed: %s", exc)
        return {"status": "error", "error": str(exc)}

    try:
        rx = re.compile(re.escape(query), re.IGNORECASE)
        stg = make_db["staging_part_datas"].find_one(
            {"$or": [{"file": rx}, {"name": rx}, {"partNumber": rx}]}
        )

        # Fallback: look up MES project if query matches a projectId/partNumber
        mes_project = mes_db["pl_projects"].find_one(
            {"$or": [{"projectId": rx}, {"partNumber": rx}, {"partName": rx}]},
            {"projectId": 1, "partNumber": 1, "partName": 1, "material": 1, "operations": 1},
        )
        if not stg and mes_project and mes_project.get("partNumber"):
            pn_rx = re.compile(re.escape(str(mes_project["partNumber"])), re.IGNORECASE)
            stg = make_db["staging_part_datas"].find_one(
                {"$or": [{"file": pn_rx}, {"name": pn_rx}]}
            )

        effective_material = (
            (mes_project or {}).get("material")
            or material
            or "Aluminum 6061-T6"
        )
        mat_info = lookup_material(effective_material)
        inferred_process = (stg or {}).get("type") or "CNC_MILLING"
        mrr_info = lookup_machine_and_mrr(
            machine_type=inferred_process,
            material_id=mat_info.get("material_id"),
            material_family=mat_info.get("material_family"),
        )

        geometry: Optional[Dict[str, Any]] = None
        dfm_warnings: List[str] = []
        hole_summary: Dict[str, Any] = {"hole_count": 0, "bore_count": 0, "max_depth_mm": 0.0, "min_diameter_mm": None}

        if stg:
            geometry = _extract_staging_geometry(stg, query)
            min_wall = _to_float(stg.get("dfm_thicknessAnalysis_minThickness"), 0.0)
            inaccessible = int(_to_float(stg.get("dfm_faceAccessibility_numInaccessibleFaces"), 0.0))
            if 0.0 < min_wall < 1.5:
                dfm_warnings.append(
                    f"Thin wall detected ({min_wall:.2f} mm < 1.5 mm): reduce radial stepover/DOC and use climb milling to avoid chatter."
                )
            if inaccessible > 0:
                dfm_warnings.append(
                    f"{inaccessible} inaccessible face(s) detected: plan multi-axis (4/5-axis) or secondary op flip."
                )

            holes = stg.get("features_holes") or []
            bores = stg.get("features_bores") or []
            diameters: List[float] = []
            max_depth = 0.0
            for feat in (holes if isinstance(holes, list) else []) + (bores if isinstance(bores, list) else []):
                if isinstance(feat, dict):
                    d = _to_float(feat.get("diameter_mm") or feat.get("diameter"), 0.0)
                    dep = _to_float(feat.get("depth_mm") or feat.get("depth"), 0.0)
                    if d > 0:
                        diameters.append(d)
                    if dep > max_depth:
                        max_depth = dep

            hole_summary = {
                "hole_count": len(holes) if isinstance(holes, list) else 0,
                "bore_count": len(bores) if isinstance(bores, list) else 0,
                "max_depth_mm": round(max_depth, 2),
                "min_diameter_mm": round(min(diameters), 2) if diameters else None,
            }
            if hole_summary["min_diameter_mm"] and max_depth > 0:
                ld_ratio = max_depth / hole_summary["min_diameter_mm"]
                if ld_ratio >= 5.0:
                    dfm_warnings.append(
                        f"Deep hole/pocket L/D ratio ~{ld_ratio:.1f}x: use peck drilling or reduced-neck carbide endmill."
                    )

        # Query MES machines
        machine_filter: Dict[str, Any] = {}
        if machine_code and machine_code.strip():
            m_rx = re.compile(re.escape(machine_code.strip()), re.IGNORECASE)
            machine_filter = {"$or": [{"machineCode": m_rx}, {"name": m_rx}]}
        machines = list(
            mes_db["pl_machines"]
            .find(
                machine_filter,
                {"machineCode": 1, "name": 1, "type": 1, "status": 1, "travelX": 1, "travelY": 1, "travelZ": 1, "axes": 1},
            )
            .limit(10)
        )

        # Check envelope fit against MES machines if geometry is known
        machine_checks: List[Dict[str, Any]] = []
        bbox_dims = sorted(
            [
                _to_float((geometry or {}).get("dx_mm")),
                _to_float((geometry or {}).get("dy_mm")),
                _to_float((geometry or {}).get("dz_mm")),
            ],
            reverse=True,
        )
        for m in machines:
            tx = _to_float(m.get("travelX"))
            ty = _to_float(m.get("travelY"))
            tz = _to_float(m.get("travelZ"))
            fits: Optional[bool] = None
            if geometry and tx > 0 and ty > 0 and tz > 0:
                travels = sorted([tx, ty, tz], reverse=True)
                fits = all(b <= t for b, t in zip(bbox_dims, travels))
            machine_checks.append(
                {
                    "machineCode": m.get("machineCode") or m.get("name"),
                    "name": m.get("name"),
                    "status": m.get("status"),
                    "axes": m.get("axes"),
                    "envelope_fits": fits,
                }
            )

        # Query MES tool crib assemblies
        crib_tools = list(
            mes_db["pl_tool_assemblies"]
            .find(
                {},
                {"toolCode": 1, "name": 1, "type": 1, "diameter": 1, "fluteLength": 1, "availableQty": 1, "quantity": 1, "status": 1},
            )
            .limit(20)
        )

        recommended_tools: List[Dict[str, Any]] = []
        min_diam = hole_summary.get("min_diameter_mm")
        req_depth = hole_summary.get("max_depth_mm") or 0.0
        for t in crib_tools:
            qty = _to_float(t.get("availableQty") if t.get("availableQty") is not None else t.get("quantity"), 0.0)
            tdiam = _to_float(t.get("diameter"), 0.0)
            tflute = _to_float(t.get("fluteLength"), 0.0)
            fit_notes: List[str] = []
            if min_diam and tdiam > 0 and tdiam <= min_diam:
                fit_notes.append("fits min hole/feature diameter")
            if req_depth > 0 and tflute >= req_depth:
                fit_notes.append("sufficient flute reach")
            recommended_tools.append(
                {
                    "toolCode": t.get("toolCode") or t.get("name"),
                    "name": t.get("name"),
                    "type": t.get("type"),
                    "diameter_mm": tdiam or None,
                    "fluteLength_mm": tflute or None,
                    "availableQty": qty,
                    "fit_notes": fit_notes,
                }
            )

        return serialize_mongo(
            {
                "status": "ok",
                "query": query,
                "staging_part_found": bool(stg),
                "mes_project_found": bool(mes_project),
                "geometry_summary": geometry,
                "hole_and_bore_summary": hole_summary,
                "material_profile": {
                    "material": effective_material,
                    "family": mat_info.get("material_family"),
                    "mrr_mm3_min": mat_info.get("mrr_mm3_min"),
                },
                "recommended_mrr_machine": mrr_info,
                "dfm_and_cam_warnings": dfm_warnings,
                "mes_machines": machine_checks,
                "crib_tools_sample": recommended_tools[:10],
            }
        )
    except Exception as exc:
        logger.exception("Error in get_cam_setup_and_tooling_advice")
        return {"status": "error", "error": str(exc)}


CAM_ADVISOR_TOOLS = [get_cam_setup_and_tooling_advice]
