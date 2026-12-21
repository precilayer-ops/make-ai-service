"""Inspections and raw material: figures must equal independent database queries and follow the MES list's rules."""
import unittest

from services.shopfloor_reports import get_inspection_report, get_raw_material_report, inspection_pass_rate


def _db():
    from services.mes_tools import get_mes_db
    return get_mes_db()


class InspectionReport(unittest.TestCase):
    def test_pass_rate_rule(self):
        self.assertEqual(inspection_pass_rate(3, 1), 75.0)
        self.assertEqual(inspection_pass_rate(0, 4), 0.0)
        self.assertIsNone(inspection_pass_rate(0, 0))  # pending ones are not a result

    def test_archived_inspections_are_hidden_like_the_mes_list(self):
        q = _db()["qualityinspections"]
        r = get_inspection_report()
        self.assertEqual(r["total"], q.count_documents({"deletedAt": None}))
        self.assertLess(r["total"], q.estimated_document_count()) if q.count_documents({"deletedAt": {"$ne": None}}) else None
        self.assertEqual(r["by_status"].get("failed", 0), q.count_documents({"deletedAt": None, "status": "failed"}))

    def test_the_newest_failed_inspection_and_its_inspector(self):
        db = _db()
        want = db["qualityinspections"].find_one({"deletedAt": None, "status": "failed"}, sort=[("inspectionDate", -1), ("createdAt", -1)])
        if not want:
            self.skipTest("no failed inspections here")
        got = get_inspection_report(status="failed", limit=1)["inspections"][0]
        self.assertTrue(want["inspectionNumber"].startswith(got["inspection"]))
        self.assertEqual(got["job"], want["jobKey"])
        u = db["users"].find_one({"_id": want.get("inspectorId")}) or {}
        self.assertEqual(got["inspector"], (" ".join(x for x in (u.get("firstName"), u.get("lastName")) if x).strip()) or u.get("username"))

    def test_filters(self):
        q = _db()["qualityinspections"]
        self.assertEqual(get_inspection_report(inspection_type="final")["total"], q.count_documents({"deletedAt": None, "inspectionType": "final"}))
        self.assertEqual(get_inspection_report(inspection_type="In Process")["total"], q.count_documents({"deletedAt": None, "inspectionType": "in_process"}))
        job = q.find_one({"deletedAt": None}, {"jobKey": 1})["jobKey"]
        self.assertEqual(get_inspection_report(job=job)["total"], q.count_documents({"deletedAt": None, "jobKey": {"$regex": job, "$options": "i"}}))
        self.assertIn("inspector_note", get_inspection_report(inspector="zzzznobody"))
        self.assertEqual(get_inspection_report(inspector="zzzznobody")["total"], 0)

    def test_the_quality_summary_no_longer_counts_archived_inspections(self):
        from services.mes_tools import get_mes_quality_and_ncr_insights
        q = _db()["qualityinspections"]
        r = get_mes_quality_and_ncr_insights()
        total = sum(x["count"] for x in r.get("inspection_summary", []))
        if total:
            self.assertLessEqual(total, q.count_documents({"deletedAt": None}))


class RawMaterialReport(unittest.TestCase):
    def test_counts_by_status_match_an_independent_count(self):
        c = _db()["pl_raw_materials"]
        r = get_raw_material_report(limit=1)
        self.assertEqual(r["by_status"], {s: c.count_documents({"status": s}) for s in c.distinct("status")})

    def test_job_lookup_gives_the_heat_lot_and_certificate_as_recorded(self):
        c = _db()["pl_raw_materials"]
        want = c.find_one({"linkedJobIds.0": {"$exists": True}, "heatNumber": {"$nin": [None, ""]}})
        if not want:
            self.skipTest("no stock linked to a job with a heat number")
        job = want["linkedJobIds"][0]
        got = [s for s in get_raw_material_report(job=job, limit=50)["stock"] if s["stock_id"] == want["stockId"]]
        self.assertEqual(len(got), 1)
        self.assertEqual(got[0]["heat_number"], want["heatNumber"])
        self.assertEqual(got[0]["lot_number"], want.get("lotNumber") or None)
        self.assertEqual(got[0]["material_certificate_number"], want.get("materialCertNo") or None)
        self.assertEqual(got[0]["test_certificate_documents"], len(want.get("mtcDocuments") or []))

    def test_search_and_status_filters(self):
        c = _db()["pl_raw_materials"]
        r = get_raw_material_report(search="6061", status="in stock", limit=50)
        self.assertEqual(r["matching_stock_records"], c.count_documents({"status": "In Stock", "$or": [{"material": {"$regex": "6061", "$options": "i"}}, {"grade": {"$regex": "6061", "$options": "i"}}, {"stockId": {"$regex": "6061", "$options": "i"}}, {"heatNumber": {"$regex": "6061", "$options": "i"}}, {"lotNumber": {"$regex": "6061", "$options": "i"}}, {"batchNumber": {"$regex": "6061", "$options": "i"}}, {"materialCertNo": {"$regex": "6061", "$options": "i"}}, {"supplier": {"$regex": "6061", "$options": "i"}}, {"poNumber": {"$regex": "6061", "$options": "i"}}, {"rack": {"$regex": "6061", "$options": "i"}}, {"location": {"$regex": "6061", "$options": "i"}}, {"invoiceNumber": {"$regex": "6061", "$options": "i"}}]}))
        self.assertTrue(all(s["status"] == "In Stock" for s in r["stock"]))
        self.assertEqual(get_raw_material_report(job="NO-SUCH-JOB-999")["matching_stock_records"], 0)


if __name__ == "__main__":
    unittest.main()
