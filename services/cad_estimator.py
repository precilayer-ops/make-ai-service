import os
import re
import time
import logging
from typing import Any, Dict, List, Optional, Tuple
from bson import ObjectId
from config import settings
from core.db import db_manager

logger = logging.getLogger("make_ai_service.cad_estimator")

# Engineering library fallbacks when MongoDB cnc_materials / cnc_material_machine_mrrs are unavailable.
# Ordered longest-key-first during matching so e.g. 'stainless' matches before 'steel'.
MATERIAL_FALLBACKS = {
    "stainless": {"density": 7.93, "cost_per_kg": 6.80, "mrr": 1800.0, "fin_mrr": 650.0, "lead": 7, "name": "Stainless Steel 304"},
    "ss 316": {"density": 8.00, "cost_per_kg": 8.20, "mrr": 1600.0, "fin_mrr": 600.0, "lead": 7, "name": "Stainless Steel 316L"},
    "ss 304": {"density": 7.93, "cost_per_kg": 6.80, "mrr": 1800.0, "fin_mrr": 650.0, "lead": 7, "name": "Stainless Steel 304"},
    "titanium": {"density": 4.43, "cost_per_kg": 35.00, "mrr": 1100.0, "fin_mrr": 450.0, "lead": 10, "name": "Titanium Grade 5 (Ti-6Al-4V)"},
    "inconel": {"density": 8.20, "cost_per_kg": 55.00, "mrr": 800.0, "fin_mrr": 350.0, "lead": 12, "name": "Inconel 718 / X750"},
    "al 7075": {"density": 2.81, "cost_per_kg": 11.50, "mrr": 4200.0, "fin_mrr": 1100.0, "lead": 7, "name": "Aluminum 7075-T6"},
    "al 6061": {"density": 2.72, "cost_per_kg": 8.50, "mrr": 5200.0, "fin_mrr": 1050.0, "lead": 7, "name": "Aluminum 6061-T6"},
    "aluminum": {"density": 2.71, "cost_per_kg": 8.50, "mrr": 5200.0, "fin_mrr": 1050.0, "lead": 7, "name": "Aluminum 6061-T6"},
    "steel": {"density": 7.85, "cost_per_kg": 3.50, "mrr": 2600.0, "fin_mrr": 800.0, "lead": 7, "name": "Mild Steel 1018 / A36"},
    "copper": {"density": 8.92, "cost_per_kg": 9.50, "mrr": 3800.0, "fin_mrr": 950.0, "lead": 7, "name": "Copper C110"},
    "brass": {"density": 8.40, "cost_per_kg": 6.20, "mrr": 6000.0, "fin_mrr": 1400.0, "lead": 7, "name": "Brass C360 / C464"},
    "delrin": {"density": 1.41, "cost_per_kg": 7.00, "mrr": 9000.0, "fin_mrr": 2500.0, "lead": 5, "name": "Acetal / Delrin (POM)"},
    "peek": {"density": 1.32, "cost_per_kg": 65.00, "mrr": 5500.0, "fin_mrr": 1500.0, "lead": 10, "name": "PEEK (Victrex 450G)"},
}


def get_cad_db():
    """Return read-only ERP database proxy via centralized DatabaseManager."""
    return db_manager.get_sync_erp_db()


def _normalize_tier(pricing_tier: Any) -> int:
    """Map tier label or number to ERP tier index: 1 (Express), 2 (Standard), or 3 (Economy)."""
    raw = str(pricing_tier or "2").strip().lower()
    if raw in ("1", "express", "rush", "expedited", "fast"):
        return 1
    if raw in ("3", "economy", "slow", "saver"):
        return 3
    return 2


def _pick_tier_number(doc: Dict[str, Any], prefix: str, tier: int = 2, default: float = 0.0) -> float:
    """Pick a numeric cost/lead field from tier 1/2/3 with safe fallback across non-null tiers."""
    order = [tier] + [t for t in (2, 3, 1) if t != tier]
    for t in order:
        val = doc.get(f"{prefix}{t}")
        if val is not None:
            try:
                num = float(val)
                if num > 0:
                    return num
            except (TypeError, ValueError):
                continue
    for t in order:
        val = doc.get(f"{prefix}{t}")
        if val is not None:
            try:
                return float(val)
            except (TypeError, ValueError):
                continue
    return float(default)


def _tokenize(text: str) -> List[str]:
    """Normalize text into lowercase alphanumeric tokens, collapsing hyphens on grades like 6061-T6."""
    raw = (text or "").lower().strip()
    tokens = re.findall(r"[a-z0-9]+", raw)
    # Add short prefix aliases if present
    expanded: List[str] = []
    for tok in tokens:
        if tok == "al":
            expanded.append("aluminum")
        elif tok == "ss":
            expanded.append("stainless")
        expanded.append(tok)
    return list(dict.fromkeys(expanded))


def _parse_step_content(content: str, fallback_name: str) -> Dict[str, Any]:
    """Parse STEP/STP text content to extract bounding box, face count, and topology."""
    name_match = re.search(r"MANIFOLD_SOLID_BREP\s*\(\s*'([^']+)'", content)
    if not name_match:
        name_match = re.search(r"FILE_NAME\s*\(\s*'([^']+)'", content)
    part_name = name_match.group(1) if name_match else os.path.splitext(os.path.basename(fallback_name))[0]

    point_pattern = re.compile(
        r"CARTESIAN_POINT\s*\(\s*'[^']*'\s*,\s*\(\s*([-\d\.eE\+]+)\s*,\s*([-\d\.eE\+]+)\s*,\s*([-\d\.eE\+]+)\s*\)\s*\)"
    )
    points = point_pattern.findall(content)

    xs, ys, zs = [], [], []
    for p in points:
        try:
            xs.append(float(p[0]))
            ys.append(float(p[1]))
            zs.append(float(p[2]))
        except ValueError:
            pass

    if not xs:
        raise ValueError("No 3D Cartesian coordinates could be extracted from the STEP file.")

    dx = round(max(xs) - min(xs), 2)
    dy = round(max(ys) - min(ys), 2)
    dz = round(max(zs) - min(zs), 2)
    bbox_volume_mm3 = round(dx * dy * dz, 2)

    cylinders = len(re.findall(r"CYLINDRICAL_SURFACE", content))
    planes = len(re.findall(r"PLANE\s*\(", content))
    toroids = len(re.findall(r"TOROIDAL_SURFACE", content))
    faces = len(re.findall(r"ADVANCED_FACE", content))

    estimated_volume_mm3 = round(bbox_volume_mm3 * 0.62, 2)
    est_face_area = round(2.0 * (dx * dy + dy * dz + dx * dz), 2)
    inferred_type = "CNC_LATHE" if (cylinders > max(4, planes) and toroids >= 0) else "CNC_MILLING"

    return {
        "part_name": part_name,
        "dx_mm": dx,
        "dy_mm": dy,
        "dz_mm": dz,
        "bbox_volume_mm3": bbox_volume_mm3,
        "part_volume_mm3": estimated_volume_mm3,
        "face_count": faces,
        "total_face_area_mm2": est_face_area,
        "feature_count": max(faces, 1),
        "cylindrical_surfaces": cylinders,
        "planar_surfaces": planes,
        "toroidal_surfaces": toroids,
        "inferred_type": inferred_type,
    }


