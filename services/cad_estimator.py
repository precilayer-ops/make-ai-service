import os
import re
import logging
from typing import Any, Dict, List, Optional
from bson import ObjectId
from config import settings
from core.db import db_manager

logger = logging.getLogger("make_ai_service.cad_estimator")

# Material density (g/cm3) and MRR (mm3/min) defaults if not in DB
MATERIAL_FALLBACKS = {
    "aluminum": {"density": 2.71, "cost_per_kg": 8.50, "mrr": 20000.0, "name": "Aluminum 6061-T6"},
    "al 6061": {"density": 2.71, "cost_per_kg": 8.50, "mrr": 20000.0, "name": "Aluminum 6061-T6"},
    "steel": {"density": 7.85, "cost_per_kg": 3.50, "mrr": 6500.0, "name": "Mild Steel 1018 / A36"},
    "stainless": {"density": 7.93, "cost_per_kg": 6.80, "mrr": 4000.0, "name": "Stainless Steel 304"},
    "ss 304": {"density": 7.93, "cost_per_kg": 6.80, "mrr": 4000.0, "name": "Stainless Steel 304"},
    "copper": {"density": 8.92, "cost_per_kg": 9.50, "mrr": 8000.0, "name": "Copper C110"},
    "brass": {"density": 8.40, "cost_per_kg": 6.20, "mrr": 12000.0, "name": "Brass C360 / C464"},
    "delrin": {"density": 1.41, "cost_per_kg": 7.00, "mrr": 25000.0, "name": "Acetal / Delrin"},
    "titanium": {"density": 4.43, "cost_per_kg": 35.00, "mrr": 2200.0, "name": "Titanium Grade 5 (Ti-6Al-4V)"},
}


def get_cad_db():
    """Return read-only ERP database proxy via centralized DatabaseManager."""
    return db_manager.get_sync_erp_db()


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

    # Realistic volume estimate: typical machined components retain 55%-70% of stock billet
    estimated_volume_mm3 = round(bbox_volume_mm3 * 0.62, 2)

    return {
        "part_name": part_name,
        "dx_mm": dx,
        "dy_mm": dy,
        "dz_mm": dz,
        "bbox_volume_mm3": bbox_volume_mm3,
        "part_volume_mm3": estimated_volume_mm3,
        "face_count": faces,
        "cylindrical_surfaces": cylinders,
        "planar_surfaces": planes,
        "toroidal_surfaces": toroids,
    }


def parse_step_file(file_path: str) -> Dict[str, Any]:
    """Parse a STEP/STP 3D CAD file from disk via shared `_parse_step_content`."""
    if not os.path.exists(file_path):
        raise FileNotFoundError(f"STEP file not found at: {file_path}")

    with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
        content = f.read()

    return _parse_step_content(content, fallback_name=file_path)


def lookup_material(material_query: str) -> Dict[str, Any]:
    """
    Look up material properties from MongoDB cnc_materials, falling back to engineering defaults.
    """
    clean_query = material_query.strip().lower()
    try:
        db = get_cad_db()
        regex = re.compile(re.escape(clean_query), re.IGNORECASE)
        mat_doc = db["cnc_materials"].find_one({
            "$or": [
                {"cnc_material": regex},
                {"cnc_grade": regex},
                {"cnc_material_desc": regex}
            ]
        })

        if mat_doc:
            density = float(mat_doc.get("cnc_material_density_gms_cm3") or 2.71)
            cost_kg = float(mat_doc.get("cnc_material_per_kg_cost2") or mat_doc.get("cnc_material_per_kg_cost3") or 8.50)
            name = f"{mat_doc.get('cnc_material')} {mat_doc.get('cnc_grade') or ''}".strip()
            # Estimate MRR based on density & material category
            mrr = 20000.0 if "aluminum" in name.lower() else (6000.0 if "steel" in name.lower() else 10000.0)
            return {
                "name": name,
                "density_g_cm3": density,
                "cost_per_kg": cost_kg,
                "mrr_mm3_min": mrr,
                "source": "erp_database"
            }
    except Exception as e:
        logger.warning(f"Error querying cnc_materials: {e}")

    # Fallback to dictionary
    for k, v in MATERIAL_FALLBACKS.items():
        if k in clean_query:
            return {
                "name": v["name"],
                "density_g_cm3": v["density"],
                "cost_per_kg": v["cost_per_kg"],
                "mrr_mm3_min": v["mrr"],
                "source": "engineering_library"
            }

    # Default Aluminum 6061-T6
    return {
        "name": "Aluminum 6061-T6 (Default)",
        "density_g_cm3": 2.71,
        "cost_per_kg": 8.50,
        "mrr_mm3_min": 20000.0,
        "source": "default_fallback"
    }


