"""Unit tests for user-level token usage tracking, cost estimation, and metrics endpoint."""

from __future__ import annotations

import json
import os
import sys
import unittest
from unittest.mock import AsyncMock, MagicMock, patch

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from api.v1.metrics import get_ai_service_health, get_usage_metrics
from services.audit_logger import audited_sse_stream, estimate_cost_usd, record_audit_log


class _FakeCursor:
    def __init__(self, rows):
        self._rows = rows

    async def to_list(self, length=100):
        return list(self._rows)[:length]


class TestTokenCostAndAudit(unittest.IsolatedAsyncioTestCase):
    def test_estimate_cost_usd(self):
        # 1M input + 1M output on Nova Lite (Mumbai list price) = $0.071 + $0.284 = $0.355
        self.assertEqual(estimate_cost_usd("apac.amazon.nova-lite-v1:0", 1_000_000, 1_000_000), 0.355)
        # 10k in + 2k out on Sonnet = $0.03 + $0.03 = $0.06
        self.assertEqual(estimate_cost_usd("global.anthropic.claude-sonnet-4-6", 10_000, 2_000), 0.06)

    async def test_record_audit_log_persists_token_fields(self):
        mock_col = MagicMock()
        mock_col.insert_one = AsyncMock()
        mock_ai_db = {"audit_logs": mock_col}

        with patch("services.audit_logger.db_manager") as mock_db:
            mock_db.ai_db = mock_ai_db
            await record_audit_log(
                user={"id": "u-1", "email": "ops@precilayer.com"},
                endpoint="/api/v1/ai/conversations/c1/messages/stream",
                model="apac.amazon.nova-lite-v1:0",
                status="success",
                latency_ms=412.5,
                conversation_id="c1",
                response_chars=120,
                input_tokens=1500,
                output_tokens=300,
                total_tokens=1800,
                tool_calls_count=2,
                tool_names=["estimate_cad_part_cost", "get_cam_setup_and_tooling_advice"],
            )

        mock_col.insert_one.assert_awaited_once()
        doc = mock_col.insert_one.call_args[0][0]
        self.assertEqual(doc["user_id"], "u-1")
        self.assertEqual(doc["user_email"], "ops@precilayer.com")
        self.assertEqual(doc["input_tokens"], 1500)
        self.assertEqual(doc["output_tokens"], 300)
        self.assertEqual(doc["total_tokens"], 1800)
        self.assertEqual(doc["tool_calls_count"], 2)
        self.assertEqual(doc["tool_names"], ["estimate_cad_part_cost", "get_cam_setup_and_tooling_advice"])
        self.assertGreater(doc["estimated_cost_usd"], 0.0)

    async def test_audited_sse_stream_captures_usage_chunk(self):
        async def _fake_gen():
            yield f"data: {json.dumps({'text': 'Hello ', 'done': False})}\n\n"
            yield f"data: {json.dumps({'text': 'world', 'done': False})}\n\n"
            yield (
                "data: "
                + json.dumps(
                    {
                        "text": "",
                        "done": True,
                        "model": "apac.amazon.nova-lite-v1:0",
                        "usage": {
                            "input_tokens": 500,
                            "output_tokens": 100,
                            "total_tokens": 600,
                            "tool_calls_count": 1,
                        },
                    }
                )
                + "\n\n"
            )

        with patch("services.audit_logger.record_audit_log", new_callable=AsyncMock) as mock_rec:
            chunks = [
                c
                async for c in audited_sse_stream(
                    _fake_gen(),
                    user={"id": "u-2", "email": "eng@precilayer.com"},
                    endpoint="/api/v1/ai/conversations/c1/messages",
                )
            ]

        self.assertEqual(len(chunks), 3)
        mock_rec.assert_awaited_once()
        kwargs = mock_rec.call_args.kwargs
        self.assertEqual(kwargs["input_tokens"], 500)
        self.assertEqual(kwargs["output_tokens"], 100)
        self.assertEqual(kwargs["total_tokens"], 600)
        self.assertEqual(kwargs["tool_calls_count"], 1)