def parse_step_file(file_path: str) -> Dict[str, Any]:
    """Parse a STEP/STP 3D CAD file from disk via shared `_parse_step_content`."""
    if not os.path.exists(file_path):
        raise FileNotFoundError(f"STEP file not found at: {file_path}")

    with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
        content = f.read()

    return _parse_step_content(content, fallback_name=file_path)


_ESTIMATE_CACHE: Dict[Tuple[Any, ...], Tuple[float, Dict[str, Any]]] = {}
_ESTIMATE_CACHE_TTL_S = 300.0
_ESTIMATE_CACHE_MAX = 64


def _estimate_cache_get(key: Tuple[Any, ...]) -> Optional[Dict[str, Any]]:
    hit = _ESTIMATE_CACHE.get(key)
    if hit and time.monotonic() - hit[0] < _ESTIMATE_CACHE_TTL_S:
        return hit[1]
    return None


def _estimate_cache_put(key: Tuple[Any, ...], value: Dict[str, Any]) -> None:
    if len(_ESTIMATE_CACHE) >= _ESTIMATE_CACHE_MAX:
        _ESTIMATE_CACHE.pop(min(_ESTIMATE_CACHE, key=lambda k: _ESTIMATE_CACHE[k][0]), None)
    _ESTIMATE_CACHE[key] = (time.monotonic(), value)


def analyze_step_via_quaoar(
    step_bytes: bytes,
    filename: str,
    timeout_seconds: float = 150.0,
) -> Optional[Dict[str, Any]]:
    """Submit a STEP/STP payload to Quaoar `/api/v1/process` and poll for B-Rep features if live."""
    base_url = (settings.QUAOAR_URL or "").strip().rstrip("/")
    if not base_url or not step_bytes:
        return None

    try:
        import httpx
    except ImportError:
        return None

    t_start = time.perf_counter()
    try:
        with httpx.Client(timeout=timeout_seconds) as client:
            health = client.get(f"{base_url}/hello", timeout=2.5)
            if health.status_code != 200:
                return None
            t_health = time.perf_counter()

            submit = client.post(
                f"{base_url}/api/v1/process",
                files={"file": (filename, step_bytes, "application/octet-stream")},
                timeout=30.0,
            )
            if submit.status_code != 200:
                return None
            t_submit = time.perf_counter()

            payload = submit.json()
            stg = payload.get("stagingPartResponse")
            polls = 0
            if not stg and payload.get("jobId"):
                job_id = payload["jobId"]
                deadline = time.monotonic() + timeout_seconds
                while time.monotonic() < deadline:
                    polls += 1
                    poll = client.get(f"{base_url}/api/v1/check-status/{job_id}", timeout=5.0)
                    if poll.status_code != 200:
                        break
                    p_data = poll.json()
                    if p_data.get("status") == "completed":
                        stg = (p_data.get("result") or {}).get("stagingPartResponse")
                        break
                    if p_data.get("status") == "failed":
                        break
                    time.sleep(1.0)

            ok = isinstance(stg, dict) and float(stg.get("bboxDx_mm") or 0) > 0
            logger.info(
                f"Quaoar timing for {filename}: health={t_health - t_start:.2f}s "
                f"submit={t_submit - t_health:.2f}s poll={time.perf_counter() - t_submit:.2f}s "
                f"polls={polls} bytes={len(step_bytes)} ok={ok}"
            )
            if ok:
                return stg
    except Exception as e:
        logger.info(f"Quaoar live service skipped/unavailable for {filename} after {time.perf_counter() - t_start:.2f}s: {e}")
    return None


def _extract_staging_geometry(stg: Dict[str, Any], default_name: str) -> Dict[str, Any]:
    """Normalize B-Rep geometry and machining features from a staging_part_datas record."""
    dx = float(stg.get("bboxDx_mm") or 0.0)
    dy = float(stg.get("bboxDy_mm") or 0.0)
    dz = float(stg.get("bboxDz_mm") or 0.0)
    part_vol = float(stg.get("totalVolume_mm3") or 0.0)
    bbox_vol = float(stg.get("bounding_box_volume_mm3") or (dx * dy * dz))
    if part_vol <= 0 and bbox_vol > 0:
        part_vol = round(bbox_vol * 0.65, 2)

    return {
        "part_name": stg.get("name") or default_name,
        "dx_mm": dx,
        "dy_mm": dy,
        "dz_mm": dz,
        "bbox_vol": bbox_vol,
        "part_vol": part_vol,
        "total_face_area": float(stg.get("totalFaceArea") or stg.get("faceAreas") or 0.0),
        "face_count": int(stg.get("numFaces") or 12),
        "feature_count": int(stg.get("no_of_features") or stg.get("numFaces") or 8),
        "min_thickness": float(stg.get("dfm_thicknessAnalysis_minThickness") or 2.5),
        "inaccessible_faces": int(stg.get("dfm_faceAccessibility_numInaccessibleFaces") or 0),
        "inaccessible_edges": int(stg.get("dfm_edgeAccessibility_numInaccessibleEdges") or 0),
        "unrecognized": bool(stg.get("unrecognized")),
        "process_type": stg.get("type") or "CNC_MILLING",
    }


