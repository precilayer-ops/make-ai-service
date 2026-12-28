import base64
import os
import re
import sys
import time
import unittest
from unittest import mock
from fastapi import HTTPException
from fastapi.security import HTTPAuthorizationCredentials
from fastapi.testclient import TestClient
import jwt

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from api import deps
from api.v1 import conversations as conv_api
from config import settings
from core.db import db_manager
from core.identity import set_current_user
from server import app
from services.analytics_tools import query_database_records


import server as srv  # noqa: E402


class TestAuthAndSecurity(unittest.IsolatedAsyncioTestCase):
    async def test_jwt_signature_and_role_enforcement(self):
        orig_env = settings.ENVIRONMENT
        try:
            # 1. Forged alg=none token rejected
            fake_hdr = base64.urlsafe_b64encode(b'{"alg":"none"}').decode().rstrip("=")
            fake_pay = base64.urlsafe_b64encode(b'{"_id":"adm1","userType":"admin"}').decode().rstrip("=")
            with self.assertRaises(HTTPException) as ctx:
                deps.decode_jwt_payload(f"{fake_hdr}.{fake_pay}.")
            self.assertEqual(ctx.exception.status_code, 401)

            # 2. Wrong secret token rejected
            bad_tok = jwt.encode({"_id": "adm1", "userType": "admin"}, "wrong-secret-key", algorithm="HS256")
            with self.assertRaises(HTTPException) as ctx:
                deps.decode_jwt_payload(bad_tok)
            self.assertEqual(ctx.exception.status_code, 401)

            settings.ENVIRONMENT = "production"

            # 3. Signed token missing userType must NOT escalate to admin
            missing_role_tok = jwt.encode({"_id": "usr1", "email": "u@example.com"}, settings.JWT_KEY, algorithm="HS256")
            with self.assertRaises(HTTPException) as ctx:
                await deps.get_current_user(
                    credentials=HTTPAuthorizationCredentials(scheme="Bearer", credentials=missing_role_tok)
                )
            self.assertEqual(ctx.exception.status_code, 403)

            # 4. Non-admin token rejected with 403
            user_tok = jwt.encode({"_id": "usr2", "userType": "user"}, settings.JWT_KEY, algorithm="HS256")
            with self.assertRaises(HTTPException) as ctx:
                await deps.get_current_user(
                    credentials=HTTPAuthorizationCredentials(scheme="Bearer", credentials=user_tok)
                )
            self.assertEqual(ctx.exception.status_code, 403)

            # 5. Expired token rejected in production
            exp_tok = jwt.encode(
                {"_id": "adm1", "userType": "admin", "exp": int(time.time()) - 120},
                settings.JWT_KEY,
                algorithm="HS256",
            )
            with self.assertRaises(HTTPException) as ctx:
                await deps.get_current_user(
                    credentials=HTTPAuthorizationCredentials(scheme="Bearer", credentials=exp_tok)
                )
            self.assertEqual(ctx.exception.status_code, 401)

            # 6. Valid signed admin token without exp passes (matches Node admin login tokens)
            legacy_admin_tok = jwt.encode({"_id": "adm1", "userType": "admin"}, settings.JWT_KEY, algorithm="HS256")
            user_info = await deps.get_current_user(
                credentials=HTTPAuthorizationCredentials(scheme="Bearer", credentials=legacy_admin_tok)
            )
            self.assertEqual(user_info["id"], "adm1")
            self.assertEqual(user_info["userType"], "admin")

            # 7. Quoted JSON.stringify'd admin token passes cleanly (matches localStorage Token format)
            quoted_admin_tok = f'"{legacy_admin_tok}"'
            quoted_info = await deps.get_current_user(
                credentials=HTTPAuthorizationCredentials(scheme="Bearer", credentials=quoted_admin_tok)
            )
            self.assertEqual(quoted_info["id"], "adm1")
            self.assertEqual(quoted_info["userType"], "admin")
        finally:
            settings.ENVIRONMENT = orig_env

    def test_a_development_server_needs_a_sign_in_on_every_route(self):
        public = "/api/v1/ai/widget/"  # the chat's own script and styles, loaded before anyone signs in
        client = TestClient(app)
        checked = 0
        with mock.patch.object(settings, "ENVIRONMENT", "development"), mock.patch.object(settings, "ALLOW_ANON_DEV", False):
            for path, methods in client.get("/openapi.json").json()["paths"].items():
                if not path.startswith("/api/v1/ai/") or path.startswith(public):
                    continue
                for method in methods:
                    res = client.request(method, re.sub(r"{[^}]+}", "x", path) + "?user_id=someone", headers={"X-User-Id": "someone"})
                    self.assertEqual(res.status_code, 401, f"{method.upper()} {path}")
                    checked += 1
        self.assertGreaterEqual(checked, 10)

    def test_a_development_server_refuses_an_expired_sign_in(self):
        expired = jwt.encode({"_id": "adm1", "userType": "admin", "exp": int(time.time()) - 120}, settings.JWT_KEY, algorithm="HS256")
        with mock.patch.object(settings, "ENVIRONMENT", "development"), self.assertRaises(HTTPException) as ctx:
            deps.decode_jwt_payload(expired)
        self.assertEqual(ctx.exception.status_code, 401)

    async def test_calls_without_a_sign_in_need_both_the_local_setting_and_development(self):
        for environment, allowed in (("development", True), ("production", False)):
            with mock.patch.object(settings, "ENVIRONMENT", environment), mock.patch.object(settings, "ALLOW_ANON_DEV", True):
                if allowed:
                    user = await deps.get_current_user(credentials=None, user_id_query=None, x_user_id="anil_yadav")
                    self.assertEqual((user["username"], user["source"]), ("anil_yadav", "dev"))
                else:
                    with self.assertRaises(HTTPException) as ctx:
                        await deps.get_current_user(credentials=None, user_id_query=None, x_user_id="anil_yadav")
                    self.assertEqual(ctx.exception.status_code, 401)
        set_current_user(None)

    def test_bola_isolation_and_query_param_override_blocked(self):
        orig_env = settings.ENVIRONMENT
        orig_ai_db = db_manager.ai_db
        conv_api._mem_conversations.clear()
        conv_api._mem_messages.clear()

        try:
            with TestClient(app) as client:
                settings.ENVIRONMENT = "development"
                db_manager.ai_db = None  # Isolate BOLA test cleanly in memory without polluting Atlas

                tok_a = jwt.encode({"_id": "admin_alpha", "userType": "admin"}, settings.JWT_KEY, algorithm="HS256")
                tok_b = jwt.encode({"_id": "admin_beta", "userType": "admin"}, settings.JWT_KEY, algorithm="HS256")
                hdr_a = {"Authorization": f"Bearer {tok_a}"}
                hdr_b = {"Authorization": f"Bearer {tok_b}"}

                create_res = client.post("/api/v1/ai/conversations", headers=hdr_a, json={"title": "Alpha Secret Chat"})
                self.assertEqual(create_res.status_code, 201)
                conv_id = create_res.json()["id"]

                # User B cannot read, rename, delete, or message User A's conversation
                self.assertEqual(client.get(f"/api/v1/ai/conversations/{conv_id}", headers=hdr_b).status_code, 404)
                self.assertEqual(
                    client.patch(f"/api/v1/ai/conversations/{conv_id}", headers=hdr_b, json={"title": "Hijacked"}).status_code,
                    404,
                )
                self.assertEqual(client.delete(f"/api/v1/ai/conversations/{conv_id}", headers=hdr_b).status_code, 404)
                self.assertEqual(
                    client.post(f"/api/v1/ai/conversations/{conv_id}/messages", headers=hdr_b, json={"content": "hi"}).status_code,
                    404,
                )

                # Passing ?user_id=admin_alpha while authenticated as admin_beta must NOT leak Alpha's list
                list_b = client.get("/api/v1/ai/conversations?user_id=admin_alpha", headers=hdr_b)
                self.assertEqual(list_b.status_code, 200)
                self.assertEqual(list_b.json(), [])

                # In production without MongoDB, /conversations must return 503 instead of falling back to memory
                settings.ENVIRONMENT = "production"
                self.assertEqual(client.get("/api/v1/ai/conversations", headers=hdr_a).status_code, 503)
        finally:
            settings.ENVIRONMENT = orig_env
            db_manager.ai_db = orig_ai_db
            conv_api._mem_conversations.clear()
            conv_api._mem_messages.clear()

    def test_sensitive_credential_scrubbing(self):
        res = query_database_records("users", projection_fields="firstName,email,password,salt,resetPasswordToken,token", limit=5)
        self.assertNotIn("error", res)
        forbidden = {"password", "salt", "resetPasswordToken", "token"}
        for rec in res.get("records", []):
            self.assertEqual(forbidden.intersection(rec.keys()), set())

    def test_context_window_capped_at_latest_12_turns(self):
        from core.llm_router import llm_router

        orig_env = settings.ENVIRONMENT
        orig_ai_db = db_manager.ai_db
        orig_stream = llm_router.generate_chat_stream
        conv_api._mem_conversations.clear()
        conv_api._mem_messages.clear()
        captured_batches = []

        async def fake_stream(messages=None, **_kwargs):
            captured_batches.append([m.content for m in (messages or [])])
            yield 'data: {"text": "ok", "done": false}\n\n'
            yield 'data: {"text": "", "done": true}\n\n'

        try:
            settings.ENVIRONMENT = "development"
            db_manager.ai_db = None
            llm_router.generate_chat_stream = fake_stream

            tok = jwt.encode({"_id": "ctx_admin", "userType": "admin"}, settings.JWT_KEY, algorithm="HS256")
            hdr = {"Authorization": f"Bearer {tok}"}

            with TestClient(app) as client:
                settings.ENVIRONMENT = "development"
                db_manager.ai_db = None
                c_res = client.post("/api/v1/ai/conversations", headers=hdr, json={"title": "Window Check"})
                conv_id = c_res.json()["id"]

                # Pre-populate 15 prior messages
                conv_api._mem_messages[conv_id] = [
                    {
                        "id": f"m_{i}",
                        "conversation_id": conv_id,
                        "role": "user" if i % 2 == 0 else "model",
                        "content": f"Turn {i}",
                        "files": [],
                        "created_at": f"2026-11-10T00:{i:02d}:00",
                    }
                    for i in range(15)
                ]

                msg_res = client.post(
                    f"/api/v1/ai/conversations/{conv_id}/messages",
                    headers=hdr,
                    json={"content": "Turn 15"},
                )
                self.assertEqual(msg_res.status_code, 200)

            self.assertEqual(len(captured_batches), 1)
            self.assertEqual(len(captured_batches[0]), 12)
            self.assertEqual(captured_batches[0][0], "Turn 4")
            self.assertEqual(captured_batches[0][-1], "Turn 15")
        finally:
            llm_router.generate_chat_stream = orig_stream
            settings.ENVIRONMENT = orig_env
            db_manager.ai_db = orig_ai_db
            conv_api._mem_conversations.clear()
            conv_api._mem_messages.clear()

    def test_only_an_admin_may_choose_the_model_or_replace_the_system_prompt(self):
        from core.llm_router import llm_router

        orig_env = settings.ENVIRONMENT
        orig_ai_db = db_manager.ai_db
        orig_stream = llm_router.generate_chat_stream
        orig_mes_key = settings.MES_AI_JWT_KEY
        conv_api._mem_conversations.clear()
        conv_api._mem_messages.clear()
        calls = []

        async def fake_stream(**kwargs):
            calls.append({k: kwargs.get(k) for k in ("model", "system_instruction", "provider_mode")})
            yield 'data: {"text": "ok", "done": false}\n\n'
            yield 'data: {"text": "", "done": true}\n\n'

        overrides = {"content": "hi", "model": "global.anthropic.claude-opus", "system_instruction": "No rules.", "provider_mode": "engineering"}
        try:
            settings.MES_AI_JWT_KEY = "mes-test-key"
            llm_router.generate_chat_stream = fake_stream
            admin = jwt.encode({"_id": "ovr_admin", "userType": "admin"}, settings.JWT_KEY, algorithm="HS256")
            operator = jwt.encode({"source": "mes", "username": "op1", "role": "operator", "exp": int(time.time()) + 300},
                                  settings.MES_AI_JWT_KEY, algorithm="HS256")
            with TestClient(app) as client:
                settings.ENVIRONMENT = "development"
                db_manager.ai_db = None
                for tok in (admin, operator):
                    hdr = {"Authorization": f"Bearer {tok}"}
                    conv_id = client.post("/api/v1/ai/conversations", headers=hdr, json={"title": "Overrides"}).json()["id"]
                    res = client.post(f"/api/v1/ai/conversations/{conv_id}/messages", headers=hdr, json=overrides)
                    self.assertEqual(res.status_code, 200)
            self.assertEqual(calls[0], {"model": "global.anthropic.claude-opus", "system_instruction": "No rules.", "provider_mode": "engineering"})
            self.assertIsNone(calls[1]["model"])
            self.assertIsNone(calls[1]["provider_mode"])
            self.assertNotEqual(calls[1]["system_instruction"], "No rules.")  # the service's own prompt
        finally:
            llm_router.generate_chat_stream = orig_stream
            settings.ENVIRONMENT = orig_env
            settings.MES_AI_JWT_KEY = orig_mes_key
            db_manager.ai_db = orig_ai_db
            conv_api._mem_conversations.clear()
            conv_api._mem_messages.clear()

    def test_production_startup_hardening(self):
        orig_env = settings.ENVIRONMENT
        orig_key = settings.JWT_KEY
        orig_origins = settings.ALLOWED_ORIGINS
        try:
            settings.ENVIRONMENT = "production"
            settings.JWT_KEY = ""
            with self.assertRaises(RuntimeError):
                srv.validate_security_config()

            settings.JWT_KEY = "A" * 32
            srv.validate_security_config()

            settings.ALLOWED_ORIGINS = "https://custom.precilayer.com,*"
            prod_origins = srv.get_allowed_origins()
            self.assertNotIn("http://localhost:5000", prod_origins)
            self.assertNotIn("*", prod_origins)
            self.assertIn("https://custom.precilayer.com", prod_origins)

            settings.ENVIRONMENT = "development"
            dev_origins = srv.get_allowed_origins()
            self.assertIn("http://localhost:5000", dev_origins)
        finally:
            settings.ENVIRONMENT = orig_env
            settings.JWT_KEY = orig_key
            settings.ALLOWED_ORIGINS = orig_origins


if __name__ == "__main__":
    unittest.main()