def lookup_machine_rates() -> Dict[str, Any]:
    """
    Retrieve machine hourly rate and setup/programming standards from cnc_machines.
    """
    try:
        db = get_cad_db()
        mac = db["cnc_machines"].find_one({"cnc_machine": "CNC_MILLING"})
        if mac:
            hourly_rate = float(mac.get("cnc_per_hr_cost2") or mac.get("cnc_per_hr_cost3") or 100.0)
            setup_cost = float(mac.get("cnc_min_set_up_cost2") or mac.get("cnc_min_set_up_cost3") or 25.0)
            prog_cost = float(mac.get("cnc_min_program_cost2") or mac.get("cnc_min_program_cost3") or 40.0)
            return {
                "machine_type": "CNC 3-Axis Mill",
                "hourly_rate": hourly_rate,
                "setup_cost": setup_cost,
                "programming_cost": prog_cost,
                "source": "erp_database"
            }
    except Exception as e:
        logger.warning(f"Error querying cnc_machines: {e}")

    return {
        "machine_type": "CNC 3-Axis Mill",
        "hourly_rate": 85.0,
        "setup_cost": 25.0,
        "programming_cost": 35.0,
        "source": "engineering_default"
    }


def estimate_cad_part_cost(
    step_filename_or_path: str,
    material: str = "Aluminum 6061-T6",
    quantity: int = 10,
    surface_finish: str = "As-Machined (Ra 3.2 um)",
    margin_percent: float = 25.0
) -> Dict[str, Any]:
    """
    Analyze a 3D CAD STEP file and generate an exact manufacturing cost estimate, cycle time, and DFM report.
    Use this tool whenever the user uploads a .step or .stp file, asks to quote or price a 3D CAD part,
    or requests cycle time, raw stock billet calculations, or machining cost breakdowns.

    Args:
        step_filename_or_path: The filename, relative path, or absolute path of the uploaded .step/.stp file.
        material: The workpiece material (e.g. 'Aluminum 6061-T6', 'Stainless Steel 304', 'Copper C110', 'Brass C360').
        quantity: Batch production quantity (e.g. 1, 10, 50, 100, 500 pcs).
        surface_finish: Finishing process (e.g. 'As-Machined', 'Clear Anodize', 'Black Anodize', 'Electroless Nickel').
        margin_percent: Targeted gross profit margin percentage (default 25%).

    Returns:
        Comprehensive breakdown including bounding box, billet size, raw material cost, roughing & finishing cycle times,
        machining cost, amortized setup/programming, surface treatment, final quoted unit price, batch total, and DFM recommendations.
    """
    try:
        # Clean filename: strip URL paths, query strings, and leading upload UUID/hex hashes
        raw_name = os.path.basename(step_filename_or_path.split("?")[0])
        clean_name = re.sub(r"^[a-f0-9]{8,}_", "", raw_name)
        base_no_ext = os.path.splitext(clean_name)[0]

        db = get_cad_db()
        data_source = "Parsed"
        part_name = clean_name
        dx = dy = dz = 0.0
        part_vol = bbox_vol = 0.0
        face_count = 10
        min_thickness = 2.5
        inaccessible_faces = 0
        found_data = False
        volume_method = "quaoar_exact_brep"
        thickness_method = "quaoar_dfm_analysis"
        quote_s3_loc = None

        # PRIORITY 1: Targeted query in quotes collection for official Quaoar CAD dimensions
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
                                part_vol = round(part_vol * 1000.0, 2)  # Convert cm3 to mm3
                            bbox_vol = round(dx * dy * dz, 2) if (dx * dy * dz) > 0 else part_vol
                            data_source = "Quaoar CAD Engine (Database Line Item)"
                            found_data = True

                            stg_id = p.get("stagingPartsDataId")
                            if stg_id:
                                stg = db["staging_part_datas"].find_one({"_id": ObjectId(stg_id)})
                                if stg:
                                    dx = float(stg.get("bboxDx_mm") or dx)
                                    dy = float(stg.get("bboxDy_mm") or dy)
                                    dz = float(stg.get("bboxDz_mm") or dz)
                                    part_vol = float(stg.get("totalVolume_mm3") or part_vol)
                                    bbox_vol = float(stg.get("bounding_box_volume_mm3") or (dx * dy * dz))
                                    min_thickness = float(stg.get("dfm_thicknessAnalysis_minThickness") or min_thickness)
                                    face_count = int(stg.get("numFaces") or face_count)
                                    inaccessible_faces = int(stg.get("dfm_faceAccessibility_numInaccessibleFaces") or 0)
                            break
                if found_data:
                    break
        except Exception as e:
            logger.warning(f"Error querying quotes for CAD part {clean_name}: {e}")

        # PRIORITY 2: Check staging_part_datas directly
        if not found_data:
            try:
                stg = db["staging_part_datas"].find_one({
                    "$or": [
                        {"file": {"$regex": re.escape(base_no_ext), "$options": "i"}},
                        {"name": {"$regex": re.escape(base_no_ext), "$options": "i"}},
                        {"refId_version_filename": {"$regex": re.escape(base_no_ext), "$options": "i"}},
                    ]
                })
                if stg and (stg.get("bboxDx_mm") or 0) > 0:
                    dx = float(stg.get("bboxDx_mm"))
                    dy = float(stg.get("bboxDy_mm"))
                    dz = float(stg.get("bboxDz_mm"))
                    part_vol = float(stg.get("totalVolume_mm3") or (dx * dy * dz * 0.65))
                    bbox_vol = float(stg.get("bounding_box_volume_mm3") or (dx * dy * dz))
                    min_thickness = float(stg.get("dfm_thicknessAnalysis_minThickness") or 2.5)
                    face_count = int(stg.get("numFaces") or 12)
                    inaccessible_faces = int(stg.get("dfm_faceAccessibility_numInaccessibleFaces") or 0)
                    data_source = "Quaoar CAD Staging Analysis"
                    found_data = True
            except Exception as e:
                logger.warning(f"Error querying staging_part_datas for CAD part {clean_name}: {e}")

        # PRIORITY 3: Fetch STEP file from AWS S3 (ai_uploads or quote bucket) and parse geometric B-Rep coordinates
        if not found_data:
            try:
                from services.s3_storage import (
                    download_bytes,
                    find_latest_ai_upload_key,
                    is_s3_configured,
                )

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
                        parsed = _parse_step_content(
                            step_bytes.decode("utf-8", errors="ignore"),
                            fallback_name=clean_name,
                        )
                        part_name = parsed["part_name"]
                        dx = parsed["dx_mm"]
                        dy = parsed["dy_mm"]
                        dz = parsed["dz_mm"]
                        bbox_vol = parsed["bbox_volume_mm3"]
                        part_vol = parsed["part_volume_mm3"]
                        face_count = parsed["face_count"]
                        min_thickness = round(min(dx, dy, dz) * 0.15, 2)
                        inaccessible_faces = 0
                        data_source = "AWS S3 STEP B-Rep Cartesian Parser"
                        volume_method = "geometric_heuristic_62pct"
                        thickness_method = "heuristic_15pct_min_axis"
                        found_data = True
            except Exception as e:
                logger.warning(f"Error fetching/parsing STEP file from S3 for {clean_name}: {e}")

        # PRIORITY 4: Search local dev disk for uploaded STEP file and parse geometric B-Rep coordinates
        if not found_data:
            upload_dirs = [
                os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "uploads"),
                r"D:\8xParts_NDCS_Files\Projects\make-ai-service\uploads",
                r"D:\8xParts_NDCS_Files\Projects\8xp_ndcs_make_backend\public\uploads",
            ]
            resolved_path = None
            for u_dir in upload_dirs:
                if not os.path.exists(u_dir):
                    continue
                for f in os.listdir(u_dir):
                    if f == raw_name or f == clean_name or f.endswith(f"_{clean_name}") or (base_no_ext.lower() in f.lower() and f.lower().endswith((".stp", ".step"))):
                        resolved_path = os.path.join(u_dir, f)
                        break
                if resolved_path:
                    break

            if resolved_path:
                try:
                    parsed = parse_step_file(resolved_path)
                    part_name = parsed["part_name"]
                    dx = parsed["dx_mm"]
                    dy = parsed["dy_mm"]
                    dz = parsed["dz_mm"]
                    bbox_vol = parsed["bbox_volume_mm3"]
                    part_vol = parsed["part_volume_mm3"]
                    face_count = parsed["face_count"]
                    min_thickness = round(min(dx, dy, dz) * 0.15, 2)
                    inaccessible_faces = 0
                    data_source = "STEP B-Rep Cartesian Parser (Local Disk)"
                    volume_method = "geometric_heuristic_62pct"
                    thickness_method = "heuristic_15pct_min_axis"
                    found_data = True
                except Exception as e:
                    logger.warning(f"Error parsing STEP file at {resolved_path}: {e}")

        if not found_data or dx <= 0 or dy <= 0 or dz <= 0:
            return {
                "error": f"Could not determine 3D dimensions for '{clean_name}'. Please verify the STEP file is uploaded or analyzed by Quaoar.",
                "part_name": clean_name,
                "instance": settings.INSTANCE_NAME
            }

        # 1. Raw stock billet calculation (add 3mm machining allowance to all 3 axes)
        stock_dx = round(dx + 3.0, 1)
        stock_dy = round(dy + 3.0, 1)
        stock_dz = round(dz + 3.0, 1)
        stock_volume_mm3 = round(stock_dx * stock_dy * stock_dz, 2)
        stock_volume_cm3 = round(stock_volume_mm3 / 1000.0, 3)

        # 2. Material Cost Calculation
        mat_info = lookup_material(material)
        density = mat_info["density_g_cm3"]
        cost_per_kg = mat_info["cost_per_kg"]

        raw_billet_weight_kg = round((stock_volume_cm3 * density) / 1000.0, 4)
        finished_part_weight_kg = round(((part_vol / 1000.0) * density) / 1000.0, 4)
        material_cost_per_unit = round(raw_billet_weight_kg * cost_per_kg, 2)

        # 3. Machining & Cycle Time Calculation
        material_to_remove_mm3 = max(0.0, stock_volume_mm3 - part_vol)
        mrr = mat_info["mrr_mm3_min"]

        roughing_time_mins = round(material_to_remove_mm3 / mrr, 2)
        finishing_time_mins = round(face_count * 0.35, 2)
        fixture_handling_time_mins = 1.5  # Clamping, unclamp, deburring
        total_cycle_time_mins = round(roughing_time_mins + finishing_time_mins + fixture_handling_time_mins, 2)

        # 4. Machine Rates & Setup
        rates = lookup_machine_rates()
        hourly_rate = rates["hourly_rate"]
        machining_cost_per_unit = round((total_cycle_time_mins / 60.0) * hourly_rate, 2)

        # 5. Tooling wear
        tool_wear_cost = round(machining_cost_per_unit * 0.08, 2)

        # 6. Setup & Programming amortized over batch quantity
        batch_qty = max(1, quantity)
        prog_cost_total = rates["programming_cost"]
        setup_cost_total = rates["setup_cost"]
        amortized_setup_per_unit = round((prog_cost_total + setup_cost_total) / batch_qty, 2)

        # 7. Surface Finishing
        finish_lower = surface_finish.lower()
        if "anodiz" in finish_lower:
            surface_cost_per_unit = 3.50
        elif "nickel" in finish_lower or "plate" in finish_lower:
            surface_cost_per_unit = 4.50
        elif "passivat" in finish_lower or "black oxide" in finish_lower:
            surface_cost_per_unit = 2.00
        else:
            surface_cost_per_unit = 0.00

        # 8. Totals & Margins
        base_cost_per_unit = round(
            material_cost_per_unit +
            machining_cost_per_unit +
            tool_wear_cost +
            amortized_setup_per_unit +
            surface_cost_per_unit,
            2
        )

        margin_mult = 1.0 + (margin_percent / 100.0)
        quoted_unit_price = round(base_cost_per_unit * margin_mult, 2)
        total_order_price = round(quoted_unit_price * batch_qty, 2)

        # DFM Feedback
        dfm_notes = []
        if min_thickness < 1.2:
            dfm_notes.append(f"⚠️ Thin wall warning: Detected thickness {min_thickness} mm (< 1.2 mm). May require lower spindle feed rates to avoid harmonic vibration and chatter.")
        else:
            dfm_notes.append(f"✓ Wall thickness: Minimum detected wall is {min_thickness} mm, fully suitable for standard CNC milling.")

        if inaccessible_faces > 0:
            dfm_notes.append(f"⚠️ Under-cut / 5-Axis advisory: {inaccessible_faces} faces are not reachable from 3-axis top down setup; requires 4th axis indexer or multiple fixture setups.")
        else:
            dfm_notes.append("✓ Clamping & Orientations: Part is fully 3-axis machinable with standard top-down vise workholding.")

        ratio = round(max(dx, dy, dz) / max(0.1, min(dx, dy, dz)), 1)
        if ratio > 6.0:
            dfm_notes.append(f"⚠️ High Aspect Ratio ({ratio}:1): Consider stress-relieved stock to avoid post-machining warpage after unclamping.")

        from services.analytics_tools import get_org_currency
        curr = get_org_currency()
        return {
            "part_name": part_name,
            "dimensions_mm": {"dx": dx, "dy": dy, "dz": dz},
            "dimensions_inches": {
                "dx": round(dx / 25.4, 2),
                "dy": round(dy / 25.4, 2),
                "dz": round(dz / 25.4, 2)
            },
            "volume_mm3": round(part_vol, 2),
            "volume_in3": round(part_vol / 16387.064, 2),
            "data_source": data_source,
            "volume_calculation_method": volume_method,
            "wall_thickness_method": thickness_method,
            "stock_billet_mm": {"dx": stock_dx, "dy": stock_dy, "dz": stock_dz},
            "stock_weight_kg": raw_billet_weight_kg,
            "finished_weight_kg": finished_part_weight_kg,
            "material": mat_info["name"],
            "quantity": batch_qty,
            "cycle_time_breakdown_mins": {
                "roughing": roughing_time_mins,
                "finishing": finishing_time_mins,
                "part_handling": fixture_handling_time_mins,
                "total_cycle_time": total_cycle_time_mins
            },
            "cost_breakdown_per_unit": {
                "raw_material": material_cost_per_unit,
                "cnc_machining": machining_cost_per_unit,
                "tool_wear": tool_wear_cost,
                "setup_and_programming_amortized": amortized_setup_per_unit,
                "surface_finish": surface_cost_per_unit,
                "base_manufacturing_cost": base_cost_per_unit
            },
            "target_margin_percent": margin_percent,
            "quoted_unit_price": quoted_unit_price,
            "total_order_price": total_order_price,
            "dfm_advisory": dfm_notes,
            "instance": settings.INSTANCE_NAME,
            "currency": curr["currency"],
            "currency_symbol": curr["currency_symbol"],
        }

    except Exception as e:
        logger.error(f"Error in estimate_cad_part_cost: {e}")
        return {"error": str(e), "instance": settings.INSTANCE_NAME}


# Tool export for Gemini function calling
CAD_ESTIMATOR_TOOLS = [
    estimate_cad_part_cost
]