def lookup_material(material_query: str, tier: int = 2) -> Dict[str, Any]:
    """
    Score and resolve material properties from MongoDB `cnc_materials` using multi-token matching,
    falling back to longest-key engineering defaults only if no database match exists.
    """
    clean_query = (material_query or "").strip().lower()
    query_tokens = _tokenize(clean_query)
    try:
        db = get_cad_db()
        docs = list(db["cnc_materials"].find({}, {
            "cnc_material": 1,
            "cnc_grade": 1,
            "cnc_material_desc": 1,
            "cnc_material_density_gms_cm3": 1,
            "cnc_material_per_kg_cost1": 1,
            "cnc_material_per_kg_cost2": 1,
            "cnc_material_per_kg_cost3": 1,
            "cnc_process_lead_time1": 1,
            "cnc_process_lead_time2": 1,
            "cnc_process_lead_time3": 1,
            "cnc_material_review": 1,
        }))

        best_doc = None
        best_score = 0
        for doc in docs:
            mat_name = str(doc.get("cnc_material") or "")
            grade = str(doc.get("cnc_grade") or "")
            desc = str(doc.get("cnc_material_desc") or "")
            combined = f"{mat_name} {grade}".strip().lower()
            doc_tokens = set(_tokenize(f"{combined} {desc}"))

            score = 0
            if clean_query and (clean_query == combined or clean_query == grade.lower().strip()):
                score += 60
            elif clean_query and clean_query in combined:
                score += 25

            matched_tokens = sum(1 for t in query_tokens if t in doc_tokens)
            if matched_tokens == 0:
                continue
            score += matched_tokens * 12
            if matched_tokens == len(query_tokens):
                score += 15
            if "any/other" in grade.lower():
                score -= 20
            if _pick_tier_number(doc, "cnc_material_per_kg_cost", tier=tier, default=0.0) > 0:
                score += 4

            if score > best_score:
                best_score = score
                best_doc = doc

        if best_doc and best_score >= 12:
            density = float(best_doc.get("cnc_material_density_gms_cm3") or 2.71)
            cost_kg = _pick_tier_number(best_doc, "cnc_material_per_kg_cost", tier=tier, default=600.0)
            lead_days = int(_pick_tier_number(best_doc, "cnc_process_lead_time", tier=tier, default=7))
            name = f"{best_doc.get('cnc_material') or ''} {best_doc.get('cnc_grade') or ''}".strip()
            family_lower = str(best_doc.get("cnc_material") or "").lower()
            mrr_hint = 5200.0 if "aluminum" in family_lower else (2600.0 if "steel" in family_lower else 3000.0)
            return {
                "material_id": best_doc.get("_id"),
                "material_family": best_doc.get("cnc_material") or "",
                "name": name,
                "density_g_cm3": density,
                "cost_per_kg": cost_kg,
                "lead_time_days": lead_days,
                "review_required": bool(best_doc.get("cnc_material_review")),
                "mrr_mm3_min": mrr_hint,
                "source": "erp_database",
            }
    except Exception as e:
        logger.warning(f"Error querying cnc_materials: {e}")

    for k in sorted(MATERIAL_FALLBACKS.keys(), key=len, reverse=True):
        if k in clean_query:
            v = MATERIAL_FALLBACKS[k]
            return {
                "material_id": None,
                "material_family": v["name"].split()[0],
                "name": v["name"],
                "density_g_cm3": v["density"],
                "cost_per_kg": v["cost_per_kg"],
                "lead_time_days": v["lead"],
                "review_required": False,
                "mrr_mm3_min": v["mrr"],
                "fin_mrr_mm3_min": v["fin_mrr"],
                "source": "engineering_library",
            }

    return {
        "material_id": None,
        "material_family": "Aluminum",
        "name": "Aluminum 6061-T6 (Default)",
        "density_g_cm3": 2.71,
        "cost_per_kg": 8.50,
        "lead_time_days": 7,
        "review_required": False,
        "mrr_mm3_min": 5200.0,
        "fin_mrr_mm3_min": 1050.0,
        "source": "default_fallback",
    }


def lookup_machine_and_mrr(
    machine_type: str = "CNC_MILLING",
    material_id: Optional[Any] = None,
    material_family: Optional[str] = None,
    tier: int = 2,
) -> Dict[str, Any]:
    """
    Retrieve machine rates, envelope limits, and live roughing/finishing MRR from
    `cnc_machines` and `cnc_material_machine_mrrs`.
    """
    normalized_type = "CNC_LATHE" if "LATHE" in (machine_type or "").upper() else "CNC_MILLING"
    result: Dict[str, Any] = {
        "machine_code": normalized_type,
        "machine_type": "CNC Turning Lathe" if normalized_type == "CNC_LATHE" else "CNC 3-Axis Mill",
        "hourly_rate": 120.0,
        "setup_cost": 10.0,
        "min_setup_cost": 10.0,
        "setup_feature_cost": 5.0,
        "programming_cost": 50.0,
        "min_program_cost": 50.0,
        "program_feature_cost": 3.0,
        "per_thread_cost": 5.0,
        "roughing_mrr_mm3_min": 4200.0 if normalized_type == "CNC_LATHE" else 5200.0,
        "finishing_mrr_mm3_min": 850.0 if normalized_type == "CNC_LATHE" else 1050.0,
        "max_length_mm": 600.0,
        "max_width_mm": 300.0,
        "max_height_mm": 500.0,
        "max_diameter_mm": 200.0 if normalized_type == "CNC_LATHE" else 300.0,
        "max_weight_kg": 15.0,
        "source": "engineering_default",
        "mrr_source": "engineering_default",
    }

    try:
        db = get_cad_db()
        mac = db["cnc_machines"].find_one({"cnc_machine": normalized_type})
        if not mac and normalized_type != "CNC_MILLING":
            mac = db["cnc_machines"].find_one({"cnc_machine": "CNC_MILLING"})
        if mac:
            result.update({
                "hourly_rate": _pick_tier_number(mac, "cnc_per_hr_cost", tier=tier, default=120.0),
                "min_setup_cost": _pick_tier_number(mac, "cnc_min_set_up_cost", tier=tier, default=10.0),
                "setup_cost": _pick_tier_number(mac, "cnc_min_set_up_cost", tier=tier, default=10.0),
                "setup_feature_cost": _pick_tier_number(mac, "cnc_set_up_feature_cost", tier=tier, default=5.0),
                "min_program_cost": _pick_tier_number(mac, "cnc_min_program_cost", tier=tier, default=50.0),
                "programming_cost": _pick_tier_number(mac, "cnc_min_program_cost", tier=tier, default=50.0),
                "program_feature_cost": _pick_tier_number(mac, "cnc_program_feature_cost", tier=tier, default=3.0),
                "per_thread_cost": _pick_tier_number(mac, "cnc_per_thread_cost", tier=tier, default=5.0),
                "max_length_mm": float(mac.get("cnc_max_platform_length_mm") or 600.0),
                "max_width_mm": float(mac.get("cnc_max_platform_width_mm") or 300.0),
                "max_height_mm": float(mac.get("cnc_max_platform_height_mm") or 500.0),
                "max_diameter_mm": float(mac.get("cnc_max_paltform_diameter_mm") or 200.0),
                "max_weight_kg": float(mac.get("cnc_single_part_max_wt_kg") or 15.0),
                "source": "erp_database",
            })

            mrr_doc = None
            if material_id is not None:
                mrr_doc = db["cnc_material_machine_mrrs"].find_one({
                    "machineId": mac["_id"],
                    "materialId": material_id,
                })
            if (not mrr_doc or float(mrr_doc.get("cnc_roughing_MRR_mm3_per_min") or 0) <= 0) and material_family:
                sib_ids = [
                    m["_id"]
                    for m in db["cnc_materials"].find(
                        {"cnc_material": {"$regex": f"^{re.escape(material_family.strip())}", "$options": "i"}},
                        {"_id": 1},
                    ).limit(10)
                ]
                if sib_ids:
                    mrr_doc = db["cnc_material_machine_mrrs"].find_one({
                        "machineId": mac["_id"],
                        "materialId": {"$in": sib_ids},
                        "cnc_roughing_MRR_mm3_per_min": {"$gt": 0},
                    })

            if mrr_doc and float(mrr_doc.get("cnc_roughing_MRR_mm3_per_min") or 0) > 0:
                result["roughing_mrr_mm3_min"] = float(mrr_doc["cnc_roughing_MRR_mm3_per_min"])
                fin_val = float(mrr_doc.get("cnc_finishing_MRR_mm3_per_min") or 0)
                if fin_val > 0:
                    result["finishing_mrr_mm3_min"] = fin_val
                result["mrr_source"] = "erp_cnc_material_machine_mrrs"
    except Exception as e:
        logger.warning(f"Error querying cnc_machines / cnc_material_machine_mrrs: {e}")

    return result


