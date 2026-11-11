import asyncio
import os
import sys
import time
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from fastapi.testclient import TestClient
import jwt

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from config import settings  # noqa: E402
from core.db import db_manager  # noqa: E402
from schemas.chat import ChatResponse  # noqa: E402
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
                        endpoint="/api/v1/ai/chat/stream",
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

    def test_chat_endpoint_records_audit_and_startup_indexes_exist(self):
        fake_ai_db = _FakeAiDb()
        tok = jwt.encode(
            {"_id": "audit_adm", "email": "audit@precilayer.local", "userType": "admin", "exp": int(time.time()) + 300},
            settings.JWT_KEY,
            algorithm="HS256",
        )
        headers = {"Authorization": f"Bearer {tok}"}
        mocked_resp = ChatResponse(
            text="Milling speed checked.",
            model="gemini-3.1-flash-lite",
            finish_reason="STOP",
            latency_ms=42.5,
            instance=settings.INSTANCE_NAME,
        )

        with TestClient(app) as client:
            if db_manager.ai_db is not None and hasattr(client, "portal") and client.portal is not None:
                indexes = client.portal.call(db_manager.ai_db["audit_logs"].index_information)
                self.assertIn("user_id_1_created_at_-1", indexes)
                self.assertIn("created_at_-1", indexes)

            real_ai_db = db_manager.ai_db
            try:
                db_manager.ai_db = fake_ai_db
                with patch("api.v1.chat.gemini_manager.generate_chat", new=AsyncMock(return_value=mocked_resp)):
                    res = client.post("/api/v1/ai/chat", json={"prompt": "Speed?"}, headers=headers)
                self.assertEqual(res.status_code, 200)
                docs = fake_ai_db["audit_logs"].docs
                self.assertEqual(len(docs), 1)
                self.assertEqual(docs[0]["user_id"], "audit_adm")
                self.assertEqual(docs[0]["endpoint"], "/api/v1/ai/chat")
                self.assertEqual(docs[0]["status"], "success")
                self.assertEqual(docs[0]["model"], "gemini-3.1-flash-lite")
                self.assertEqual(docs[0]["latency_ms"], 42.5)
            finally:
                db_manager.ai_db = real_ai_db


if __name__ == "__main__":
    unittest.main()
