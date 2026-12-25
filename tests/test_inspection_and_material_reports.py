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

    def test_a_filter_that_matches_nothing_says_how_many_there_are_without_it(self):
        # The chat once said there were no inspections at all after a filtered search found none.
        r = get_inspection_report(job="NO-SUCH-JOB-999")
        self.assertEqual(r["total"], 0)
        self.assertIn(f"{_db()['qualityinspections'].count_documents({'deletedAt': None})} inspections exist", r["no_match_note"])
        self.assertNotIn("no_match_note", get_inspection_report(limit=1))

    def test_receiving_inspections_name_their_supplier(self):
        want = _db()["qualityinspections"].find_one({"deletedAt": None, "inspectionType": "receiving", "supplierName": {"$nin": [None, ""]}})
        if not want:
            self.skipTest("no receiving inspection with a supplier")
        got = [i for i in get_inspection_report(job=want["jobKey"], inspection_type="receiving", limit=50)["inspections"]
               if want["inspectionNumber"].startswith(i["inspection"])]
        self.assertEqual(got[0]["supplier"], want["supplierName"])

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

    def test_movements_in_a_period_are_the_receipts_and_issues_mes_records(self):
        from services.shopfloor_reports import parse_period
        start, end, _ = parse_period("last 30 days")
        docs = list(_db()["pl_raw_materials"].find({}, {"receivedDate": 1, "withdrawals": 1, "parentStockId": 1, "returnedAt": 1}))
        m = get_raw_material_report(period="last 30 days", limit=50)["movements"]
        within = lambda t: bool(t) and start <= t < end  # noqa: E731
        self.assertEqual(m["received_count"], sum(1 for d in docs if not d.get("parentStockId") and within(d.get("receivedDate"))))
        self.assertEqual(m["returned_to_supplier_count"], sum(1 for d in docs if within(d.get("returnedAt"))))
        self.assertEqual(m["issued_count"], sum(1 for d in docs for w in d.get("withdrawals") or [] if within(w.get("date"))))
        self.assertEqual(len(m["issued"]), min(m["issued_count"], 50))
        dates = [w["date"] for w in m["issued"]]
        self.assertEqual(dates, sorted(dates, reverse=True))
        self.assertNotIn("movements", get_raw_material_report(limit=1))


if __name__ == "__main__":
    unittest.main()


import json
import os
import random
import shutil
import subprocess
import tempfile
from pathlib import Path

from services.shopfloor_reports import raw_material_kpis

_RM_HARNESS = Path(__file__).parent / "page_parity" / "raw_material_kpis.js"
_NODE = shutil.which("node")


def _page_kpis(lots):
    with tempfile.TemporaryDirectory() as tmp:
        f = Path(tmp) / "in.json"
        f.write_text(json.dumps({"lots": lots}, default=str), encoding="utf-8")
        out = subprocess.run([_NODE, str(_RM_HARNESS), str(f)], capture_output=True, text=True, timeout=60)
    if out.returncode != 0:
        raise RuntimeError(out.stderr[-500:])
    return json.loads(out.stdout.strip().splitlines()[-1])


def _same(case, lots):
    want, got = _page_kpis(lots), raw_material_kpis(lots)
    for k, v in want.items():
        case.assertAlmostEqual(got[k], v, places=6, msg=k)


@unittest.skipUnless(_NODE, "node is needed to run the MES page rules")
class RawMaterialPageCards(unittest.TestCase):
    """The Raw Materials page's header cards (active items, in stock, quarantined, active stock value...) from the MES app's own code."""

    STATUSES = ["Ordered", "Pending Inspection", "In Stock", "Partially Used", "Fully Used", "Returned", "Rejected", "On Hold"]

    def test_random_stock_with_holds_and_split_lots_matches_the_page(self):
        rnd = random.Random(7)
        for case in range(150):
            lots = []
            for n in range(rnd.randint(0, 25)):
                lot = {"_id": f"id{n}", "stockId": f"S{n}", "status": rnd.choice(self.STATUSES), "totalPrice": rnd.choice([None, 0, 100, 250.5, 1234.56])}
                if rnd.random() < 0.2:
                    lot["quarantineHold"] = True
                if rnd.random() < 0.15:
                    lot["inspection"] = {"decision": rnd.choice(["On Hold", "Accepted"])}
                if n and rnd.random() < 0.35:
                    parent = rnd.randrange(n)
                    if rnd.random() < 0.5:
                        lot["parentStockId"] = f"S{parent}"
                    else:
                        lot["splitFromId"] = f"id{parent}"
                lots.append(lot)
            with self.subTest(case=case):
                _same(self, lots)

    def test_live_records_match_the_page(self):
        lots = list(_db()["pl_raw_materials"].find({}, {"stockId": 1, "parentStockId": 1, "splitFromId": 1, "status": 1, "inspection.decision": 1, "quarantineHold": 1, "totalPrice": 1}))
        _same(self, lots)

    def test_the_tool_reports_the_page_cards_and_the_stock_value(self):
        lots = list(_db()["pl_raw_materials"].find({}, {"stockId": 1, "parentStockId": 1, "splitFromId": 1, "status": 1, "inspection.decision": 1, "quarantineHold": 1, "totalPrice": 1}))
        want = raw_material_kpis(lots)
        for kwargs in ({}, {"search": "aluminum"}, {"status": "In Stock"}):  # the cards cover all stock, whatever is searched
            s = get_raw_material_report(**kwargs)["page_summary"]
            self.assertEqual(s["active_items"], want["total"])
            self.assertEqual(s["in_stock"], want["inStock"])
            self.assertEqual(s["active_stock_value"], round(want["totalValue"], 2))