def lookup_machine_rates() -> Dict[str, Any]:
    """Backwards-compatible helper returning default CNC Milling machine rates."""
    return lookup_machine_and_mrr("CNC_MILLING", tier=2)


def lookup_surface_finish(surface_finish: str, tier: int = 2) -> Dict[str, Any]:
    """Resolve per-kg cost, minimum lot charge, and lead time from `cnc_surface_finishes`."""
    clean = (surface_finish or "").strip().lower()
    if not clean or any(k in clean for k in ("as-machined", "as machined", "ra 3.2", "none")):
        return {
            "name": surface_finish or "As-Machined (Ra 3.2 um)",
            "per_kg_cost": 0.0,
            "min_cost": 0.0,
            "lead_time_days": 0,
            "review_required": False,
            "source": "as_machined_none",
        }

    q_tokens = _tokenize(clean)
    try:
        db = get_cad_db()
        best_doc = None
        best_score = 0
        for doc in db["cnc_surface_finishes"].find({}):
            name = str(doc.get("cnc_surface_finish") or "")
            desc = str(doc.get("cnc_sf_desc") or "")
            doc_tokens = set(_tokenize(f"{name} {desc}"))
            score = sum(10 for t in q_tokens if t in doc_tokens)
            if clean in name.lower():
                score += 25
            if score > best_score:
                best_score = score
                best_doc = doc

        if best_doc and best_score >= 10:
            return {
                "name": best_doc.get("cnc_surface_finish") or surface_finish,
                "per_kg_cost": _pick_tier_number(best_doc, "cnc_sf_per_kg_cost", tier=tier, default=0.0),
                "min_cost": _pick_tier_number(best_doc, "cnc_sf_min_cost", tier=tier, default=0.0),
                "lead_time_days": int(_pick_tier_number(best_doc, "cnc_sf_lead_time", tier=tier, default=0)),
                "review_required": bool(best_doc.get("cnc_sf_review")),
                "source": "erp_cnc_surface_finishes",
            }
    except Exception as e:
        logger.warning(f"Error querying cnc_surface_finishes: {e}")

    return {
        "name": surface_finish,
        "per_kg_cost": 6.0 if "anodiz" in clean or "nickel" in clean or "plate" in clean else 4.0,
        "min_cost": 60.0,
        "lead_time_days": 5,
        "review_required": False,
        "source": "engineering_fallback",
    }


def lookup_tolerance(tolerance_spec: str) -> Dict[str, Any]:
    """Resolve machining tolerance surcharge percentage from `cnc_tolerances`."""
    clean = (tolerance_spec or "").strip().lower()
    q_tokens = _tokenize(clean)
    try:
        db = get_cad_db()
        best_doc = None
        best_score = 0
        for doc in db["cnc_tolerances"].find({}):
            name = str(doc.get("cnc_tolerance") or "")
            doc_tokens = set(_tokenize(name))
            score = sum(10 for t in q_tokens if t in doc_tokens)
            if clean and clean == name.lower().strip():
                score += 40
            if score > best_score:
                best_score = score
                best_doc = doc

        if best_doc and best_score >= 10:
            return {
                "name": str(best_doc.get("cnc_tolerance") or "").strip(),
                "factor_percent": float(best_doc.get("cnc_tol_per_instance_pc_factor") or 0.0),
                "requires_2d_drawing": bool(best_doc.get("cnc_tol_2D_dwg_required")),
                "source": "erp_cnc_tolerances",
            }
    except Exception as e:
        logger.warning(f"Error querying cnc_tolerances: {e}")

    is_fine = any(k in clean for k in ("fine", "0.01", "0.005", "tight"))
    return {
        "name": tolerance_spec or "Medium - ISO2768",
        "factor_percent": 15.0 if is_fine else 1.0,
        "requires_2d_drawing": is_fine,
        "source": "engineering_fallback",
    }


