import os
import sys
import tempfile
import unittest
from types import SimpleNamespace
from unittest.mock import patch

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from services import cad_estimator as ce  # noqa: E402


class TestCadEstimatorUpgrades(unittest.TestCase):
    def test_material_lookup_resolves_real_erp_grades_and_avoids_steel_collision(self):
        al = ce.lookup_material("Aluminum 6061-T6")
        self.assertEqual(al["source"], "erp_database")
        self.assertIn("6061", al["name"])
        self.assertGreater(al["cost_per_kg"], 100.0)  # INR native catalog rate, not $8.50 USD fallback

        ss = ce.lookup_material("Stainless Steel 304")
        self.assertEqual(ss["source"], "erp_database")
        self.assertIn("stainless", ss["name"].lower())
        self.assertNotIn("mild steel", ss["name"].lower())

        # Offline fallback order must still match stainless before steel
        with patch.object(ce, "get_cad_db", side_effect=RuntimeError("offline")):
            offline_ss = ce.lookup_material("Stainless Steel 304")
            self.assertIn("Stainless", offline_ss["name"])

    def test_machine_and_mrr_lookup_uses_live_cnc_material_machine_mrrs(self):
        al = ce.lookup_material("Aluminum AL 6061")
        mill = ce.lookup_machine_and_mrr("CNC_MILLING", material_id=al["material_id"], material_family=al["material_family"])
        self.assertEqual(mill["source"], "erp_database")
        self.assertEqual(mill["mrr_source"], "erp_cnc_material_machine_mrrs")
        self.assertGreater(mill["roughing_mrr_mm3_min"], 0)
        self.assertLess(mill["roughing_mrr_mm3_min"], 15000.0)  # Real catalog ~2500-5200, not hardcoded 20000

        lathe = ce.lookup_machine_and_mrr("CNC_LATHE", material_id=al["material_id"], material_family=al["material_family"])
        self.assertEqual(lathe["machine_type"], "CNC Turning Lathe")
        self.assertEqual(lathe["mrr_source"], "erp_cnc_material_machine_mrrs")
        self.assertGreater(lathe["hourly_rate"], 0)

    def test_finish_and_tolerance_lookups_pull_from_erp_collections(self):
        sf = ce.lookup_surface_finish("Anodized Type III (Hardcoat)")
        self.assertEqual(sf["source"], "erp_cnc_surface_finishes")
        self.assertGreater(sf["per_kg_cost"], 0)
        self.assertGreater(sf["min_cost"], 0)
        self.assertGreater(sf["lead_time_days"], 0)

        tol = ce.lookup_tolerance("Fine - ISO2768")
        self.assertEqual(tol["source"], "erp_cnc_tolerances")
        self.assertEqual(tol["factor_percent"], 20.0)
        self.assertTrue(tol["requires_2d_drawing"])

    def test_live_quaoar_priority_3_returns_exact_brep_when_online(self):
        sample_stg = {
            "name": "QuaoarTestBracket",
            "type": "CNC_MILLING",
            "bboxDx_mm": 60.0,
            "bboxDy_mm": 40.0,
            "bboxDz_mm": 20.0,
            "bounding_box_volume_mm3": 48000.0,
            "totalVolume_mm3": 24000.0,
            "totalFaceArea": 9600.0,
            "numFaces": 24,
            "no_of_features": 6,
            "dfm_thicknessAnalysis_minThickness": 2.2,
            "dfm_faceAccessibility_numInaccessibleFaces": 0,
        }
        with tempfile.TemporaryDirectory() as tmp:
            step_file = os.path.join(tmp, "UNSEEN_QUAOAR_PART.stp")
            with open(step_file, "wb") as f:
                f.write(b"ISO-10303-21;\nEND-ISO-10303-21;\n")

            with patch("services.s3_storage.is_s3_configured", return_value=False), \
                 patch.object(ce, "_find_local_step_path", return_value=step_file), \
                 patch.object(ce, "analyze_step_via_quaoar", return_value=sample_stg):
                res = ce.estimate_cad_part_cost(
                    "UNSEEN_QUAOAR_PART.stp",
                    material="Aluminum AL 6061",
                    quantity=10,
                    tolerance="Fine - ISO2768",
                    thread_count=2,
                )

        self.assertNotIn("error", res)
        self.assertEqual(res["data_source"], "Quaoar CAD Microservice (Live B-Rep)")
        self.assertEqual(res["volume_calculation_method"], "quaoar_exact_brep")
        self.assertEqual(res["mrr_source"], "erp_cnc_material_machine_mrrs")
        self.assertEqual(res["workshop_drivers"]["tolerance_factor_percent"], 20.0)
        self.assertGreater(res["cost_breakdown_per_unit"]["threading"], 0)
        self.assertEqual(len(res["quantity_breaks"]), 4)

    def test_analyze_step_via_quaoar_submit_and_poll(self):
        class FakeClient:
            def __init__(self, **_kwargs):
                pass

            def __enter__(self):
                return self

            def __exit__(self, *args):
                return False

            def get(self, url, **_kwargs):
                if url.endswith("/hello"):
                    return SimpleNamespace(status_code=200)
                if "/check-status/job_99" in url:
                    return SimpleNamespace(
                        status_code=200,
                        json=lambda: {
                            "status": "completed",
                            "result": {"stagingPartResponse": {"bboxDx_mm": 50, "bboxDy_mm": 30, "bboxDz_mm": 10}},
                        },
                    )
                return SimpleNamespace(status_code=404)

            def post(self, url, **_kwargs):
                return SimpleNamespace(status_code=200, json=lambda: {"success": True, "jobId": "job_99"})

        with patch("httpx.Client", FakeClient):
            stg = ce.analyze_step_via_quaoar(b"ISO-10303-21;", "bracket.stp", timeout_seconds=5.0)
        self.assertIsNotNone(stg)
        self.assertEqual(stg["bboxDx_mm"], 50)

    def test_estimate_cad_part_cost_includes_workshop_drivers_and_qty_breaks(self):
        res = ce.estimate_cad_part_cost("085DAP11.stp", material="Aluminum 6061-T6", quantity=10, surface_finish="Anodized Type III (Hardcoat)")
        self.assertNotIn("error", res)
        self.assertEqual(res["material_source"], "erp_database")
        self.assertEqual(res["mrr_source"], "erp_cnc_material_machine_mrrs")
        self.assertEqual(res["currency"], "INR")
        self.assertGreater(res["estimated_lead_time_days"], 7)
        self.assertGreater(res["cost_breakdown_per_unit"]["surface_finish"], 0)
        q1 = next(q for q in res["quantity_breaks"] if q["quantity"] == 1)["unit_price"]
        q100 = next(q for q in res["quantity_breaks"] if q["quantity"] == 100)["unit_price"]
        self.assertGreater(q1, q100)


if __name__ == "__main__":
    unittest.main()
