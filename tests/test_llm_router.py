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

from config import settings
from core.llm_router import (  # noqa: E402
    LLMRouter,
    build_bedrock_tool_config,
    _max_tokens_for,
    _round_max_tokens,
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

    def test_auto_tier_routing_uses_fast_model_for_plain_and_eng_model_for_engineering(self):
        prov, fast_cands = select_bedrock_models("Show open POs", None, None, "auto", has_media=False)
        self.assertEqual(prov, "bedrock")
        self.assertEqual(fast_cands[0], settings.BEDROCK_FAST_MODEL)

        prov2, eng_cands = select_bedrock_models("Check GD&T tolerance and CAM setup", None, None, "auto", has_media=False)
        self.assertEqual(prov2, "bedrock")
        self.assertEqual(eng_cands[0], settings.BEDROCK_ENG_MODEL)

        # records questions, and words that only contain "capa", are not engineering
        for text in ("Show open NCRs", "Which CAPAs are overdue?", "Top root causes of NCRs", "How much machine capacity is free?"):
            self.assertEqual(select_bedrock_models(text, None, None, "auto")[1][0], settings.BEDROCK_FAST_MODEL, text)

        prov3, media_cands = select_bedrock_models("Quote this drawing", None, None, "auto", has_media=True)
        self.assertEqual(prov3, "bedrock")
        self.assertEqual(media_cands[0], settings.BEDROCK_ENG_MODEL)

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

        self.assertEqual(resp.model, settings.BEDROCK_FAST_MODEL)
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
        self.assertTrue(any(e.get("done") is True and e.get("model") == settings.BEDROCK_FAST_MODEL for e in events))

    def test_an_empty_cut_before_any_lookup_asks_for_the_lookup(self):
        # Qwen, forced to call a tool, sometimes runs out of room with nothing to show; the retry must still ask for the lookup.
        # The forced round gets a short limit so that this fails fast; the retry gets the full one.
        seen, limits = [], []

        def last_user_text(messages):
            return " ".join(b.get("text", "") for b in messages[-1]["content"])

        class FakeClient:
            def converse(self, modelId, messages, system, inferenceConfig, toolConfig):
                seen.append(last_user_text(messages))
                limits.append(inferenceConfig["maxTokens"])
                if len(seen) == 1:
                    return {"stopReason": "max_tokens", "output": {"message": {"role": "assistant", "content": []}}}
                return {"stopReason": "end_turn", "output": {"message": {"role": "assistant", "content": [{"text": "Draft."}]}}}

            def converse_stream(self, modelId, messages, system, inferenceConfig, toolConfig):
                seen.append(last_user_text(messages))
                limits.append(inferenceConfig["maxTokens"])
                stop = "max_tokens" if len(seen) == 1 else "end_turn"
                text = [] if stop == "max_tokens" else [
                    {"contentBlockStart": {"contentBlockIndex": 0, "start": {}}},
                    {"contentBlockDelta": {"contentBlockIndex": 0, "delta": {"text": "Draft."}}},
                    {"contentBlockStop": {"contentBlockIndex": 0}}]
                return {"stream": [*text, {"messageStop": {"stopReason": stop}}]}

        async def stream(router):
            return [item async for item in router.generate_chat_stream(prompt="Write an email to the supplier about the late PO")]

        for run in (lambda r: asyncio.run(r.generate_chat(prompt="Write an email to the supplier about the late PO")),
                    lambda r: asyncio.run(stream(r))):
            seen.clear()
            limits.clear()
            router = LLMRouter()
            router._bedrock_client = FakeClient()
            with patch.object(router, "is_bedrock_configured", return_value=True), \
                 patch("core.llm_router.get_system_instruction_async", new=AsyncMock(return_value="sys")):
                run(router)
            self.assertEqual(len(seen), 2)
            self.assertIn("before calling any tool", seen[1])
            self.assertEqual(limits, [1024 + len("Write an email to the supplier about the late PO"), _max_tokens_for(settings.BEDROCK_FAST_MODEL)])

    def test_draft_rules_end_the_latest_message_of_every_round_and_are_never_stored(self):
        from core.intent import draft_note
        rules = draft_note("draft", "Write a breakdown report for VF2-SS: spindle overheating")
        calls = []

        class FakeClient:
            def converse(self, modelId, messages, system, inferenceConfig, toolConfig):
                calls.append(messages)
                if len(calls) == 1:
                    return {"stopReason": "max_tokens", "output": {"message": {"role": "assistant", "content": []}}}
                return {"stopReason": "end_turn", "output": {"message": {"role": "assistant", "content": [{"text": "Draft."}]}}}

        for prompt, expect_rules in (("Write a breakdown report for VF2-SS: spindle overheating", True), ("Which POs are late?", False)):
            calls.clear()
            router = LLMRouter()
            router._bedrock_client = FakeClient()
            with patch.object(router, "is_bedrock_configured", return_value=True), \
                 patch("core.llm_router.get_system_instruction_async", new=AsyncMock(return_value="sys")):
                asyncio.run(router.generate_chat(prompt=prompt))
            self.assertEqual(len(calls), 2)
            for messages in calls:
                texts = [b.get("text") for m in messages for b in m["content"]]
                self.assertEqual(texts.count(rules), 1 if expect_rules else 0, prompt)
                if expect_rules:
                    self.assertEqual(messages[-1]["content"][-1], {"text": rules})

    def test_a_challenge_to_an_earlier_answer_ends_the_latest_message_with_the_check_rule(self):
        from schemas.chat import ChatMessage
        calls = []

        class FakeClient:
            def converse(self, modelId, messages, system, inferenceConfig, toolConfig):
                calls.append(messages)
                return {"stopReason": "end_turn", "output": {"message": {"role": "assistant", "content": [{"text": "Checked."}]}}}

        challenge = "Why did you leave out 1051BA-1691? It is in final QC."
        for history, expect_rule in (([], False), ([("user", "Which jobs are in final QC?"), ("assistant", "40 jobs: ...")], True)):
            calls.clear()
            router = LLMRouter()
            router._bedrock_client = FakeClient()
            msgs = [ChatMessage(role=r, content=t) for r, t in history] + [ChatMessage(role="user", content=challenge)]
            with patch.object(router, "is_bedrock_configured", return_value=True), \
                 patch("core.llm_router.get_system_instruction_async", new=AsyncMock(return_value="sys")):
                asyncio.run(router.generate_chat(messages=msgs))
            last = calls[0][-1]["content"][-1]["text"]
            self.assertEqual(last.startswith("CHALLENGE RULES"), expect_rule, history)

    def test_a_forced_round_keeps_room_to_copy_pasted_text(self):
        program = "G01 X10.5 Y20.25 F300\n" * 400
        self.assertEqual(_round_max_tokens("qwen.qwen3-235b-a22b-2507-v1:0", True, "Check this program\n" + program), 4096)
        self.assertEqual(_round_max_tokens("qwen.qwen3-235b-a22b-2507-v1:0", True, "Check program O1001"), 1024 + 19)
        self.assertEqual(_round_max_tokens("qwen.qwen3-235b-a22b-2507-v1:0", False, "Check program O1001"), 4096)

    def test_raises_when_bedrock_unconfigured(self):
        router = LLMRouter()
        with patch.object(router, "is_bedrock_configured", return_value=False):
            with self.assertRaises(RuntimeError):
                asyncio.run(router.generate_chat(prompt="Hello"))

    def test_prompt_guardrails_and_max_tokens(self):
        from core.prompts import BASE_SYSTEM_INSTRUCTION

        for marker in ("SCOPE RESTRICTION", "NO DEMO DATA OR SQL", "CONCISE BY DEFAULT"):
            self.assertIn(marker, BASE_SYSTEM_INSTRUCTION)

        seen_configs = []

        class FakeClient:
            def converse(self, modelId, messages, system, inferenceConfig, toolConfig):
                seen_configs.append(inferenceConfig)
                return {
                    "stopReason": "end_turn",
                    "output": {"message": {"role": "assistant", "content": [{"text": "OK."}]}},
                }

        router = LLMRouter()
        router._bedrock_client = FakeClient()
        with patch.object(router, "is_bedrock_configured", return_value=True), \
             patch("core.llm_router.get_system_instruction_async", new=AsyncMock(return_value="sys")):
            asyncio.run(router.generate_chat(prompt="Check POs"))
        self.assertEqual(seen_configs[0]["maxTokens"], _max_tokens_for(settings.BEDROCK_FAST_MODEL))

    def test_get_rfq_quote_summary_assigned_sales_owner_only(self):
        from bson import ObjectId
        from services.analytics_tools import get_rfq_quote_summary

        owner_oid = ObjectId()

        class FakeCursor:
            def __init__(self, rows):
                self._rows = list(rows)

            def sort(self, *args, **kwargs):
                return self

            def limit(self, n):
                return self._rows[:n]

            def __iter__(self):
                return iter(self._rows)

        class FakeColl:
            def __init__(self, rows):
                self._rows = rows

            def count_documents(self, filt):
                return len(self._rows)

            def find(self, filt, proj=None):
                return FakeCursor(self._rows)

        fake_db = {
            "quotes": FakeColl([
                {
                    "RefId": "PIPL-Q-101",
                    "status": "sent",
                    "price1": 1250.0,
                    "myorders": False,
                    "adminOwnerId": str(owner_oid),
                    "createdAt": "2026-12-16T10:00:00",
                }
            ]),
            "users": FakeColl([
                {"_id": owner_oid, "firstName": "Ankit", "lastName": "Sharma", "email": "ankit@precilayer.com"}
            ]),
        }

        with patch("services.analytics_tools.get_analytics_db", return_value=fake_db), \
             patch("services.analytics_tools.get_org_currency", return_value={"currency": "INR", "currency_symbol": "₹"}):
            res = get_rfq_quote_summary(assigned_sales_owner_only=True)

        self.assertEqual(res["assigned_quotes_count"], 1)
        self.assertEqual(len(res["quotes"]), 1)
        self.assertEqual(res["quotes"][0]["RefId"], "PIPL-Q-101")
        self.assertEqual(res["quotes"][0]["sales_owner_name"], "Ankit Sharma")
        self.assertEqual(res["quotes"][0]["sales_owner_email"], "ankit@precilayer.com")

    def test_tool_output_truncation_and_history_bounding(self):
        from core.llm_router import _execute_tool, _normalize_bedrock_messages
        from schemas.chat import ChatMessage

        reg = {"big": lambda: {"data": "x" * 35000}}
        out = json.loads(_execute_tool(reg, "big", {}))
        self.assertTrue(out["truncated"])
        self.assertLessEqual(len(out["preview"]), 31500)

        long_hist = [
            ChatMessage(role=("user" if i % 2 == 0 else "assistant"), content=f"msg-{i}")
            for i in range(24)
        ]
        msgs, _ = _normalize_bedrock_messages(prompt=None, messages=long_hist)
        self.assertLessEqual(len(msgs), 16)
        self.assertEqual(msgs[-1]["content"][0]["text"], "msg-23")

    def test_aggregate_database_records_allowlist_and_blocks(self):
        from services.analytics_tools import aggregate_database_records

        class FakeAggColl:
            def __init__(self):
                self.last_pipeline = None

            def aggregate(self, pipeline):
                self.last_pipeline = pipeline
                return [{"_id": "Aluminum 6061-T6", "count": 12, "password": "secret"}]

        fake_coll = FakeAggColl()
        with patch("services.analytics_tools.get_analytics_db", return_value={"quotes": fake_coll}):
            res = aggregate_database_records(
                collection_name="quotes",
                pipeline_json='[{"$unwind": "$partsData"}, {"$group": {"_id": "$partsData.cncMaterial", "count": {"$sum": 1}}}, {"$sort": {"count": -1}}]',
                limit=10,
            )
            self.assertEqual(res["count"], 1)
            self.assertNotIn("password", res["results"][0])
            self.assertEqual(fake_coll.last_pipeline[-1], {"$limit": 10})

            blocked_out = aggregate_database_records("quotes", '[{"$out": "hacked"}]')
            self.assertIn("not allowed", blocked_out["error"])

            blocked_where = aggregate_database_records("quotes", '[{"$match": {"$where": "1==1"}}]')
            self.assertIn("blocked", blocked_where["error"])

            blocked_lookup = aggregate_database_records("quotes", '[{"$lookup": {"from": "sessions", "localField": "userId", "foreignField": "_id", "as": "s"}}]')
            self.assertIn("restricted", blocked_lookup["error"])

            blocked_sess = aggregate_database_records("sessions", '[{"$match": {}}]')
            self.assertIn("restricted", blocked_sess["error"])

    def test_disable_tools_omits_tool_config_in_stream(self):
        seen_kwargs = []

        class FakeNoToolStreamClient:
            def converse_stream(self, **kwargs):
                seen_kwargs.append(kwargs)
                return {
                    "stream": [
                        {"contentBlockStart": {"contentBlockIndex": 0, "start": {}}},
                        {"contentBlockDelta": {"contentBlockIndex": 0, "delta": {"text": "Independent estimate."}}},
                        {"contentBlockStop": {"contentBlockIndex": 0}},
                        {"messageStop": {"stopReason": "end_turn"}},
                    ]
                }

        async def _collect():
            router = LLMRouter()
            router._bedrock_client = FakeNoToolStreamClient()
            with patch.object(router, "is_bedrock_configured", return_value=True):
                out = []
                async for item in router.generate_chat_stream(
                    prompt="Estimate 6061 bracket",
                    system_instruction="strict independent",
                    disable_tools=True,
                ):
                    if item.startswith("data: "):
                        out.append(json.loads(item[6:].strip()))
                return out

        events = asyncio.run(_collect())
        self.assertTrue(any(e.get("text") == "Independent estimate." for e in events))
        self.assertNotIn("toolConfig", seen_kwargs[0])

    def test_failed_attempt_tokens_are_carried_into_reported_usage(self):
        calls = {"n": 0}

        class Boom(Exception):
            pass

        def _bad_stream():
            yield {"metadata": {"usage": {"inputTokens": 100, "outputTokens": 10}}}
            raise Boom("model fell over")

        class FakeClient:
            def converse_stream(self, **kwargs):
                calls["n"] += 1
                if calls["n"] == 1:
                    return {"stream": _bad_stream()}
                return {"stream": [
                    {"contentBlockStart": {"contentBlockIndex": 0, "start": {}}},
                    {"contentBlockDelta": {"contentBlockIndex": 0, "delta": {"text": "ok"}}},
                    {"contentBlockStop": {"contentBlockIndex": 0}},
                    {"messageStop": {"stopReason": "end_turn"}},
                    {"metadata": {"usage": {"inputTokens": 50, "outputTokens": 5, "cacheReadInputTokens": 30}}},
                ]}

        async def _collect():
            router = LLMRouter()
            router._bedrock_client = FakeClient()
            with patch.object(router, "is_bedrock_configured", return_value=True), \
                 patch("core.llm_router.select_bedrock_models", return_value=("bedrock", ["m1", "m2"])):
                out = []
                async for item in router.generate_chat_stream(prompt="hi", disable_tools=True):
                    if item.startswith("data: "):
                        out.append(json.loads(item[6:].strip()))
                return out

        events = asyncio.run(_collect())
        done = [e for e in events if e.get("done") is True][-1]
        self.assertEqual(done["model"], "m2")
        self.assertEqual((done["usage"]["input_tokens"], done["usage"]["output_tokens"]), (180, 15))
        running = [e["usage_so_far"] for e in events if "usage_so_far" in e]
        self.assertTrue(running)  # a stop after a finished round still has usage to audit


if __name__ == "__main__":
    unittest.main()