def _compute_tier_pricing(
    *,
    batch_qty: int,
    raw_billet_weight_kg: float,
    finished_weight_kg: float,
    roughing_time_mins: float,
    finishing_time_mins: float,
    fixture_handling_mins: float,
    mat_info: Dict[str, Any],
    rates: Dict[str, Any],
    finish_info: Dict[str, Any],
    tol_info: Dict[str, Any],
    feature_count: int,
    thread_count: int,
    margin_percent: float,
) -> Dict[str, Any]:
    """Compute per-unit and batch pricing aligned with workshop CNC formulas."""
    total_cycle_mins = round(roughing_time_mins + finishing_time_mins + fixture_handling_mins, 2)
    hourly_rate = rates["hourly_rate"]
    tol_mult = 1.0 + (tol_info["factor_percent"] / 100.0)

    machining_cost_per_unit = round((total_cycle_mins / 60.0) * hourly_rate * tol_mult, 2)
    tool_wear_cost = round(machining_cost_per_unit * 0.08, 2)
    material_cost_per_unit = round(raw_billet_weight_kg * mat_info["cost_per_kg"], 2)
    threading_cost_per_unit = round(max(0, thread_count) * rates["per_thread_cost"], 2)
    finish_weight_cost = round(finished_weight_kg * finish_info["per_kg_cost"], 2)

    setup_total = round(rates["min_setup_cost"] + (feature_count * rates["setup_feature_cost"]), 2)
    program_total = round(rates["min_program_cost"] + (feature_count * rates["program_feature_cost"]), 2)
    amortized_shared = round((setup_total + program_total + finish_info["min_cost"]) / batch_qty, 2)
    surface_cost_per_unit = round(finish_weight_cost + (finish_info["min_cost"] / batch_qty), 2)

    base_cost_per_unit = round(
        material_cost_per_unit
        + machining_cost_per_unit
        + tool_wear_cost
        + threading_cost_per_unit
        + round((setup_total + program_total) / batch_qty, 2)
        + surface_cost_per_unit,
        2,
    )
    quoted_unit_price = round(base_cost_per_unit * (1.0 + margin_percent / 100.0), 2)
    total_order_price = round(quoted_unit_price * batch_qty, 2)

    return {
        "total_cycle_time_mins": total_cycle_mins,
        "material_cost_per_unit": material_cost_per_unit,
        "machining_cost_per_unit": machining_cost_per_unit,
        "tool_wear_cost": tool_wear_cost,
        "threading_cost_per_unit": threading_cost_per_unit,
        "setup_total": setup_total,
        "program_total": program_total,
        "amortized_setup_program_per_unit": round((setup_total + program_total) / batch_qty, 2),
        "surface_finish_per_unit": surface_cost_per_unit,
        "amortized_lot_and_setup_total": amortized_shared,
        "base_manufacturing_cost": base_cost_per_unit,
        "quoted_unit_price": quoted_unit_price,
        "total_order_price": total_order_price,
        "lead_time_days": int(mat_info.get("lead_time_days", 7) + finish_info.get("lead_time_days", 0)),
    }


def _find_local_step_path(raw_name: str, clean_name: str, base_no_ext: str) -> Optional[str]:
    """Locate an uploaded STEP/STP file on local disk directories if present."""
    upload_dirs = [
        os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "uploads"),
        r"D:\8xParts_NDCS_Files\Projects\make-ai-service\uploads",
        r"D:\8xParts_NDCS_Files\Projects\8xp_ndcs_make_backend\public\uploads",
    ]
    for u_dir in upload_dirs:
        if not os.path.exists(u_dir):
            continue
        for f in os.listdir(u_dir):
            if (
                f == raw_name
                or f == clean_name
                or f.endswith(f"_{clean_name}")
                or (base_no_ext.lower() in f.lower() and f.lower().endswith((".stp", ".step")))
            ):
                return os.path.join(u_dir, f)
    return None


