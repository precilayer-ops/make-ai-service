import os
import sys
import unittest
from unittest.mock import patch
from pymongo.errors import OperationFailure

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from core.db import ReadOnlyDatabaseProxy, ReadOnlySecurityViolation, db_manager  # noqa: E402
from services.analytics_tools import (  # noqa: E402
    ERP_ANALYTICS_TOOLS,
    query_database_records,
)
from services.mes_tools import (  # noqa: E402
    MES_TOOLS,
    get_mes_production_and_wip_summary,
    get_mes_quality_and_ncr_insights,
    get_mes_resources_and_inventory,
)


class TestThreeDatabaseReadOnlyConnectivity(unittest.TestCase):
    def test_sync_proxies_connect_to_make_sc_and_mes_read_only(self):
        make_db = db_manager.get_sync_erp_db()
        sc_db = db_manager.get_sync_sc_db()
        mes_db = db_manager.get_sync_mes_db()

        for proxy, coll_name in [
            (make_db, "quotes"),
            (sc_db, "suppliercompanies"),
            (mes_db, "pl_projects"),
        ]:
            self.assertIsInstance(proxy, ReadOnlyDatabaseProxy)
            self.assertGreaterEqual(proxy[coll_name].count_documents({}), 0)

            for write_fn in (
                lambda: proxy[coll_name].insert_one({"test": 1}),
                lambda: proxy[coll_name].update_one({}, {"$set": {"x": 1}}),
                lambda: proxy[coll_name].delete_one({"_id": "none"}),
                lambda: proxy[coll_name].find_one_and_update({}, {"$set": {"x": 1}}),
                lambda: proxy[coll_name].bulk_write([]),
                lambda: proxy.drop_collection(coll_name),
                lambda: proxy.command({"ping": 1}),
            ):
                with self.assertRaises(ReadOnlySecurityViolation):
                    write_fn()

    def test_query_database_records_routes_across_make_sc_and_mes(self):
        make_res = query_database_records("quotes", limit=2)
        self.assertEqual(make_res["source_database"], "ERP")

        sc_res = query_database_records("purchaseorders", limit=2)
        self.assertEqual(sc_res["source_database"], "Supply Chain")

        mes_auto = query_database_records("pl_machines", limit=3)
        self.assertEqual(mes_auto["source_database"], "MES")
        self.assertGreater(mes_auto["count"], 0)

        mes_users = query_database_records("users", limit=2, database="mes")
        self.assertEqual(mes_users["source_database"], "MES")
        for u in mes_users["records"]:
            self.assertNotIn("password", u)

        blocked_sess = query_database_records("sessions", limit=2, database="mes")
        self.assertIn("restricted", blocked_sess["error"].lower())

    def test_mes_summary_tools_return_verified_data_and_handle_acl_errors(self):
        wip = get_mes_production_and_wip_summary(limit=5)
        self.assertNotIn("error", wip)
        self.assertEqual(wip["source_database"], "MES")
        self.assertGreater(wip["total_matching_projects"], 0)
        self.assertTrue(len(wip["projects"]) > 0)

        qc = get_mes_quality_and_ncr_insights(limit=5)
        self.assertNotIn("error", qc)
        self.assertEqual(qc["source_database"], "MES")
        self.assertGreater(qc["ncr_total_matching"], 0)

        res = get_mes_resources_and_inventory(resource_type="all", limit=5)
        self.assertNotIn("error", res)
        self.assertEqual(res["source_database"], "MES")
        self.assertGreater(len(res["machines"]), 0)
        self.assertGreater(len(res["raw_materials"]), 0)
        self.assertGreater(len(res["tool_assemblies"]), 0)

        for tool in MES_TOOLS:
            self.assertIn(tool, ERP_ANALYTICS_TOOLS)

        with patch("services.mes_tools.get_mes_db", side_effect=OperationFailure("user is not allowed to do action [find]")):
            acl_err = get_mes_production_and_wip_summary()
            self.assertIn("not allowed", acl_err["error"])
            self.assertIn("hint", acl_err)

    def test_a_job_looked_up_with_a_wrong_status_is_still_found_at_its_real_status(self):
        job = get_mes_production_and_wip_summary(limit=1)["projects"][0]
        wrong = "Cancelled" if job["status"] != "Cancelled" else "Dispatched"
        found = get_mes_production_and_wip_summary(project_query=job["projectId"], status=wrong, limit=3)
        self.assertIn((job["projectId"], job["status"]), [(p["projectId"], p["status"]) for p in found["projects"]])
        self.assertIn("status filter was dropped", found["status_filter_note"])
        everything = get_mes_production_and_wip_summary(project_query=job["projectId"], status="all", limit=3)
        self.assertIn(job["projectId"], [p["projectId"] for p in everything["projects"]])
        self.assertNotIn("status_filter_note", everything)

    def test_make_mongo_uri_and_legacy_erp_alias(self):
        from config import Settings, settings
        self.assertTrue(settings.MAKE_MONGO_URI)
        self.assertEqual(settings.MAKE_MONGO_URI, settings.ERP_MONGO_URI)
        legacy = Settings(_env_file=None, ERP_MONGO_URI="mongodb://localhost:27017/legacy_make", ERP_DB_NAME="legacy_make")
        self.assertEqual(legacy.MAKE_MONGO_URI, "mongodb://localhost:27017/legacy_make")
        self.assertEqual(legacy.MAKE_DB_NAME, "legacy_make")


if __name__ == "__main__":
    unittest.main()
