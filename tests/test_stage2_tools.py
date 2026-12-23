"""Unit and read-only integration tests for V2 Stage 2 cross-DB & CAM advisor tools."""

from __future__ import annotations

import os
import sys
import unittest
from datetime import datetime, timedelta, timezone
from unittest.mock import MagicMock, patch

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from services.analytics_tools import ERP_ANALYTICS_TOOLS
from services.cam_advisor import get_cam_setup_and_tooling_advice
from services.cross_db_tools import (
    get_quoted_vs_actual_variance,
    get_supplier_scorecard_and_delay_radar,
)


class _FakeCursor(list):
    def sort(self, *args, **kwargs):
        return self

    def limit(self, n):
        return _FakeCursor(self[:n])


class _FakeCollection:
    def __init__(self, docs=None, agg_rows=None):
        self._docs = docs or []
        self._agg_rows = agg_rows if agg_rows is not None else []

    def find(self, *args, **kwargs):
        return _FakeCursor(self._docs)

    def find_one(self, *args, **kwargs):
        return self._docs[0] if self._docs else None

    def aggregate(self, *args, **kwargs):
        return list(self._agg_rows)


class TestStage2ToolRegistration(unittest.TestCase):
    def test_stage2_tools_registered_in_erp_analytics_tools(self):
        names = {fn.__name__ for fn in ERP_ANALYTICS_TOOLS}
        self.assertIn("get_quoted_vs_actual_variance", names)
        self.assertIn("get_supplier_scorecard_and_delay_radar", names)
        self.assertIn("get_cam_setup_and_tooling_advice", names)


class TestQuotedVsActualVarianceOffline(unittest.TestCase):
    def test_variance_and_scrap_calculation(self):
        mes_projects = [
            {
                "_id": "oid-1",
                "projectId": "PRJ-101",
                "partNumber": "PN-778",
                "partName": "Bracket",
                "material": "Al 6061",
                "status": "In Progress",
                "totalQty": 10,
                "operations": [{"estimatedMinutes": 120}, {"estimatedMinutes": 60}],
                "finalProducedQty": 9,
                "finalRejectedQty": 1,
                "partTargetCost": 450.0,
            }
        ]
        timelog_agg = [{"_id": "oid-1", "actual_hours": 5.0, "log_count": 3}]
        make_cnc = [
            {
                "cnc_refId_version_filename": "PN-778_v1.step",
                "cnc_material_grade": "Aluminum 6061-T6",
                "cnc_qty": 10,
                "cnc_roughing_time_min": 12,
                "cnc_finishing_time_min": 6,
                "cnc_setup_time_min": 60,
            }
        ]

        fake_mes = {
            "pl_projects": _FakeCollection(docs=mes_projects),
            "timelogs": _FakeCollection(agg_rows=timelog_agg),
        }
        fake_make = {
            "master_part_data_cncs": _FakeCollection(docs=make_cnc),
        }

        with patch("services.cross_db_tools.db_manager") as mock_db, patch(
            "services.cross_db_tools.get_org_currency", return_value="INR"
        ):
            mock_db.get_sync_mes_db.return_value = fake_mes
            mock_db.get_sync_erp_db.return_value = fake_make
            res = get_quoted_vs_actual_variance(project_query="PRJ-101", limit=10)

        self.assertEqual(res["status"], "ok")
        self.assertEqual(res["currency"], "INR")
        self.assertEqual(res["matched_projects"], 1)
        item = res["items"][0]
        # MAKE quoted total: (18 min * 10 + 60) / 60 = 4.0 hrs; actual = 5.0 hrs -> +1.0 hr (+25%)
        self.assertEqual(item["make_quoted_match"]["quoted_total_hours"], 4.0)
        self.assertEqual(item["actual_timelog_hours"], 5.0)
        self.assertEqual(item["variance_hours"], 1.0)
        self.assertEqual(item["variance_pct"], 25.0)
        self.assertEqual(item["scrap_pct"], 10.0)
        self.assertEqual(res["totals"]["projects_over_estimate"], 1)

    def test_error_handling_when_db_unavailable(self):
        with patch("services.cross_db_tools.db_manager") as mock_db:
            mock_db.get_sync_mes_db.side_effect = RuntimeError("MES auth failed")
            res = get_quoted_vs_actual_variance()
        self.assertEqual(res["status"], "error")
        self.assertIn("MES auth failed", res["error"])