def estimate_cad_part_cost(
    step_filename_or_path: str,
    material: str = "Aluminum 6061-T6",
    quantity: int = 10,
    surface_finish: str = "As-Machined (Ra 3.2 um)",
    margin_percent: float = 25.0,
    tolerance: str = "Medium - ISO2768",
    thread_count: int = 0,
    pricing_tier: str = "standard",
    hole_count: int = 0,
) -> Dict[str, Any]:
    """
    Analyze a 3D CAD STEP file and generate an exact workshop-aligned manufacturing cost estimate,
    live MRR cycle time, DFM envelope checks, and quantity break pricing.

    Args:
        step_filename_or_path: Uploaded filename, S3 key/URI, or local path of the .step/.stp file.
        material: Workpiece material/grade (e.g. 'Aluminum 6061-T6', 'Stainless Steel 304', 'Copper C110').
        quantity: Production batch quantity (e.g. 1, 10, 50, 100, 500 pcs).
        surface_finish: Finishing process (e.g. 'As-Machined', 'Anodized Type III (Hardcoat)', 'Nickel Plating').
        margin_percent: Targeted gross margin percentage (default 25%).
        tolerance: Tolerance class (e.g. 'Medium - ISO2768', 'Fine - ISO2768', 'ASME Y14.5M').
        thread_count: Number of tapped/threaded holes specified on the 2D drawing.
        pricing_tier: 'standard' (default), 'express' (rush), or 'economy'.
        hole_count: Number of drilled holes (including tapped ones) from the drawing; adds hole machining time.

    Returns:
        Full engineering breakdown with B-Rep provenance, live MRR times, unit/batch pricing,
        quantity breaks, lead time estimate, machine envelope checks, and DFM warnings.
    """
    try:
        raw_name = os.path.basename(step_filename_or_path.split("?")[0])
        clean_name = re.sub(r"^[a-f0-9]{8,}_", "", raw_name)
        base_no_ext = os.path.splitext(clean_name)[0]

        _t0 = time.perf_counter()
        cache_key = (
            settings.INSTANCE_NAME, (step_filename_or_path or "").strip(), material, quantity, surface_finish,
            margin_percent, tolerance, thread_count, pricing_tier, hole_count,
        )
        cached = _estimate_cache_get(cache_key)
        if cached is not None:
            logger.info(f"CAD estimate cache hit for {clean_name}")
            return cached

        db = get_cad_db()
        data_source = "Parsed"
        part_name = clean_name
        dx = dy = dz = part_vol = bbox_vol = total_face_area = 0.0
        face_count = 10
        feature_count = 8
        min_thickness = 2.5
        inaccessible_faces = 0
        unrecognized = False
        process_type = "CNC_MILLING"
        found_data = False
        volume_method = "quaoar_exact_brep"
        thickness_method = "quaoar_dfm_analysis"
        quote_s3_loc: Optional[Tuple[str, str]] = None

        # PRIORITY 1: Targeted query in quotes collection linked to staging_part_datas
        try:
            name_pattern = f"^{re.escape(base_no_ext)}(\\.|$)"
            quote_query = {
                "partsData": {
                    "$elemMatch": {
                        "$or": [
                            {"selectedFile.originalname": {"$regex": name_pattern, "$options": "i"}},
                            {"s3QrFileUrl.originalname": {"$regex": name_pattern, "$options": "i"}},
                        ]
                    }
                }
            }
            for q in db["quotes"].find(quote_query, {"partsData": 1}).sort("_id", -1).limit(5):
                for p in q.get("partsData", []):
                    sf = p.get("selectedFile") or {}
                    s3q = p.get("s3QrFileUrl") or {}
                    orig = (sf.get("originalname") or s3q.get("originalname") or "").lower()
                    if clean_name.lower() == orig or base_no_ext.lower() == orig.split(".")[0]:
                        if sf.get("bucket") and sf.get("key") and quote_s3_loc is None:
                            quote_s3_loc = (sf.get("bucket"), sf.get("key"))
                        if p.get("XDimensionValue", 0) > 0 or p.get("partVolume", 0) > 0:
                            dx = float(p.get("XDimensionValue") or 0.0)
                            dy = float(p.get("YDimensionValue") or 0.0)
                            dz = float(p.get("ZDimensionValue") or 0.0)
                            part_vol = float(p.get("partVolume") or 0.0)
                            if 0 < part_vol < 1000:
                                part_vol = round(part_vol * 1000.0, 2)
                            bbox_vol = round(dx * dy * dz, 2) if (dx * dy * dz) > 0 else part_vol
                            data_source = "Quaoar CAD Engine (Database Line Item)"
                            found_data = True

                            stg_id = p.get("stagingPartsDataId")
                            if stg_id:
                                stg = db["staging_part_datas"].find_one({"_id": ObjectId(stg_id)})
                                if stg:
                                    norm = _extract_staging_geometry(stg, default_name=clean_name)
                                    dx, dy, dz = norm["dx_mm"] or dx, norm["dy_mm"] or dy, norm["dz_mm"] or dz
                                    part_vol = norm["part_vol"] or part_vol
                                    bbox_vol = norm["bbox_vol"] or bbox_vol
                                    total_face_area = norm["total_face_area"]
                                    face_count = norm["face_count"]
                                    feature_count = norm["feature_count"]
                                    min_thickness = norm["min_thickness"]
                                    inaccessible_faces = norm["inaccessible_faces"]
                                    unrecognized = norm["unrecognized"]
                                    process_type = norm["process_type"]
                            break
                if found_data:
                    break
        except Exception as e:
            logger.warning(f"Error querying quotes for CAD part {clean_name}: {e}")

        # PRIORITY 2: Check staging_part_datas directly (handles '-', '_', spaces, and timestamp prefixes)
        if not found_data:
            try:
                tokens = [re.escape(t) for t in re.split(r"[-_.\s]+", base_no_ext.strip()) if t]
                flex_pattern = r"[-_.\s]*".join(tokens) if tokens else re.escape(base_no_ext)
                stg_cursor = (
                    db["staging_part_datas"]
                    .find(
                        {
                            "$or": [
                                {"file": {"$regex": flex_pattern, "$options": "i"}},
                                {"name": {"$regex": flex_pattern, "$options": "i"}},
                                {"refId_version_filename": {"$regex": flex_pattern, "$options": "i"}},
                            ]
                        }
                    )
                    .sort("_id", -1)
                    .limit(1)
                )
                stg = next(stg_cursor, None)
                if stg and (stg.get("bboxDx_mm") or 0) > 0:
                    norm = _extract_staging_geometry(stg, default_name=clean_name)
                    dx, dy, dz = norm["dx_mm"], norm["dy_mm"], norm["dz_mm"]
                    part_vol, bbox_vol = norm["part_vol"], norm["bbox_vol"]
                    total_face_area = norm["total_face_area"]
                    face_count, feature_count = norm["face_count"], norm["feature_count"]
                    min_thickness = norm["min_thickness"]
                    inaccessible_faces = norm["inaccessible_faces"]
                    unrecognized = norm["unrecognized"]
                    process_type = norm["process_type"]
                    data_source = "Quaoar CAD Staging Analysis"
                    found_data = True
            except Exception as e:
                logger.warning(f"Error querying staging_part_datas for CAD part {clean_name}: {e}")

        # Fetch raw STEP bytes from S3 or local disk for Priorities 3 & 4
        step_bytes: Optional[bytes] = None
        step_origin = "s3"
        _t_geo = time.perf_counter()
        if not found_data:
            try:
                from services.s3_storage import download_bytes, find_latest_ai_upload_key, is_s3_configured

                if is_s3_configured():
                    s3_bucket = None
                    s3_key = None
                    raw_stripped = (step_filename_or_path or "").strip()
                    if raw_stripped.startswith("s3://"):
                        without_scheme = raw_stripped[5:]
                        if "/" in without_scheme:
                            s3_bucket, s3_key = without_scheme.split("/", 1)
                    elif raw_stripped.startswith("ai_uploads/"):
                        s3_bucket = settings.S3_QUOTATION_BUCKET
                        s3_key = raw_stripped.split("?")[0]
                    else:
                        found_s3 = find_latest_ai_upload_key(clean_name)
                        if found_s3:
                            s3_bucket, s3_key = found_s3
                        elif quote_s3_loc:
                            s3_bucket, s3_key = quote_s3_loc
                    if s3_bucket and s3_key:
                        step_bytes = download_bytes(s3_key, bucket=s3_bucket)
            except Exception as e:
                logger.warning(f"Error downloading STEP bytes from S3 for {clean_name}: {e}")

        if not found_data and step_bytes is None:
            resolved_path = _find_local_step_path(raw_name, clean_name, base_no_ext)
            if resolved_path and os.path.exists(resolved_path):
                with open(resolved_path, "rb") as f:
                    step_bytes = f.read()
                step_origin = "local"

        _t_fetch = time.perf_counter()
        # PRIORITY 3: Call live Quaoar microservice if online for exact B-Rep analysis
        if not found_data and step_bytes is not None:
            quaoar_stg = analyze_step_via_quaoar(step_bytes, clean_name)
            if quaoar_stg:
                norm = _extract_staging_geometry(quaoar_stg, default_name=clean_name)
                part_name = norm["part_name"]
                dx, dy, dz = norm["dx_mm"], norm["dy_mm"], norm["dz_mm"]
                part_vol, bbox_vol = norm["part_vol"], norm["bbox_vol"]
                total_face_area = norm["total_face_area"]
                face_count, feature_count = norm["face_count"], norm["feature_count"]
                min_thickness = norm["min_thickness"]
                inaccessible_faces = norm["inaccessible_faces"]
                unrecognized = norm["unrecognized"]
                process_type = norm["process_type"]
                data_source = "Quaoar CAD Microservice (Live B-Rep)"
                volume_method = "quaoar_exact_brep"
                thickness_method = "quaoar_dfm_analysis"
                found_data = True

        _t_quaoar = time.perf_counter()
        # PRIORITY 4: Fallback to local Cartesian B-Rep heuristic parser
        if not found_data and step_bytes is not None:
            try:
                parsed = _parse_step_content(step_bytes.decode("utf-8", errors="ignore"), fallback_name=clean_name)
                part_name = parsed["part_name"]
                dx, dy, dz = parsed["dx_mm"], parsed["dy_mm"], parsed["dz_mm"]
                bbox_vol, part_vol = parsed["bbox_volume_mm3"], parsed["part_volume_mm3"]
                total_face_area = parsed["total_face_area_mm2"]
                face_count = parsed["face_count"]
                feature_count = parsed["feature_count"]
                min_thickness = round(min(dx, dy, dz) * 0.15, 2)
                inaccessible_faces = 0
                process_type = parsed["inferred_type"]
                data_source = "AWS S3 STEP B-Rep Cartesian Parser" if step_origin == "s3" else "STEP B-Rep Cartesian Parser (Local Disk)"
                volume_method = "geometric_heuristic_62pct"
                thickness_method = "heuristic_15pct_min_axis"
                found_data = True
            except Exception as e:
                logger.warning(f"Error parsing STEP file for {clean_name}: {e}")

        if not found_data or dx <= 0 or dy <= 0 or dz <= 0:
            return {
                "error": f"Could not determine 3D dimensions for '{clean_name}'. Please verify the STEP file is uploaded or analyzed by Quaoar.",
                "part_name": clean_name,
                "instance": settings.INSTANCE_NAME,
            }

        tier = _normalize_tier(pricing_tier)
        batch_qty = max(1, int(quantity))

        # 1. Raw stock billet calculation (+3 mm facing allowance per axis)
        stock_dx = round(dx + 3.0, 1)
        stock_dy = round(dy + 3.0, 1)
        stock_dz = round(dz + 3.0, 1)
        stock_volume_mm3 = round(stock_dx * stock_dy * stock_dz, 2)
        stock_volume_cm3 = round(stock_volume_mm3 / 1000.0, 3)

        # 2. Live Master Lookups (material, machine + MRR, surface finish, tolerance)
        mat_info = lookup_material(material, tier=tier)
        rates = lookup_machine_and_mrr(
            machine_type=process_type,
            material_id=mat_info.get("material_id"),
            material_family=mat_info.get("material_family"),
            tier=tier,
        )
        finish_info = lookup_surface_finish(surface_finish, tier=tier)
        tol_info = lookup_tolerance(tolerance)

        density = mat_info["density_g_cm3"]
        raw_billet_weight_kg = round((stock_volume_cm3 * density) / 1000.0, 4)
        finished_part_weight_kg = round((part_vol * density) / 1_000_000.0, 4)

        # 3. Workshop Machining Cycle Time via live MRR (roughing + finishing)
        roughing_mrr = max(1.0, float(rates.get("roughing_mrr_mm3_min") or mat_info["mrr_mm3_min"]))
        finishing_mrr = max(1.0, float(rates.get("finishing_mrr_mm3_min") or mat_info.get("fin_mrr_mm3_min", 1050.0)))

        # Matches commanController.js: roughingVolume = (bboxVol * 1.1) - partVol
        roughing_volume_mm3 = max(0.0, round((bbox_vol * 1.1) - part_vol, 2)) if bbox_vol > 0 else max(0.0, stock_volume_mm3 - part_vol)
        roughing_time_mins = round(roughing_volume_mm3 / roughing_mrr, 2)

        finishing_volume_mm3 = round(total_face_area * 0.5, 2) if total_face_area > 0 else 0.0
        if finishing_volume_mm3 > 0:
            finishing_time_mins = round(finishing_volume_mm3 / finishing_mrr, 2)
        else:
            finishing_time_mins = round(face_count * 0.35, 2)
        fixture_handling_time_mins = 1.5
        # Ancillary time (PLACEHOLDER constants in config.py): holes, tool changes, extra setups.
        total_holes = max(int(hole_count or 0), int(thread_count or 0))
        tool_changes = 3 + (1 if total_holes else 0) + (1 if thread_count else 0)  # face/rough/finish (+drill, +tap)
        hole_time_mins = round(total_holes * settings.EST_HOLE_MIN, 2)
        tool_change_time_mins = round(tool_changes * settings.EST_TOOL_CHANGE_SEC / 60.0, 2)
        extra_setups = 1 if inaccessible_faces > 0 else 0
        extra_setup_time_mins = round(extra_setups * settings.EST_SETUP_FLIP_MIN, 2)
        ancillary_mins = round(hole_time_mins + tool_change_time_mins + extra_setup_time_mins, 2)

        pricing = _compute_tier_pricing(
            batch_qty=batch_qty,
            raw_billet_weight_kg=raw_billet_weight_kg,
            finished_weight_kg=finished_part_weight_kg,
            roughing_time_mins=roughing_time_mins,
            finishing_time_mins=finishing_time_mins,
            fixture_handling_mins=fixture_handling_time_mins + ancillary_mins,
            mat_info=mat_info,
            rates=rates,
            finish_info=finish_info,
            tol_info=tol_info,
            feature_count=feature_count,
            thread_count=thread_count,
            margin_percent=margin_percent,
        )

        # Quantity break matrix across standard production tiers
        qty_breaks = []
        for q_break in sorted(set([1, 10, 50, 100, batch_qty])):
            qb = _compute_tier_pricing(
                batch_qty=q_break,
                raw_billet_weight_kg=raw_billet_weight_kg,
                finished_weight_kg=finished_part_weight_kg,
                roughing_time_mins=roughing_time_mins,
                finishing_time_mins=finishing_time_mins,
                fixture_handling_mins=fixture_handling_time_mins + ancillary_mins,
                mat_info=mat_info,
                rates=rates,
                finish_info=finish_info,
                tol_info=tol_info,
                feature_count=feature_count,
                thread_count=thread_count,
                margin_percent=margin_percent,
            )
            qty_breaks.append({
                "quantity": q_break,
                "unit_price": qb["quoted_unit_price"],
                "total_price": qb["total_order_price"],
            })

        # 4. Machine envelope & DFM Advisory
        sorted_part_dims = sorted([dx, dy, dz], reverse=True)
        sorted_machine_dims = sorted(
            [rates["max_length_mm"], rates["max_width_mm"], rates["max_height_mm"]],
            reverse=True,
        )
        fits_envelope = all(p_d <= m_d for p_d, m_d in zip(sorted_part_dims, sorted_machine_dims))
        fits_weight = raw_billet_weight_kg <= rates["max_weight_kg"]

        dfm_notes: List[str] = []
        low_confidence = volume_method == "geometric_heuristic_62pct"
        if low_confidence:
            dfm_notes.append(
                "⚠️ Low Dimension Confidence: Quaoar B-Rep geometry service was unavailable or timed out; "
                "dimensions below come from raw STEP Cartesian point bounds and may be inaccurate for assemblies "
                "or offset coordinate origins. Verify dimensions against the 2D drawing."
            )
        if not fits_envelope or not fits_weight:
            dfm_notes.append(
                f"⚠️ Machine envelope alert: Part ({dx}×{dy}×{dz} mm, {raw_billet_weight_kg} kg) exceeds "
                f"{rates['machine_type']} max workbox ({rates['max_length_mm']}×{rates['max_width_mm']}×{rates['max_height_mm']} mm, "
                f"{rates['max_weight_kg']} kg). Requires engineering review."
            )
        else:
            dfm_notes.append(f"✓ Machine envelope: Fits {rates['machine_type']} work envelope cleanly.")

        if low_confidence:
            dfm_notes.append(
                f"⚠️ Wall thickness NOT measured: {min_thickness} mm is a placeholder (15% of the smallest dimension), not a B-Rep result."
            )
            dfm_notes.append(
                "⚠️ Accessibility / setups NOT analysed: this fallback cannot detect hidden faces, bosses or flips; confirm the setup count manually."
            )
        elif min_thickness < 1.2:
            dfm_notes.append(f"⚠️ Thin wall warning: Detected thickness {min_thickness} mm (< 1.2 mm). Lower feed rates required to avoid chatter.")
        else:
            dfm_notes.append(f"✓ Wall thickness: Minimum detected wall is {min_thickness} mm, suitable for standard CNC machining.")

        if not low_confidence:
            if inaccessible_faces > 0:
                dfm_notes.append(f"⚠️ Multi-setup / 5-Axis advisory: {inaccessible_faces} faces require additional fixture flips or 4/5-axis indexing.")
            else:
                dfm_notes.append("✓ Clamping & Orientations: Accessible via standard vise workholding.")

        ratio = round(max(dx, dy, dz) / max(0.1, min(dx, dy, dz)), 1)
        if ratio > 6.0:
            dfm_notes.append(f"⚠️ High Aspect Ratio ({ratio}:1): Recommend stress-relieved billet stock to reduce distortion.")

        if unrecognized or tol_info["requires_2d_drawing"] or mat_info["review_required"] or finish_info["review_required"]:
            dfm_notes.append("⚠️ Engineering review gate triggered (tight 2D tolerance/unrecognized feature/special finish or alloy).")

        from services.analytics_tools import get_org_currency
        curr = get_org_currency()
        result = {
            "part_name": part_name,
            "dimensions_mm": {"dx": dx, "dy": dy, "dz": dz},
            "dimensions_inches": {
                "dx": round(dx / 25.4, 2),
                "dy": round(dy / 25.4, 2),
                "dz": round(dz / 25.4, 2),
            },
            "volume_mm3": round(part_vol, 2),
            "volume_in3": round(part_vol / 16387.064, 2),
            "data_source": data_source,
            "geometry_confidence": "low" if low_confidence else "high",
            "estimated_fields": (
                ["volume_mm3", "finished_weight_kg", "roughing_time", "finishing_time", "min_wall_thickness_mm", "inaccessible_faces"]
                if low_confidence else []
            ),
            "volume_calculation_method": volume_method,
            "wall_thickness_method": thickness_method,
            "stock_billet_mm": {"dx": stock_dx, "dy": stock_dy, "dz": stock_dz},
            "stock_weight_kg": raw_billet_weight_kg,
            "finished_weight_kg": finished_part_weight_kg,
            "material": mat_info["name"],
            "material_source": mat_info["source"],
            "machine_type": rates["machine_type"],
            "mrr_source": rates["mrr_source"],
            "pricing_tier": {1: "express", 2: "standard", 3: "economy"}[tier],
            "estimated_lead_time_days": pricing["lead_time_days"],
            "quantity": batch_qty,
            "cycle_time_breakdown_mins": {
                "roughing": roughing_time_mins,
                "finishing": finishing_time_mins,
                "part_handling": fixture_handling_time_mins,
                "holes": hole_time_mins,
                "tool_changes": tool_change_time_mins,
                "extra_setups": extra_setup_time_mins,
                "total_cycle_time": pricing["total_cycle_time_mins"],
            },
            "time_model_placeholders": {
                "note": "PLACEHOLDER shop figures, not measured: replace with real values (EST_* settings).",
                "minutes_per_hole": settings.EST_HOLE_MIN,
                "tool_change_seconds": settings.EST_TOOL_CHANGE_SEC,
                "minutes_per_extra_setup": settings.EST_SETUP_FLIP_MIN,
                "holes_counted": total_holes,
                "tool_changes_assumed": tool_changes,
                "extra_setups_assumed": extra_setups,
            },
            "cost_breakdown_per_unit": {
                "raw_material": pricing["material_cost_per_unit"],
                "cnc_machining": pricing["machining_cost_per_unit"],
                "tool_wear": pricing["tool_wear_cost"],
                "threading": pricing["threading_cost_per_unit"],
                "setup_and_programming_amortized": pricing["amortized_setup_program_per_unit"],
                "surface_finish": pricing["surface_finish_per_unit"],
                "base_manufacturing_cost": pricing["base_manufacturing_cost"],
            },
            "workshop_drivers": {
                "feature_count": feature_count,
                "face_count": face_count,
                "total_face_area_mm2": round(total_face_area, 2),
                "roughing_volume_mm3": roughing_volume_mm3,
                "finishing_volume_mm3": finishing_volume_mm3,
                "roughing_mrr_mm3_min": roughing_mrr,
                "finishing_mrr_mm3_min": finishing_mrr,
                "machine_hourly_rate": rates["hourly_rate"],
                "tolerance_class": tol_info["name"],
                "tolerance_factor_percent": tol_info["factor_percent"],
                "inaccessible_faces": inaccessible_faces,
                "min_wall_thickness_mm": min_thickness,
                "fits_machine_envelope": fits_envelope and fits_weight,
            },
            "quantity_breaks": qty_breaks,
            "target_margin_percent": margin_percent,
            "quoted_unit_price": pricing["quoted_unit_price"],
            "total_order_price": pricing["total_order_price"],
            "dfm_advisory": dfm_notes,
            "instance": settings.INSTANCE_NAME,
            "currency": curr["currency"],
            "currency_symbol": curr["currency_symbol"],
        }
        _t_end = time.perf_counter()
        logger.info(
            f"CAD estimate timing for {clean_name}: source='{data_source}' "
            f"db_geometry={_t_geo - _t0:.2f}s fetch_step={_t_fetch - _t_geo:.2f}s "
            f"quaoar={_t_quaoar - _t_fetch:.2f}s pricing={_t_end - _t_quaoar:.2f}s total={_t_end - _t0:.2f}s"
        )
        _estimate_cache_put(cache_key, result)
        return result

    except Exception as e:
        logger.error(f"Error in estimate_cad_part_cost: {e}")
        return {"error": str(e), "instance": settings.INSTANCE_NAME}


# Tool export for Gemini function calling
CAD_ESTIMATOR_TOOLS = [
    estimate_cad_part_cost
]
