"""Unit and security tests for allowlisted read-only codebase search & PM2 log tools."""

from __future__ import annotations

import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from services.analytics_tools import ERP_ANALYTICS_TOOLS
from services.codebase_tools import read_pm2_logs, search_codebase


class TestCodebaseToolsRegistration(unittest.TestCase):
    def test_tools_registered(self):
        names = {fn.__name__ for fn in ERP_ANALYTICS_TOOLS}
        self.assertIn("search_codebase", names)
        self.assertIn("read_pm2_logs", names)


class TestSearchCodebaseSecurity(unittest.TestCase):
    def test_blocks_env_pem_node_modules_and_redacts_inline_secrets(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp) / "sample-app"
            (repo / "src").mkdir(parents=True)
            (repo / "node_modules" / "pkg").mkdir(parents=True)

            # Allowed source file with an accidental secret string
            (repo / "src" / "quoteRule.js").write_text(
                "function isManualReviewRequired(cost) {\n"
                "  const uri = 'mongodb+srv://admin:SuperSecret@cluster.mongodb.net/db';\n"
                "  const key = 'AKIA1234567890ABCDEF';\n"
                "  return cost > 2000;\n"
                "}\n",
                encoding="utf-8",
            )
            # Blocked sensitive/excluded files containing the same query token
            (repo / ".env").write_text("isManualReviewRequired=SUPER_SECRET_ENV_VALUE\n", encoding="utf-8")
            (repo / ".env.development").write_text("isManualReviewRequired=DEV_SECRET\n", encoding="utf-8")
            (repo / "server.pem").write_text("isManualReviewRequired PRIVATE KEY\n", encoding="utf-8")
            (repo / "node_modules" / "pkg" / "index.js").write_text("isManualReviewRequired\n", encoding="utf-8")

            with patch.dict(os.environ, {"CODEBASE_SEARCH_ROOTS": str(repo)}):
                res = search_codebase("isManualReviewRequired")

            self.assertEqual(res["status"], "ok")
            self.assertEqual(res["match_count"], 1)
            self.assertEqual(res["matches"][0]["file"], "src/quoteRule.js")
            snippet = res["matches"][0]["snippet"]
            self.assertNotIn("SuperSecret", snippet)
            self.assertNotIn("AKIA1234567890ABCDEF", snippet)
            self.assertIn("mongodb://<REDACTED>", snippet)
            self.assertIn("<AWS_KEY_REDACTED>", snippet)

    def test_file_path_filter_narrows_to_target_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp) / "sample-app"
            (repo / "controllers").mkdir(parents=True)
            (repo / "controllers" / "commanController.js").write_text("const rule = 'manualReviewGate';\n", encoding="utf-8")
            (repo / "controllers" / "other.js").write_text("const rule = 'manualReviewGate';\n", encoding="utf-8")

            with patch.dict(os.environ, {"CODEBASE_SEARCH_ROOTS": str(repo)}):
                res = search_codebase("manualReviewGate", file_path="commanController.js")

            self.assertEqual(res["status"], "ok")
            self.assertEqual(res["match_count"], 1)
            self.assertEqual(res["matches"][0]["file"], "controllers/commanController.js")

    def test_pagination_offset_and_has_more(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp) / "sample-app"
            (repo / "src").mkdir(parents=True)
            for idx in range(5):
                (repo / "src" / f"file_{idx}.js").write_text("const targetSymbol = true;\n", encoding="utf-8")

            with patch.dict(os.environ, {"CODEBASE_SEARCH_ROOTS": str(repo)}):
                page1 = search_codebase("targetSymbol", limit=3, offset=0)
                page2 = search_codebase("targetSymbol", limit=3, offset=page1["next_offset"])

            self.assertTrue(page1["has_more"])
            self.assertEqual(page1["next_offset"], 3)
            self.assertEqual(page1["match_count"], 3)
            self.assertFalse(page2["has_more"])
            self.assertIsNone(page2["next_offset"])
            self.assertEqual(page2["match_count"], 2)

    def test_rejects_short_or_traversal_query(self):
        self.assertEqual(search_codebase("a")["status"], "error")
        self.assertEqual(search_codebase("../.env")["status"], "error")


class TestReadPm2LogsSecurity(unittest.TestCase):
    def test_tail_filter_and_secret_redaction(self):
        with tempfile.TemporaryDirectory() as tmp:
            log_dir = Path(tmp)
            err_log = log_dir / "dev-make-ai-backend-pipl-error.log"
            out_log = log_dir / "dev-make-ai-backend-pipl-out.log"

            err_lines = [f"line {i}: normal error" for i in range(1, 61)]
            err_lines.append("ERROR connecting mongodb+srv://user:pass123@atlas.net/db with Bearer eyJhbGciOi.abc.def")
            err_log.write_text("\n".join(err_lines) + "\n", encoding="utf-8")
            out_log.write_text("INFO server started\n", encoding="utf-8")

            with patch.dict(os.environ, {"PM2_LOG_DIR": str(log_dir)}):
                res = read_pm2_logs(process_name="dev-make-ai-backend-pipl", log_type="error", lines=5)

            self.assertEqual(res["status"], "ok")
            self.assertEqual(res["matched_files"], ["dev-make-ai-backend-pipl-error.log"])
            lines = res["entries"][0]["lines"]
            self.assertEqual(len(lines), 5)
            joined = "\n".join(lines)
            self.assertNotIn("pass123", joined)
            self.assertNotIn("eyJhbGciOi", joined)
            self.assertIn("mongodb://<REDACTED>", joined)
            self.assertIn("Bearer <REDACTED>", joined)

    def test_rejects_path_traversal(self):
        res = read_pm2_logs(process_name="../etc/passwd")
        self.assertEqual(res["status"], "error")


if __name__ == "__main__":
    unittest.main()