class TestUsageMetricsEndpoint(unittest.IsolatedAsyncioTestCase):
    async def test_get_usage_metrics_aggregation(self):
        totals = [
            {
                "_id": None,
                "requests": 5,
                "success_count": 4,
                "error_count": 1,
                "cancelled_count": 0,
                "input_tokens": 4000,
                "output_tokens": 1000,
                "total_tokens": 5000,
                "tool_calls_count": 3,
                "estimated_cost_usd": 0.00048,
                "avg_latency_ms": 320.5,
            }
        ]
        by_user = [
            {
                "_id": {"user_id": "u-1", "user_email": "ops@precilayer.com"},
                "requests": 5,
                "input_tokens": 4000,
                "output_tokens": 1000,
                "total_tokens": 5000,
                "tool_calls_count": 3,
                "estimated_cost_usd": 0.00048,
                "last_active_at": "2026-12-16T07:00:00",
            }
        ]
        by_model = [
            {
                "_id": "apac.amazon.nova-lite-v1:0",
                "requests": 5,
                "input_tokens": 4000,
                "output_tokens": 1000,
                "total_tokens": 5000,
                "estimated_cost_usd": 0.00048,
            }
        ]
        daily = [{"_id": "2026-12-16", "requests": 5, "total_tokens": 5000, "estimated_cost_usd": 0.00048}]
        tools = [{"_id": "estimate_cad_part_cost", "calls": 3}]

        mock_col = MagicMock()
        mock_col.aggregate.side_effect = [
            _FakeCursor(totals),
            _FakeCursor(by_user),
            _FakeCursor(by_model),
            _FakeCursor(daily),
            _FakeCursor(tools),
        ]

        with patch("api.v1.metrics.db_manager") as mock_db:
            mock_db.ai_db = {"audit_logs": mock_col}
            res = await get_usage_metrics(
                days=30,
                user_email=None,
                current_user={"id": "u-1", "email": "ops@precilayer.com"},
            )

        self.assertEqual(res["status"], "ok")
        self.assertEqual(res["totals"]["total_tokens"], 5000)
        self.assertEqual(res["totals"]["success_rate_pct"], 80.0)
        self.assertEqual(res["totals"]["error_count"], 1)
        self.assertEqual(res["by_user"][0]["user_email"], "ops@precilayer.com")
        self.assertEqual(res["by_model"][0]["model"], "apac.amazon.nova-lite-v1:0")
        self.assertEqual(res["daily_trend"][0]["date"], "2026-12-16")
        self.assertEqual(res["top_tools"][0]["tool"], "estimate_cad_part_cost")

    async def test_get_ai_service_health(self):
        with patch("api.v1.metrics.db_manager") as mock_db, patch(
            "api.v1.metrics.llm_router.is_bedrock_configured", return_value=True
        ):
            mock_db.erp_db = object()
            mock_db.sc_db = object()
            mock_db.mes_db = object()
            mock_db.ai_db = object()
            res = await get_ai_service_health(current_user={"id": "u-1", "email": "ops@precilayer.com"})
        self.assertEqual(res["status"], "healthy")
        self.assertEqual(res["services"]["bedrock_api"], "configured")


if __name__ == "__main__":
    unittest.main()


class UsageGapTests(unittest.TestCase):
    def test_gpt_oss_priced_at_aws_rate(self):
        self.assertEqual(estimate_cost_usd("openai.gpt-oss-120b-1:0", 1_000_000, 1_000_000), 0.89)

    def test_cache_tokens_counted_as_input(self):
        from core.llm_router import _add_usage, _new_usage
        t = _new_usage()
        _add_usage(t, {"inputTokens": 10, "outputTokens": 5, "cacheReadInputTokens": 100, "cacheWriteInputTokens": 20})
        self.assertEqual((t["input_tokens"], t["output_tokens"], t["total_tokens"]), (130, 5, 135))
