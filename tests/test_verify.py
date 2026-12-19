"""Answer verification (core/verify.py) and its use in the router."""
import asyncio
import json
import os
import sys
import unittest
from unittest.mock import AsyncMock, patch

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from core.llm_router import LLMRouter
from core.verify import check_answer, evidence_from, find_unsupported

TOOL_ROUND = [
    {"role": "user", "content": [{"text": "Show overdue orders"}]},
    {"role": "assistant", "content": [{"toolUse": {"toolUseId": "t1", "name": "get_orders", "input": {"overdue_only": True}}}]},
    {"role": "user", "content": [{"toolResult": {"toolUseId": "t1", "content": [{"text": json.dumps(
        {"orders": [{"ref": "SO-2024-0012", "amount": 1240000.0}, {"ref": "SO-2024-0015", "amount": 85000}]})}]}}]},
]


def _with_draft(text):
    return TOOL_ROUND + [{"role": "assistant", "content": [{"text": text}]}]


class TestFindUnsupported(unittest.TestCase):
    def test_backed_answer_passes(self):
        refs, amounts = find_unsupported("SO-2024-0012 is overdue for Rs 12,40,000.", evidence_from(_with_draft("x"), 1))
        self.assertEqual((refs, amounts), ([], []))

    def test_invented_reference_and_amount_are_flagged(self):
        refs, amounts = find_unsupported("SO-2024-0099 is overdue for Rs 9,90,000.", evidence_from(_with_draft("x"), 1))
        self.assertEqual(refs, ["SO-2024-0099"])
        self.assertEqual(len(amounts), 1)

    def test_lakh_wording_matches(self):
        self.assertEqual(find_unsupported("About Rs 12.4 lakh pending.", evidence_from(_with_draft("x"), 1))[1], [])
        self.assertEqual(find_unsupported("Rs 12.4 lakh pending.", evidence_from(_with_draft("x"), 1))[1], [])

    def test_calculated_total_is_not_flagged(self):
        refs, amounts = find_unsupported("Total pending is Rs 13,25,000 across both orders.", evidence_from(_with_draft("x"), 1))
        self.assertEqual(amounts, [])

    def test_standards_and_small_numbers_are_ignored(self):
        refs, amounts = find_unsupported("Material per ISO-9001 and ASTM-A36, fee Rs 50.", evidence_from(_with_draft("x"), 1))
        self.assertEqual((refs, amounts), ([], []))

    def test_repair_note_does_not_count_as_evidence(self):
        msgs = _with_draft("SO-2024-0099 first draft") + [{"role": "user", "content": [{"text": "[Verification] ... SO-2024-0099 ..."}]},
                                   {"role": "assistant", "content": [{"text": "SO-2024-0099 again"}]}]
        self.assertEqual(find_unsupported("SO-2024-0099 again", evidence_from(msgs, 1))[0], ["SO-2024-0099"])

    def test_skipped_without_tools_or_for_other_intents(self):
        self.assertEqual(check_answer("SO-2024-0099", _with_draft("x"), 1, ["t"], "general_mfg"), ([], []))
        self.assertEqual(check_answer("", _with_draft("x"), 1, ["t"], "data"), ([], []))

    def test_answer_with_no_tool_is_checked_against_the_conversation_only(self):
        history = [{"role": "user", "content": [{"text": "how many quotations?"}]},
                   {"role": "assistant", "content": [{"text": "There are 45 quotations."}]},
                   {"role": "user", "content": [{"text": "give list"}]},
                   {"role": "assistant", "content": [{"text": "draft"}]}]
        fake = "1. Q_17AC-V-0\n2. Q_17AC-V-1\n3. Q_17AC-V-2\n4. Q_17AC-V-3\n5. Q_17AC-V-4"
        refs, _ = check_answer(fake, history, 3, [], "unknown")
        self.assertGreaterEqual(len(refs), 4)

    def test_real_refs_from_tool_data_and_ordinary_words_pass(self):
        msgs = [{"role": "user", "content": [{"text": "list quotes"}]},
                {"role": "assistant", "content": [{"toolUse": {"toolUseId": "t", "name": "q", "input": {}}}]},
                {"role": "user", "content": [{"toolResult": {"toolUseId": "t", "content": [{"text": "48GN 47GN 46GN 45GN 44GN"}]}}]},
                {"role": "assistant", "content": [{"text": "draft"}]}]
        refs, _ = check_answer("Quotes: 48GN, 47GN, 46GN, 45GN, 44GN. Material 6061-T6 at 10mm on 16-Dec-2026.", msgs, 1, ["q"], "data")
        self.assertEqual(refs, [])

    def test_inline_manufacturing_tokens_are_not_a_record_list(self):
        text = "Use 6061-T6 on a 3-axis mill, 20x20x5 stock, rate 60/hr, program O1000, spindle S8000, feed F500."
        self.assertEqual(find_unsupported(text, "")[0], [])

    def test_one_odd_token_is_tolerated(self):
        self.assertEqual(find_unsupported("Use grade 304L stainless.", "")[0], [])


