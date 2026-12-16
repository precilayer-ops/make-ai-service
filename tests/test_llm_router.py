import asyncio
import json
import os
import sys
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from core.llm_router import (  # noqa: E402
    LLMRouter,
    build_bedrock_tool_config,
    select_bedrock_models,
)
from schemas.chat import ChatResponse  # noqa: E402
from services.analytics_tools import ERP_ANALYTICS_TOOLS  # noqa: E402


class TestBedrockLLMRouter(unittest.TestCase):
    def test_tool_config_includes_make_sc_mes_and_cad_tools(self):
        cfg, reg = build_bedrock_tool_config(ERP_ANALYTICS_TOOLS)
        self.assertGreaterEqual(len(cfg["tools"]), 10)
        for expected in (
            "get_customer_order_rankings",
            "get_purchase_order_summary",
            "get_mes_production_and_wip_summary",
            "get_mes_quality_and_ncr_insights",
            "estimate_cad_part_cost",
            "query_database_records",
        ):
            self.assertIn(expected, reg)

    def test_auto_tier_routing_selects_haiku_for_fast_and_sonnet_for_engineering(self):
        prov, fast_cands = select_bedrock_models("Show open POs", None, None, "auto", has_media=False)
        self.assertEqual(prov, "bedrock")
        self.assertEqual(fast_cands[0], "in.anthropic.claude-haiku-4-5-20251001-v1:0")

        prov2, eng_cands = select_bedrock_models("Check GD&T tolerance and CAM setup", None, None, "auto", has_media=False)
        self.assertEqual(prov2, "bedrock")
        self.assertEqual(eng_cands[0], "global.anthropic.claude-sonnet-4-6")

        prov3, media_cands = select_bedrock_models("Quote this drawing", None, None, "auto", has_media=True)
        self.assertEqual(prov3, "bedrock")
        self.assertEqual(media_cands[0], "global.anthropic.claude-sonnet-4-6")

        prov_g, _ = select_bedrock_models("Hi", None, "gemini-3.8-flash", "auto", has_media=False)
        self.assertEqual(prov_g, "gemini")

    def test_bedrock_converse_executes_tool_call_and_returns_answer(self):
        calls = []

        class FakeBedrockRuntime:
            def converse(self, modelId, messages, system, inferenceConfig, toolConfig):
                calls.append((modelId, len(messages)))
                if len(calls) == 1:
                    return {
                        "stopReason": "tool_use",
                        "output": {
                            "message": {
                                "role": "assistant",
                                "content": [
                                    {"toolUse": {"toolUseId": "tu_1", "name": "get_mes_production_and_wip_summary", "input": {"limit": 1}}}
                                ],
                            }
                        },
                    }
                return {
                    "stopReason": "end_turn",
                    "output": {
                        "message": {
                            "role": "assistant",
                            "content": [{"text": "MES WIP check completed."}],
                        }
                    },
                }

        router = LLMRouter()
        router._bedrock_client = FakeBedrockRuntime()
        with patch.object(router, "is_bedrock_configured", return_value=True), \
             patch("core.llm_router.get_system_instruction_async", new=AsyncMock(return_value="sys")), \
             patch("core.llm_router._execute_tool", return_value='{"total_matching_projects": 827}'):
            resp = asyncio.run(router.generate_chat(prompt="Check WIP status on VMC-1"))

        self.assertEqual(resp.model, "in.anthropic.claude-haiku-4-5-20251001-v1:0")
        self.assertIn("MES WIP check completed.", resp.text)
        self.assertEqual(len(calls), 2)

    def test_bedrock_converse_stream_handles_tool_use_and_streams_sse(self):
        round_num = {"n": 0}

        class FakeStreamClient:
            def converse_stream(self, modelId, messages, system, inferenceConfig, toolConfig):
                round_num["n"] += 1
                if round_num["n"] == 1:
                    return {
                        "stream": [
                            {"contentBlockStart": {"contentBlockIndex": 0, "start": {"toolUse": {"toolUseId": "tu_s1", "name": "get_purchase_order_summary"}}}},
                            {"contentBlockDelta": {"contentBlockIndex": 0, "delta": {"toolUse": {"input": "{}"}}}},
                            {"contentBlockStop": {"contentBlockIndex": 0}},
                            {"messageStop": {"stopReason": "tool_use"}},
                        ]
                    }
                return {
                    "stream": [
                        {"contentBlockStart": {"contentBlockIndex": 0, "start": {}}},
                        {"contentBlockDelta": {"contentBlockIndex": 0, "delta": {"text": "Found open POs."}}},
                        {"contentBlockStop": {"contentBlockIndex": 0}},
                        {"messageStop": {"stopReason": "end_turn"}},
                    ]
                }

        async def _collect():
            router = LLMRouter()
            router._bedrock_client = FakeStreamClient()
            with patch.object(router, "is_bedrock_configured", return_value=True), \
                 patch("core.llm_router.get_system_instruction_async", new=AsyncMock(return_value="sys")), \
                 patch("core.llm_router._execute_tool", return_value='{"total_pos": 6}'):
                out = []
                async for item in router.generate_chat_stream(prompt="Show open POs"):
                    if item.startswith("data: "):
                        out.append(json.loads(item[6:].strip()))
                return out

        events = asyncio.run(_collect())
        self.assertTrue(any(e.get("text") == "Found open POs." for e in events))
        self.assertTrue(any(e.get("done") is True and e.get("model") == "in.anthropic.claude-haiku-4-5-20251001-v1:0" for e in events))

    def test_falls_back_to_gemini_when_bedrock_unconfigured(self):
        router = LLMRouter()
        mock_resp = ChatResponse(text="Gemini fallback", model="gemini-3.1-flash-lite", finish_reason="STOP", latency_ms=10.0, instance="PIPL")
        with patch.object(router, "is_bedrock_configured", return_value=False), \
             patch("core.llm_router.gemini_manager.generate_chat", new=AsyncMock(return_value=mock_resp)):
            resp = asyncio.run(router.generate_chat(prompt="Hello"))
        self.assertEqual(resp.text, "Gemini fallback")


if __name__ == "__main__":
    unittest.main()