class TestSupplierScorecardOffline(unittest.TestCase):
    def test_delay_radar_and_vendor_ranking(self):
        now = datetime.now(timezone.utc)
        suppliers = [
            {"_id": "sup-1", "supplierRefId": "SUP-01", "companyName": "Alpha Alloys", "status": "Active", "rating": 4.5},
            {"_id": "sup-2", "supplierRefId": "SUP-02", "companyName": "Beta Tools", "status": "Active", "rating": 3.8},
        ]
        # The due date is the supplier's latest expected shipping date, else acceptance plus the offer's lead time;
        # deliveryDate is when the PO was delivered, and a bill's shipped date says when it shipped.
        pos = [
            {
                "_id": "po-1", "pORefId": "PO-1001", "supplierId": "sup-1", "status": "Order Processing", "totalAmount": 50000,
                "expectedShippingDates": [{"updatedDate": now - timedelta(days=20), "updateValue": now - timedelta(days=5)}],
            },
            {
                "_id": "po-2", "pORefId": "PO-1002", "supplierId": "sup-2", "status": "Closed", "totalAmount": 20000,
                "poAcceptanceDate": now - timedelta(days=20), "supplierRfqOfferId": "offer-2",
            },
            {
                "_id": "po-3", "pORefId": "PO-1003", "supplierId": "sup-2", "status": "Cancelled", "totalAmount": 1000,
                "expectedShippingDates": [{"updatedDate": now - timedelta(days=20), "updateValue": now - timedelta(days=5)}],
            },
            {
                "_id": "po-4", "pORefId": "PO-1004", "supplierId": "sup-2", "status": "Delivered", "totalAmount": 1000,
                "deliveryDate": now - timedelta(days=2),
                "expectedShippingDates": [{"updatedDate": now - timedelta(days=20), "updateValue": now - timedelta(days=5)}],
            },
        ]
        fake_sc = {
            "suppliercompanies": _FakeCollection(docs=suppliers),
            "purchaseorders": _FakeCollection(docs=pos),
            "supplierrfqoffers": _FakeCollection(docs=[{"_id": "offer-2", "leadTime": 3}]),
            "bills": _FakeCollection(docs=[{"purchaseOrderId": "po-2", "shippedDate": now - timedelta(days=7)}],
                                     agg_rows=[{"_id": "sup-1", "billed_total": 45000}]),
            "poissues": _FakeCollection(agg_rows=[{"_id": "sup-2", "cnt": 2}]),
        }

        with patch("services.cross_db_tools.db_manager") as mock_db, patch(
            "services.cross_db_tools.get_org_currency", return_value="INR"
        ):
            mock_db.get_sync_sc_db.return_value = fake_sc
            res = get_supplier_scorecard_and_delay_radar(limit=10)

        self.assertEqual(res["status"], "ok")
        self.assertEqual(res["delayed_pos_count"], 2)
        self.assertEqual(res["top_vendors"][0]["companyName"], "Alpha Alloys")
        self.assertEqual(res["top_vendors"][0]["overdue_open_pos"], 1)
        self.assertEqual(res["top_vendors"][0]["billed_amount"], 45000.0)
        self.assertEqual(res["top_vendors"][1]["po_issues"], 2)
        delays = {d["pORefId"]: (d["delay_type"], d["days_delayed"]) for d in res["delay_radar"]}
        self.assertEqual(delays, {"PO-1001": ("overdue_open", 5), "PO-1002": ("shipped_late", 10)})


