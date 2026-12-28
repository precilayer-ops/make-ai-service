import json
import os
import sys
import time
from unittest import mock

import jwt

# Ensure make-ai-service directory is in sys.path
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from fastapi.testclient import TestClient  # noqa: E402
from config import settings  # noqa: E402
from core.llm_router import llm_router  # noqa: E402
from server import app  # noqa: E402


def _admin_headers() -> dict:
    """Create a signed HS256 admin Authorization header matching backend JWT_KEY."""
    if not settings.JWT_KEY:
        return {}
    token = jwt.encode(
        {
            "_id": "test_integration_admin",
            "email": "integration-test@precilayer.local",
            "userType": "admin",
            "exp": int(time.time()) + 3600,
        },
        settings.JWT_KEY,
        algorithm="HS256",
    )
    return {"Authorization": f"Bearer {token}"}


def test_root_endpoint():
    print("[1/3] Testing GET / ...")
    with TestClient(app) as client:
        res = client.get("/")
        assert res.status_code == 200, f"Expected 200, got {res.status_code}"
        data = res.json()
        assert data["service"] == "Make AI Service"
        assert "endpoints" in data
        assert data["endpoints"]["conversations"] == "/api/v1/ai/conversations"
        print("  [OK] Root endpoint passed:", data)


def test_health_endpoint():
    print("\n[2/3] Testing GET /health ...")
    with TestClient(app) as client:
        res = client.get("/health")
        assert res.status_code == 200, f"Expected 200, got {res.status_code}"
        data = res.json()
        assert data["status"] == "healthy"
        assert "services" in data
        print("  [OK] Health endpoint passed:", data)


async def _fake_stream(**_kwargs):
    """Stands in for the AI model, which charges for every call."""
    yield 'data: {"text": "Yes, on a 5-axis machine.", "done": false}\n\n'
    yield 'data: {"text": "", "done": true}\n\n'


def test_conversation_lifecycle():
    print("\n[3/3] Testing Full Conversation Lifecycle (Create, List, Rename, Stream Message, History, Delete) ...")
    headers = _admin_headers()
    with TestClient(app) as client:
        # 1. Create conversation
        create_res = client.post("/api/v1/ai/conversations", json={"title": "CNC Quote Chat"}, headers=headers)
        assert create_res.status_code == 201, f"Expected 201, got {create_res.status_code}"
        conv = create_res.json()
        conv_id = conv["id"]
        assert conv["title"] == "CNC Quote Chat"
        print(f"  [OK] Created conversation ID: {conv_id}")

        try:
            # 2. List conversations
            list_res = client.get("/api/v1/ai/conversations", headers=headers)
            assert list_res.status_code == 200
            conv_list = list_res.json()
            assert any(c["id"] == conv_id for c in conv_list)
            print(f"  [OK] Listed conversations (found {len(conv_list)} conversations)")

            # 3. Rename conversation
            rename_res = client.patch(f"/api/v1/ai/conversations/{conv_id}", json={"title": "Updated CNC Chat"}, headers=headers)
            assert rename_res.status_code == 200
            assert rename_res.json()["title"] == "Updated CNC Chat"
            print("  [OK] Renamed conversation to 'Updated CNC Chat'")

            # 4. Send message and read SSE stream
            with mock.patch.object(llm_router, "generate_chat_stream", _fake_stream):
                msg_stream_res = client.post(
                    f"/api/v1/ai/conversations/{conv_id}/messages",
                    json={"content": "Can we machine SS316 with 0.02mm tolerance?"},
                    headers=headers,
                )
            assert msg_stream_res.status_code == 200
            assert "text/event-stream" in msg_stream_res.headers.get("content-type", "")

            streamed_chunks = []
            for line in msg_stream_res.iter_lines():
                line = line.strip()
                if line.startswith("data: "):
                    streamed_chunks.append(json.loads(line[6:]))
            assert len(streamed_chunks) > 0
            print(f"  [OK] Streamed response in conversation ({len(streamed_chunks)} chunks)")

            # 5. Fetch conversation details & check persisted messages
            detail_res = client.get(f"/api/v1/ai/conversations/{conv_id}", headers=headers)
            assert detail_res.status_code == 200
            detail = detail_res.json()
            assert len(detail["messages"]) >= 2  # user message + assistant reply
            assert detail["messages"][0]["role"] == "user"
            assert detail["messages"][1]["role"] == "model"
            assert detail["messages"][1]["content"] == "Yes, on a 5-axis machine."
            print(f"  [OK] Conversation history persisted verified ({len(detail['messages'])} messages)")
        finally:
            # 6. Delete conversation cleanly even if an assertion above fails
            del_res = client.delete(f"/api/v1/ai/conversations/{conv_id}", headers=headers)
            assert del_res.status_code == 200
            print("  [OK] Conversation deleted successfully")


if __name__ == "__main__":
    print("=" * 65)
    print("RUNNING MAKE AI SERVICE INTEGRATION TEST SUITE")
    print("=" * 65)
    test_root_endpoint()
    test_health_endpoint()
    test_conversation_lifecycle()
    print("\n" + "=" * 65)
    print("ALL 3 TESTS PASSED SUCCESSFULLY!")
    print("=" * 65)
