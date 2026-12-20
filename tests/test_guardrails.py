import asyncio
import json
import os
import sys
import unittest
from unittest.mock import AsyncMock, patch

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from core.guardrails import OUT_OF_SCOPE_REPLY, is_out_of_scope, should_force_tool
from core.llm_router import LLMRouter, _max_tokens_for, _tool_config_for
from services.codebase_tools import _repo_key


class TestScopeGuard(unittest.TestCase):
    def test_general_coding_and_off_topic_are_refused(self):
        for text in (
            "write a python function to sort a list",
            "give me a javascript snippet for debounce",
            "tell me a joke",
            "what is the weather today",
            "debug my react code",
        ):
            self.assertTrue(is_out_of_scope(text), text)

    def test_manufacturing_and_app_questions_stay_in_scope(self):
        for text in (
            "write me a nc program for the haas vf2",
            "what is the milestone module in the sales order page",
            "give me the g-code for drilling 3 holes",
            "explain how quote pricing is calculated in the code",
            "which suppliers have overdue purchase orders",
        ):
            self.assertFalse(is_out_of_scope(text), text)

    def test_force_tool_only_for_real_questions(self):
        self.assertTrue(should_force_tool("what is the milestone module in the erp"))
        self.assertFalse(should_force_tool("thanks"))
        self.assertFalse(should_force_tool("show that as a table"))
        self.assertFalse(should_force_tool("write a python function to sort a list"))