def _resp(content, stop="end_turn"):
    return {"stopReason": stop, "output": {"message": {"role": "assistant", "content": content}}}


class TestRouterRepair(unittest.TestCase):
    def _router(self, replies):
        calls = []

        class Fake:
            def converse(self, modelId, messages, system, inferenceConfig, toolConfig):
                calls.append(list(messages))
                return replies[min(len(calls) - 1, len(replies) - 1)]

        router = LLMRouter()
        router._bedrock_client = Fake()
        return router, calls

    def _run(self, router):
        with patch.object(router, "is_bedrock_configured", return_value=True), \
             patch("core.llm_router.get_system_instruction_async", new=AsyncMock(return_value="sys")), \
             patch("core.llm_router._execute_tool", return_value=json.dumps({"orders": [{"ref": "SO-2024-0012"}]})):
            return asyncio.run(router.generate_chat(prompt="How many overdue sales orders do we have?"))

    def test_invented_reference_is_corrected_once(self):
        call = _resp([{"toolUse": {"toolUseId": "a", "name": "get_customer_order_rankings", "input": {"overdue_only": True}}}], "tool_use")
        bad = _resp([{"text": "SO-2024-0099 and SO-2024-0012 are overdue."}])
        good = _resp([{"text": "SO-2024-0012 is overdue."}])
        router, calls = self._router([call, bad, good])
        res = self._run(router)
        self.assertEqual(res.text, "SO-2024-0012 is overdue.")
        self.assertEqual(len(calls), 3)
        self.assertIn("[Verification]", json.dumps(calls[2]))
        self.assertTrue(all(a["role"] != b["role"] for a, b in zip(calls[2], calls[2][1:])), "roles must alternate")

    def test_still_wrong_after_repair_gets_a_note_not_a_loop(self):
        call = _resp([{"toolUse": {"toolUseId": "a", "name": "get_customer_order_rankings", "input": {}}}], "tool_use")
        bad = _resp([{"text": "SO-2024-0099 is overdue."}])
        router, calls = self._router([call, bad, bad])
        res = self._run(router)
        self.assertIn("SO-2024-0099 is overdue.", res.text)
        self.assertIn("could not confirm SO-2024-0099", res.text)
        self.assertEqual(len(calls), 3)

    def test_clean_answer_costs_no_extra_call(self):
        call = _resp([{"toolUse": {"toolUseId": "a", "name": "get_customer_order_rankings", "input": {}}}], "tool_use")
        router, calls = self._router([call, _resp([{"text": "SO-2024-0012 is overdue."}])])
        self._run(router)
        self.assertEqual(len(calls), 2)

    def test_stream_holds_and_corrects(self):
        events_for = lambda parts: [{"contentBlockStart": {"contentBlockIndex": 0, "start": {}}}] + [  # noqa: E731
            {"contentBlockDelta": {"contentBlockIndex": 0, "delta": {"text": p}}} for p in parts] + [
            {"contentBlockStop": {"contentBlockIndex": 0}}, {"messageStop": {"stopReason": "end_turn"}}]
        tool_events = [
            {"contentBlockStart": {"contentBlockIndex": 0, "start": {"toolUse": {"toolUseId": "a", "name": "get_customer_order_rankings"}}}},
            {"contentBlockDelta": {"contentBlockIndex": 0, "delta": {"toolUse": {"input": "{}"}}}},
            {"contentBlockStop": {"contentBlockIndex": 0}}, {"messageStop": {"stopReason": "tool_use"}}]
        scripts = [tool_events, events_for(["SO-2024-0099 ", "is overdue."]), events_for(["SO-2024-0012 is overdue."])]
        seen = []

        class FakeStream:
            def converse_stream(self, **kwargs):
                seen.append(1)
                return {"stream": scripts[min(len(seen) - 1, 2)]}

        async def run():
            router = LLMRouter()
            router._bedrock_client = FakeStream()
            with patch.object(router, "is_bedrock_configured", return_value=True), \
                 patch("core.llm_router.get_system_instruction_async", new=AsyncMock(return_value="sys")), \
                 patch("core.llm_router._execute_tool", return_value=json.dumps({"orders": [{"ref": "SO-2024-0012"}]})):
                chunks = [json.loads(c[6:]) async for c in router.generate_chat_stream(prompt="How many overdue sales orders do we have?")]
            return "".join(c.get("text", "") for c in chunks)

        text = asyncio.run(run())
        self.assertEqual(text, "SO-2024-0012 is overdue.")


if __name__ == "__main__":
    unittest.main()
