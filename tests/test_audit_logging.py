import asyncio
import os
import sys
import unittest
from types import SimpleNamespace
from unittest.mock import patch

from fastapi.testclient import TestClient

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from core.db import db_manager  # noqa: E402
from server import app  # noqa: E402
from services.audit_logger import audited_sse_stream  # noqa: E402


class _FakeAuditCollection:
    def __init__(self):
        self.docs = []

    async def insert_one(self, doc):
        self.docs.append(doc)
        return SimpleNamespace(inserted_id=doc.get("_id"))


class _FakeAiDb:
    def __init__(self):
        self.collections = {"audit_logs": _FakeAuditCollection()}

    def __getitem__(self, name):
        return self.collections.setdefault(name, _FakeAuditCollection())


class TestAuditLogging(unittest.TestCase):
    def test_audited_sse_stream_logs_success_and_error_to_ai_db(self):
        fake_ai_db = _FakeAiDb()
        completed_texts = []

        async def _ok_gen():
            yield 'data: {"text": "Hello ", "done": false}\n\n'
            yield 'data: {"text": "world", "done": false}\n\n'
            yield 'data: {"text": "", "done": true, "model": "gemini-3.1-flash-lite"}\n\n'

        async def _err_gen():
            yield 'data: {"error": "Upstream quota exceeded", "done": true, "model": "gemini-3.8-flash"}\n\n'

        async def _on_done(txt):
            completed_texts.append(txt)

        async def _run():
            with patch.object(db_manager, "ai_db", fake_ai_db):
                chunks_ok = [
                    c async for c in audited_sse_stream(
                        _ok_gen(),
                        user={"id": "adm_1", "email": "adm@precilayer.local"},
                        endpoint="/api/v1/ai/conversations/c1/messages",
                        conversation_id="c1",
                        on_complete=_on_done,
                    )
                ]
                chunks_err = [
                    c async for c in audited_sse_stream(
                        _err_gen(),
                        user={"id": "adm_1", "email": "adm@precilayer.local"},
                        endpoint="/api/v1/ai/conversations/c1/messages",
                    )
                ]
                return chunks_ok, chunks_err

        chunks_ok, chunks_err = asyncio.run(_run())
        self.assertEqual(len(chunks_ok), 3)
        self.assertEqual(len(chunks_err), 1)
        self.assertEqual(completed_texts, ["Hello world"])

        docs = fake_ai_db["audit_logs"].docs
        self.assertEqual(len(docs), 2)
        self.assertEqual(docs[0]["status"], "success")
        self.assertEqual(docs[0]["model"], "gemini-3.1-flash-lite")
        self.assertEqual(docs[0]["response_chars"], 11)
        self.assertEqual(docs[0]["conversation_id"], "c1")
        self.assertIsNone(docs[0]["error"])

        self.assertEqual(docs[1]["status"], "error")
        self.assertEqual(docs[1]["model"], "gemini-3.8-flash")
        self.assertIn("Upstream quota exceeded", docs[1]["error"])

    def test_startup_creates_the_audit_log_indexes(self):
        with TestClient(app) as client:
            if db_manager.ai_db is None or not hasattr(client, "portal") or client.portal is None:
                self.skipTest("AI chat database not configured")
            indexes = client.portal.call(db_manager.ai_db["audit_logs"].index_information)
            self.assertIn("user_id_1_created_at_-1", indexes)
            self.assertIn("created_at_-1", indexes)

if __name__ == "__main__":
    unittest.main()
