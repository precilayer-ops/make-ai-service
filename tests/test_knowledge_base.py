import os
import sys
import tempfile
import unittest
from pathlib import Path

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from fastapi.testclient import TestClient  # noqa: E402
import jwt  # noqa: E402

from config import settings  # noqa: E402
from core import prompts  # noqa: E402
from core import knowledge_base as kb  # noqa: E402
from server import app  # noqa: E402
from services.analytics_tools import get_knowledge_reference  # noqa: E402


class TestKnowledgeBase(unittest.TestCase):
    def tearDown(self):
        kb.load_knowledge_base()

    def test_loads_all_topics_and_exposes_dynamic_index_in_system_prompt(self):
        cache = kb.reload_knowledge()
        for expected in (
            "business_rules",
            "data_dictionary",
            "lead_times_and_slas",
            "manufacturing_masters_and_processes",
            "manufacturing_standards",
            "quoting_and_pricing_policies",
        ):
            self.assertIn(expected, cache)

        ctx = kb.get_knowledge_context()
        self.assertIn("Available Knowledge Base Topics", ctx)
        self.assertIn("`lead_times_and_slas`", ctx)
        self.assertIn("`quoting_and_pricing_policies`", ctx)

        prompt = prompts.get_system_instruction()
        self.assertIn("`lead_times_and_slas`", prompt)
        self.assertIn("Speed Tiers & CNC Machining Base Lead Times", prompt)
        self.assertIn("Precilayer India Private Limited", pipl_cache_val := cache["quoting_and_pricing_policies"])
        self.assertIn("50% advance", pipl_cache_val)

    def test_search_knowledge_returns_targeted_sections_without_full_dump(self):
        result = get_knowledge_reference(query="rush anodize lead time")
        self.assertIn("lead_times_and_slas", result["available_topics"])
        self.assertIn("lead_times_and_slas", result["content"])
        self.assertLess(len(result["content"]), 8500)
        self.assertIn("may not answer the question", result["note"])  # a search can miss: general practice may still answer it
        self.assertNotIn("note", get_knowledge_reference(topic="lead_times_and_slas"))

        missing = get_knowledge_reference(topic="does_not_exist", query="lead time")
        self.assertIn("not found", missing["content"])
        self.assertIn("lead_times_and_slas", missing["content"])

    def test_instance_specific_overrides_merge_by_instance(self):
        orig_instance = settings.INSTANCE_NAME
        orig_dir = kb._KNOWLEDGE_DIR
        try:
            with tempfile.TemporaryDirectory() as tmp:
                tmp_path = Path(tmp)
                (tmp_path / "sla.md").write_text("# Shared SLA\n\n## Cutoff\nShared cutoff rule.\n", encoding="utf-8")
                (tmp_path / "pipl").mkdir()
                (tmp_path / "pipl" / "sla.md").write_text("# PIPL Override\nPIPL IST cutoff 14:00.\n", encoding="utf-8")
                (tmp_path / "ndcs").mkdir()
                (tmp_path / "ndcs" / "sla.md").write_text("# NDCS Override\nNDCS EST cutoff 14:00.\n", encoding="utf-8")

                kb._KNOWLEDGE_DIR = tmp_path
                settings.INSTANCE_NAME = "PIPL"
                pipl_cache = kb.get_knowledge_cache()
                self.assertIn("PIPL IST cutoff 14:00", pipl_cache["sla"])
                self.assertNotIn("NDCS EST cutoff 14:00", pipl_cache["sla"])

                settings.INSTANCE_NAME = "NDCS"
                ndcs_cache = kb.get_knowledge_cache()
                self.assertIn("NDCS EST cutoff 14:00", ndcs_cache["sla"])
                self.assertNotIn("PIPL IST cutoff 14:00", ndcs_cache["sla"])
        finally:
            settings.INSTANCE_NAME = orig_instance
            kb._KNOWLEDGE_DIR = orig_dir
            kb.load_knowledge_base()

    def test_knowledge_endpoints_list_and_reload(self):
        tok = jwt.encode({"_id": "kb_adm", "userType": "admin"}, settings.JWT_KEY, algorithm="HS256")
        headers = {"Authorization": f"Bearer {tok}"}

        with TestClient(app) as client:
            res = client.get("/api/v1/ai/conversations/knowledge", headers=headers)
            self.assertEqual(res.status_code, 200)
            body = res.json()
            self.assertIn("lead_times_and_slas", body["loaded_topics"])
            self.assertIn("quoting_and_pricing_policies", body["loaded_topics"])

            reload_res = client.post("/api/v1/ai/conversations/knowledge/reload", headers=headers)
            self.assertEqual(reload_res.status_code, 200)
            self.assertEqual(reload_res.json()["status"], "reloaded")
            self.assertIn("lead_times_and_slas", reload_res.json()["topics"])


if __name__ == "__main__":
    unittest.main()