class TestCamAdvisorOffline(unittest.TestCase):
    def test_empty_query_returns_error(self):
        res = get_cam_setup_and_tooling_advice("   ")
        self.assertEqual(res["status"], "error")

    def test_dfm_warnings_envelope_and_crib_fit(self):
        stg_doc = {
            "file": "housing_v2.step",
            "name": "Housing",
            "numFaces": 42,
            "bboxDx_mm": 200.0,
            "bboxDy_mm": 150.0,
            "bboxDz_mm": 80.0,
            "totalVolume_mm3": 120000.0,
            "dfm_thicknessAnalysis_minThickness": 1.1,
            "dfm_faceAccessibility_numInaccessibleFaces": 2,
            "features_holes": [{"diameter_mm": 6.0, "depth_mm": 36.0}],
            "features_bores": [],
        }
        machines = [
            {"machineCode": "VMC-01", "name": "Haas VF-2", "status": "Idle", "axes": 3, "travelX": 762, "travelY": 406, "travelZ": 508},
            {"machineCode": "MINI-01", "name": "Mini Mill", "status": "Active", "axes": 3, "travelX": 150, "travelY": 150, "travelZ": 100},
        ]
        crib = [
            {"toolCode": "EM-6MM", "name": "6mm Carbide Endmill", "type": "Endmill", "diameter": 6.0, "fluteLength": 40.0, "availableQty": 4},
        ]

        fake_make = {"staging_part_datas": _FakeCollection(docs=[stg_doc])}
        fake_mes = {
            "pl_projects": _FakeCollection(docs=[]),
            "pl_machines": _FakeCollection(docs=machines),
            "pl_tool_assemblies": _FakeCollection(docs=crib),
        }

        with patch("services.cam_advisor.db_manager") as mock_db, patch(
            "services.cam_advisor.lookup_material",
            return_value={"material_id": "m1", "material_family": "Aluminum", "mrr_mm3_min": 5200.0},
        ), patch(
            "services.cam_advisor.lookup_machine_and_mrr",
            return_value={"machine_type": "3-Axis VMC", "rough_mrr_cm3_min": 45.0},
        ):
            mock_db.get_sync_erp_db.return_value = fake_make
            mock_db.get_sync_mes_db.return_value = fake_mes
            res = get_cam_setup_and_tooling_advice("housing_v2.step")

        self.assertEqual(res["status"], "ok")
        self.assertTrue(res["staging_part_found"])
        warnings_text = " ".join(res["dfm_and_cam_warnings"])
        self.assertIn("Thin wall", warnings_text)
        self.assertIn("inaccessible", warnings_text)
        self.assertIn("L/D ratio", warnings_text)
        fits = {m["machineCode"]: m["envelope_fits"] for m in res["mes_machines"]}
        self.assertTrue(fits["VMC-01"])
        self.assertFalse(fits["MINI-01"])
        self.assertIn("fits min hole/feature diameter", res["crib_tools_sample"][0]["fit_notes"])
        self.assertIn("sufficient flute reach", res["crib_tools_sample"][0]["fit_notes"])


class TestStage2LiveReadOnlySmoke(unittest.TestCase):
    def test_live_queries_if_mongo_reachable(self):
        from core.db import db_manager

        try:
            db_manager.get_sync_mes_db()["pl_projects"].find_one({}, {"_id": 1})
        except Exception:
            self.skipTest("Local MongoDB not reachable for live Stage 2 smoke test")

        r1 = get_quoted_vs_actual_variance(limit=3)
        self.assertEqual(r1["status"], "ok")
        r2 = get_supplier_scorecard_and_delay_radar(limit=3)
        self.assertEqual(r2["status"], "ok")
        r3 = get_cam_setup_and_tooling_advice("housing")
        self.assertEqual(r3["status"], "ok")


if __name__ == "__main__":
    unittest.main()
