import os
import sys
import unittest
from fastapi.testclient import TestClient
import jwt

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from config import settings
from server import app
from services.cad_estimator import _parse_step_content, estimate_cad_part_cost
from services.s3_storage import extract_s3_location


class TestGoldenPartsAndUploadLimits(unittest.TestCase):
    def test_golden_part_085dap11_exact_geometry_and_currency(self):
        res = estimate_cad_part_cost("085DAP11.stp", material="Aluminum 6061-T6", quantity=10)
        self.assertNotIn("error", res)
        # Priority 1 hits if any of the latest quotes carrying 085DAP11.stp has populated dims;
        # Priority 2 hits staging_part_datas directly when recent test quotes have zeroed dims.
        self.assertIn(
            res["data_source"],
            ("Quaoar CAD Engine (Database Line Item)", "Quaoar CAD Staging Analysis"),
        )
        self.assertEqual(res["volume_calculation_method"], "quaoar_exact_brep")
        self.assertEqual(res["wall_thickness_method"], "quaoar_dfm_analysis")
        self.assertEqual(res["dimensions_mm"], {"dx": 25.4, "dy": 111.51, "dz": 4.76})
        self.assertGreater(res["quoted_unit_price"], 0)
        self.assertEqual(res["currency"], "INR")
        self.assertEqual(res["currency_symbol"], "\u20b9")

    def test_golden_part_085dap11_staging_fallback_when_no_quote_matches(self):
        from unittest.mock import patch
        from services import cad_estimator as ce

        real_db = ce.get_cad_db()

        class _StagingOnlyDb:
            def __getitem__(self, name):
                if name == "quotes":
                    return type("_Empty", (), {"find": lambda *a, **kw: type("_Cur", (), {"sort": lambda *a2, **kw2: type("_Lim", (), {"limit": lambda *a3, **kw3: []})()})()})()
                return real_db[name]

        with patch.object(ce, "get_cad_db", return_value=_StagingOnlyDb()):
            res = estimate_cad_part_cost("085DAP11.stp", material="Aluminum 6061-T6", quantity=10)
        self.assertNotIn("error", res)
        self.assertEqual(res["data_source"], "Quaoar CAD Staging Analysis")
        self.assertEqual(res["dimensions_mm"], {"dx": 25.4, "dy": 111.51, "dz": 4.76})

    def test_step_parser_flags_geometric_heuristic(self):
        sample = (
            "ISO-10303-21;\nDATA;\n"
            "#1=MANIFOLD_SOLID_BREP('TestBlock',#2);\n"
            "#10=CARTESIAN_POINT('',(0.0,0.0,0.0));\n"
            "#11=CARTESIAN_POINT('',(50.0,20.0,10.0));\n"
            "ENDSEC;\nEND-ISO-10303-21;\n"
        )
        parsed = _parse_step_content(sample, "test_block.stp")
        self.assertEqual(parsed["part_name"], "TestBlock")
        self.assertEqual((parsed["dx_mm"], parsed["dy_mm"], parsed["dz_mm"]), (50.0, 20.0, 10.0))
        self.assertEqual(parsed["bbox_volume_mm3"], 10000.0)
        self.assertEqual(parsed["part_volume_mm3"], 6200.0)

    def test_heuristic_fallback_is_flagged_low_confidence_and_not_certified(self):
        import tempfile
        from unittest.mock import patch
        from services import cad_estimator as ce

        class _Empty:
            def __getattr__(self, _name):
                return lambda *a, **kw: self
            def __iter__(self):
                return iter(())

        real_db = ce.get_cad_db()

        class _NoGeometryDb:
            def __getitem__(self, name):
                return _Empty() if name in ("quotes", "staging_part_datas") else real_db[name]

        # 100 x 100 x 60 bounding box only (Plate_100x100x10_Boss_D10x50 envelope)
        step = (
            "ISO-10303-21;\nDATA;\n"
            "#1=MANIFOLD_SOLID_BREP('Plate',#2);\n"
            "#10=CARTESIAN_POINT('',(0.0,0.0,0.0));\n"
            "#11=CARTESIAN_POINT('',(100.0,100.0,60.0));\n"
            "ENDSEC;\nEND-ISO-10303-21;\n"
        )
        with tempfile.NamedTemporaryFile("w", suffix=".stp", delete=False) as tmp:
            tmp.write(step)
        try:
            with patch.object(ce, "get_cad_db", return_value=_NoGeometryDb()), \
                 patch("services.s3_storage.is_s3_configured", return_value=False), \
                 patch.object(ce, "analyze_step_via_quaoar", return_value=None), \
                 patch.object(ce, "_find_local_step_path", return_value=tmp.name):
                res = estimate_cad_part_cost("lowconf_plate_test.stp", quantity=10)
        finally:
            os.unlink(tmp.name)

        self.assertNotIn("error", res)
        self.assertEqual(res["geometry_confidence"], "low")
        self.assertIn("min_wall_thickness_mm", res["estimated_fields"])
        notes = " ".join(res["dfm_advisory"])
        self.assertIn("Low Dimension Confidence", notes)
        self.assertIn("NOT measured", notes)
        self.assertNotIn("\u2713 Wall thickness", notes)
        self.assertNotIn("\u2713 Clamping", notes)

    def test_missing_cad_file_fails_explicitly_without_hardcoded_fallback(self):
        res = estimate_cad_part_cost("NONEXISTENT_PART_99999.stp")
        self.assertIn("error", res)
        self.assertNotIn("dimensions_mm", res)

    def test_s3_presigned_url_extraction(self):
        bucket, key = extract_s3_location(
            {"url": "https://pipl-usrs-files-dv.s3.us-east-1.amazonaws.com/ai_uploads/pipl/2026/11/a_part.pdf?Signature=xyz"}
        )
        self.assertEqual(bucket, "pipl-usrs-files-dv")
        self.assertEqual(key, "ai_uploads/pipl/2026/11/a_part.pdf")

    def test_upload_extension_and_size_validation(self):
        tok = jwt.encode({"_id": "test_adm", "userType": "admin"}, settings.JWT_KEY, algorithm="HS256")
        headers = {"Authorization": f"Bearer {tok}"}

        with TestClient(app) as client:
            bad_ext = client.post(
                "/api/v1/ai/conversations/upload",
                headers=headers,
                files={"file": ("script.exe", b"MZ", "application/octet-stream")},
            )
            self.assertEqual(bad_ext.status_code, 400)

            oversized_pdf = client.post(
                "/api/v1/ai/conversations/upload",
                headers=headers,
                files={"file": ("large.pdf", b"%PDF-" + (b"0" * (20 * 1024 * 1024 + 50)), "application/pdf")},
            )
            self.assertEqual(oversized_pdf.status_code, 413)


if __name__ == "__main__":
    unittest.main()
