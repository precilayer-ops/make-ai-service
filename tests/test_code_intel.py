import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from core.llm_router import build_bedrock_tool_config
from services.analytics_tools import ERP_ANALYTICS_TOOLS
from services.code_intel import find_in_code, read_code_file
from services import codebase_tools as ct


def _make_repo(tmp: str) -> Path:
    repo = Path(tmp) / "erp-make-backend"
    (repo / "controllers").mkdir(parents=True)
    (repo / "node_modules" / "x").mkdir(parents=True)
    (repo / "controllers" / "milestoneController.js").write_text(
        "// Complete a milestone\nexports.completeMilestone = async (req, res) => {\n  milestone.status = 'Completed';\n};\n"
        "const password = 'hunter2';\n", encoding="utf-8")
    (repo / "controllers" / "invoiceController.js").write_text("exports.sendInvoice = () => {}\n", encoding="utf-8")
    (repo / "node_modules" / "x" / "milestone.js").write_text("milestone milestone milestone", encoding="utf-8")
    (repo / ".env").write_text("milestone=SECRET", encoding="utf-8")
    return repo


class TestCodeIntel(unittest.TestCase):
    def test_find_ranks_relevant_file_first_and_skips_blocked(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = _make_repo(tmp)
            with patch.dict(os.environ, {"CODEBASE_SEARCH_ROOTS": str(repo)}):
                res = find_in_code("complete milestone")
        files = [r["file"] for r in res["results"]]
        self.assertEqual(files[0], "controllers/milestoneController.js")
        self.assertFalse(any("node_modules" in f or f == ".env" for f in files))
        self.assertIn("completeMilestone", res["results"][0]["matches"][0]["snippet"])

    def test_read_file_numbers_lines_redacts_and_blocks_escape(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = _make_repo(tmp)
            with patch.dict(os.environ, {"CODEBASE_SEARCH_ROOTS": str(repo)}):
                ok = read_code_file("controllers/milestoneController.js", repo="make-backend", start_line=2, max_lines=2)
                full = read_code_file("controllers/milestoneController.js")
                esc = read_code_file("../secret.js")
                env = read_code_file(".env")
        self.assertEqual(ok["status"], "ok")
        self.assertTrue(ok["content"].startswith("2: exports.completeMilestone"))
        self.assertEqual(ok["next_start_line"], 4)
        self.assertNotIn("hunter2", full["content"])
        self.assertEqual(esc["status"], "error")
        self.assertEqual(env["status"], "error")

    def test_branch_folders_resolve_to_environment_copy(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp) / "erp-make-backend"
            for b in ("dev-pipl-deploy", "prod-pipl-deploy", "feature-x"):
                (repo / b / "controllers").mkdir(parents=True)
            self.assertEqual(ct._resolve_branch_dir(repo).name, "dev-pipl-deploy")
            (repo / "package.json").write_text("{}", encoding="utf-8")
            self.assertEqual(ct._resolve_branch_dir(repo), repo)

    def test_tool_schema_uses_docstring_descriptions_and_real_types(self):
        cfg, reg = build_bedrock_tool_config(ERP_ANALYTICS_TOOLS)
        self.assertIn("find_in_code", reg)
        self.assertIn("read_code_file", reg)
        spec = next(t["toolSpec"] for t in cfg["tools"] if t["toolSpec"]["name"] == "find_in_code")
        props = spec["inputSchema"]["json"]["properties"]
        self.assertEqual(props["limit"]["type"], "integer")
        self.assertIn("Feature or concept words", props["query"]["description"])


if __name__ == "__main__":
    unittest.main()