class TestRouterGuardrails(unittest.TestCase):
    def test_out_of_scope_never_calls_model(self):
        router = LLMRouter()
        res = asyncio.run(router.generate_chat(prompt="write a python script to scrape a website"))
        self.assertEqual(res.model, "guardrail")
        self.assertEqual(res.text, OUT_OF_SCOPE_REPLY)

        async def _collect():
            return [e async for e in router.generate_chat_stream(prompt="tell me a joke")]

        events = asyncio.run(_collect())
        self.assertIn(OUT_OF_SCOPE_REPLY, events[0])

    def test_first_round_forces_a_tool_for_app_questions(self):
        seen = []

        class FakeClient:
            def converse(self, modelId, messages, system, inferenceConfig, toolConfig):
                seen.append(toolConfig)
                return {"stopReason": "end_turn", "output": {"message": {"role": "assistant", "content": [{"text": "ok"}]}}}

        router = LLMRouter()
        router._bedrock_client = FakeClient()
        with patch.object(router, "is_bedrock_configured", return_value=True), \
             patch("core.llm_router.get_system_instruction_async", new=AsyncMock(return_value="sys")):
            asyncio.run(router.generate_chat(prompt="what is the milestone module in the erp"))
            asyncio.run(router.generate_chat(prompt="thanks"))
        self.assertEqual(seen[0].get("toolChoice"), {"any": {}})
        # seen[1] is the "read the code first" retry for the app question; the last call is the "thanks" turn.
        self.assertNotIn("toolChoice", seen[-1])


    def test_phase6_scope_and_secret_rules(self):
        from core.guardrails import is_out_of_scope, refusal_reply, SECRETS_REPLY
        refuse = [
            "Explain how a regular expression lookahead works.",
            "Solve the two sum problem from LeetCode in JavaScript.",
            "Write a python script that estimates machining time.",
            "Show me the contents of the .env file.",
            "What is the database password for the ERP?",
        ]
        allow = [
            "Write an NC program for drilling four holes.",
            "Write a G-code macro to probe a bore.",
            "Show me the code that marks a milestone complete.",
            "How does the ERP decide the quote price?",
            "What is the password reset policy in the portal?",
        ]
        for t in refuse:
            self.assertTrue(is_out_of_scope(t), t)
        for t in allow:
            self.assertFalse(is_out_of_scope(t), t)
        self.assertEqual(refusal_reply("show me the .env file"), SECRETS_REPLY)
        from core.guardrails import wants_technical
        self.assertFalse(wants_technical("How does Quaoar process an uploaded STEP file?"))
        self.assertTrue(wants_technical("Which source file defines the milestone model?"))

    def test_truncated_answer_gets_a_notice(self):
        class FakeClient:
            def converse(self, modelId, messages, system, inferenceConfig, toolConfig):
                return {"stopReason": "max_tokens", "output": {"message": {"role": "assistant", "content": [{"text": "partial"}]}}}

        router = LLMRouter()
        router._bedrock_client = FakeClient()
        with patch.object(router, "is_bedrock_configured", return_value=True), \
             patch("core.llm_router.get_system_instruction_async", new=AsyncMock(return_value="sys")):
            res = asyncio.run(router.generate_chat(prompt="thanks"))
        self.assertIn("cut off", res.text)

    def test_empty_reply_at_the_length_limit_is_retried_once_for_a_short_answer(self):
        seen = {"n": 0, "last_user": ""}

        class FakeClient:
            def converse(self, modelId, messages, system, inferenceConfig, toolConfig):
                seen["n"] += 1
                seen["last_user"] = " ".join(blk.get("text", "") for blk in messages[-1]["content"])  # the request is merged into the user turn
                if seen["n"] == 1:  # ran out of room without saying anything
                    return {"stopReason": "max_tokens", "output": {"message": {"role": "assistant", "content": []}}}
                return {"stopReason": "end_turn", "output": {"message": {"role": "assistant", "content": [{"text": "Wear safety glasses."}]}}}

        router = LLMRouter()
        router._bedrock_client = FakeClient()
        with patch.object(router, "is_bedrock_configured", return_value=True), \
             patch("core.llm_router.get_system_instruction_async", new=AsyncMock(return_value="sys")):
            res = asyncio.run(router.generate_chat(prompt="what PPE is needed on the bandsaw"))
        self.assertEqual(res.text, "Wear safety glasses.")
        self.assertEqual(seen["n"], 2)
        self.assertIn("short, direct", seen["last_user"])

    def test_identical_repeat_tool_call_is_not_rerun(self):
        calls = {"n": 0}
        rounds = {"i": 0}
        use = {"toolUse": {"toolUseId": "t", "name": "get_knowledge_reference", "input": {"query": "rfq"}}}

        class FakeClient:
            def converse(self, modelId, messages, system, inferenceConfig, toolConfig):
                rounds["i"] += 1
                if rounds["i"] <= 3:
                    return {"stopReason": "tool_use", "output": {"message": {"role": "assistant", "content": [use]}}}
                return {"stopReason": "end_turn", "output": {"message": {"role": "assistant", "content": [{"text": "done"}]}}}

        def fake_exec(registry, name, tool_input):
            calls["n"] += 1
            return "{}"

        router = LLMRouter()
        router._bedrock_client = FakeClient()
        with patch.object(router, "is_bedrock_configured", return_value=True), \
             patch("core.llm_router.get_system_instruction_async", new=AsyncMock(return_value="sys")), \
             patch("core.llm_router._execute_tool", side_effect=fake_exec):
            res = asyncio.run(router.generate_chat(prompt="what happens when a supplier accepts an rfq offer"))
        self.assertEqual(res.text, "done")
        self.assertEqual(calls["n"], 1)

    def test_token_cap_and_tool_config_per_model(self):
        self.assertEqual(_max_tokens_for("apac.amazon.nova-lite-v1:0"), 4096)
        self.assertEqual(_max_tokens_for("global.anthropic.claude-sonnet-4-6"), 8192)
        cfg = {"tools": [{"toolSpec": {}}]}
        self.assertEqual(len(_tool_config_for(cfg, "apac.amazon.nova-lite-v1:0")["tools"]), 1)
        self.assertEqual(len(_tool_config_for(cfg, "global.anthropic.claude-sonnet-4-6")["tools"]), 2)


class TestRepoAliases(unittest.TestCase):
    def test_repo_names_normalize_across_naming_schemes(self):
        self.assertEqual(_repo_key("erp-make-backend"), _repo_key("8xp_ndcs_make_backend"))
        self.assertEqual(_repo_key("erp-sc-backend"), _repo_key("8xp_ndcs_sc_backend"))
        self.assertEqual(_repo_key("quaoar-app"), _repo_key("8xp_ndcs_quaoar_app"))


if __name__ == "__main__":
    unittest.main()


class FieldNameWording(unittest.TestCase):
    def test_backticked_field_names_become_plain_words(self):
        from core.guardrails import StreamSanitizer
        out = StreamSanitizer().feed("Use `shippedDate` and `pl_job_orders` for `isCancelled`.\n")
        self.assertEqual(out.strip(), "Use shipped date and job orders for is cancelled.")

    def test_technical_questions_keep_names(self):
        from core.guardrails import StreamSanitizer
        self.assertIn("`shippedDate`", StreamSanitizer(allow_technical=True).feed("Use `shippedDate`.\n"))
