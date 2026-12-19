"""Phase 11: progress events, real stop, truncated flag, saved steps, partial save on cancel."""
import asyncio
import json
import os
import re
import sys
import time
import unittest
from unittest.mock import AsyncMock, patch

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from core.llm_router import LLMRouter, _iter_bedrock_stream
from core.progress import TOOL_STATUS, StatusTracker, tool_status
from services.analytics_tools import ERP_ANALYTICS_TOOLS
from services.audit_logger import audited_sse_stream


def _events(parts, stop="end_turn"):
    return ([{"contentBlockStart": {"contentBlockIndex": 0, "start": {}}}]
            + [{"contentBlockDelta": {"contentBlockIndex": 0, "delta": {"text": p}}} for p in parts]
            + [{"contentBlockStop": {"contentBlockIndex": 0}}, {"messageStop": {"stopReason": stop}}])


TOOL_EVENTS = [
    {"contentBlockStart": {"contentBlockIndex": 0, "start": {"toolUse": {"toolUseId": "a", "name": "get_customer_order_rankings"}}}},
    {"contentBlockDelta": {"contentBlockIndex": 0, "delta": {"toolUse": {"input": "{}"}}}},
    {"contentBlockStop": {"contentBlockIndex": 0}}, {"messageStop": {"stopReason": "tool_use"}}]


def _run_stream(scripts, prompt):
    seen = []

    class Fake:
        def converse_stream(self, **kwargs):
            seen.append(1)
            return {"stream": scripts[min(len(seen) - 1, len(scripts) - 1)]}

    async def run():
        router = LLMRouter()
        router._bedrock_client = Fake()
        with patch.object(router, "is_bedrock_configured", return_value=True), \
             patch("core.llm_router.get_system_instruction_async", new=AsyncMock(return_value="sys")), \
             patch("core.llm_router._execute_tool", return_value=json.dumps({"orders": []})):
            return [json.loads(c[6:]) async for c in router.generate_chat_stream(prompt=prompt)]

    return asyncio.run(run())


class TestProgressLabels(unittest.TestCase):
    def test_every_tool_has_a_plain_label(self):
        for tool in ERP_ANALYTICS_TOOLS:
            self.assertIn(tool.__name__, TOOL_STATUS, f"no progress label for {tool.__name__}")

    def test_labels_have_no_technical_wording(self):
        for label in list(TOOL_STATUS.values()) + [tool_status("unknown_tool")]:
            self.assertFalse(re.search(r"_|/|\.js|api|http|query_|endpoint", label, re.I), label)


class TestStatusTracker(unittest.TestCase):
    def test_repeated_status_is_skipped(self):
        t = StatusTracker()
        self.assertIsNotNone(t.next("A"))
        self.assertIsNone(t.next("A"))
        self.assertIsNotNone(t.next("B"))
        self.assertIsNotNone(t.next("A"))


class TestStreamEvents(unittest.TestCase):
    def test_statuses_come_first_and_text_is_unchanged(self):
        chunks = _run_stream([TOOL_EVENTS, _events(["No overdue ", "orders."])], "How many overdue sales orders do we have?")
        statuses = [c["status"] for c in chunks if c.get("status")]
        self.assertEqual(statuses[0], "Understanding your question")
        self.assertIn("Checking customer orders", statuses)
        self.assertEqual("".join(c.get("text", "") for c in chunks), "No overdue orders.")
        first_text = next(i for i, c in enumerate(chunks) if c.get("text"))
        self.assertTrue(all("status" in c for c in chunks[:first_text]))
        self.assertFalse(chunks[-1].get("truncated"))

    def test_done_event_flags_a_cut_off_answer(self):
        chunks = _run_stream([_events(["long answer"], stop="max_tokens")], "Explain the G83 peck drilling cycle")
        done = chunks[-1]
        self.assertTrue(done["done"] and done["truncated"])


class TestRealStop(unittest.TestCase):
    def test_closing_the_stream_stops_the_model_reader(self):
        produced = []

        def slow_stream():
            for i in range(200):
                produced.append(i)
                time.sleep(0.01)
                yield {"contentBlockDelta": {"contentBlockIndex": 0, "delta": {"text": "x"}}}

        class Fake:
            def converse_stream(self, **kwargs):
                return {"stream": slow_stream()}

        async def run():
            gen = _iter_bedrock_stream(Fake(), {})
            await gen.__anext__()
            await gen.__anext__()
            await gen.aclose()
            await asyncio.sleep(0.3)

        asyncio.run(run())
        self.assertLess(len(produced), 60, "reader kept going after the consumer stopped")


class TestSavedRun(unittest.TestCase):
    def test_steps_and_truncated_are_collected_and_partial_is_saved_on_cancel(self):
        async def gen():
            yield 'data: {"status": "Understanding your question", "done": false}\n\n'
            yield 'data: {"status": "Checking customer orders", "done": false}\n\n'
            yield 'data: {"text": "Partial ", "done": false}\n\n'
            yield 'data: {"text": "answer", "done": false}\n\n'

        saved, info = [], {}

        async def on_cancel(txt):
            saved.append(txt)

        async def run():
            stream = audited_sse_stream(gen(), user={"id": "u"}, endpoint="/x", on_cancel=on_cancel, run_info=info)
            with patch("services.audit_logger.record_audit_log", new=AsyncMock()):
                for _ in range(3):
                    await stream.__anext__()   # two statuses and the first text
                await stream.aclose()          # the client went away
                await asyncio.sleep(0.05)

        asyncio.run(run())
        self.assertEqual(info["steps"], ["Understanding your question", "Checking customer orders"])
        self.assertEqual(saved, ["Partial"])


if __name__ == "__main__":
    unittest.main()
