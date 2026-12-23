"""Indian digit grouping of rupee amounts in finished answers (core/numfmt.py)."""
import asyncio
import json
import os
import sys
import unittest
from unittest.mock import AsyncMock, patch

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from core.numfmt import indian_grouping


class TestIndianGrouping(unittest.TestCase):
    def test_the_dev_mangling_is_repaired_without_changing_a_digit(self):
        # what the model wrote on dev, and what the dashboard shows
        self.assertEqual(indian_grouping("Total Sales (Ex-Tax): ₹14,15,72,1485.43"), "Total Sales (Ex-Tax): ₹1,41,57,21,485.43")
        self.assertEqual(indian_grouping("External ₹14,00,00,4000.00 and ₹14,70,00,5300.00"), "External ₹1,40,00,04,000.00 and ₹1,47,00,05,300.00")

    def test_western_grouping_and_plain_digits_become_indian(self):
        self.assertEqual(indian_grouping("₹1,470,005,300.00"), "₹1,47,00,05,300.00")
        self.assertEqual(indian_grouping("₹1470005300.00"), "₹1,47,00,05,300.00")
        self.assertEqual(indian_grouping("₹325,985.16 and ₹12345.5"), "₹3,25,985.16 and ₹12,345.5")

    def test_already_correct_and_small_amounts_are_unchanged(self):
        for s in ("₹3,25,985.16", "₹1,12,02,426.51", "₹999", "₹1,000", "₹23.45/pc", "-₹48,750.90", "₹ 4,200"):
            self.assertEqual(indian_grouping(s), s)
        self.assertEqual(indian_grouping("₹1.47 crore and ₹3.26 lakh"), "₹1.47 crore and ₹3.26 lakh")

    def test_table_cells_in_an_answer_with_rupees_are_regrouped_too(self):
        self.assertEqual(indian_grouping("Gross profit in ₹.\n| Generic | 1,415,697,569.67 | 70 |"), "Gross profit in ₹.\n| Generic | 1,41,56,97,569.67 | 70 |")
        self.assertEqual(indian_grouping("₹5 spent on 123,456 parts"), "₹5 spent on 1,23,456 parts")

    def test_ids_dates_years_and_answers_without_rupees_are_untouched(self):
        self.assertEqual(indian_grouping("Order S902AD in 2026-04 had 1,177 tools; ₹500"), "Order S902AD in 2026-04 had 1,177 tools; ₹500")
        self.assertEqual(indian_grouping("There are 1,470,005 items and $1,470,005.30"), "There are 1,470,005 items and $1,470,005.30")
        self.assertEqual(indian_grouping(""), "")

    def test_the_comma_after_an_amount_is_kept(self):
        """Review: "₹1,234, ₹5,678" lost the comma after each amount, because the amount took it in."""
        self.assertEqual(indian_grouping("Costs were ₹1,234, ₹5,678 and ₹9,10,000, in total."), "Costs were ₹1,234, ₹5,678 and ₹9,10,000, in total.")
        self.assertEqual(indian_grouping("Bills of ₹500, ₹600, ₹1234567, due."), "Bills of ₹500, ₹600, ₹12,34,567, due.")
        self.assertEqual(indian_grouping("PO cost 11,202,426.51, logistics 1,283,766.95 in ₹"), "PO cost 1,12,02,426.51, logistics 12,83,766.95 in ₹")

    def test_a_list_of_numbers_is_not_read_as_one_figure(self):
        """Review: "weeks 48,49,50" became "weeks 4,84,950" in an answer with a rupee amount."""
        self.assertEqual(indian_grouping("Spend ₹12,345.00 in weeks 48,49,50."), "Spend ₹12,345.00 in weeks 48,49,50.")
        self.assertEqual(indian_grouping("Jobs 10,11,12 cost ₹1,000"), "Jobs 10,11,12 cost ₹1,000")

    def test_pairs_from_the_left_are_regrouped_when_a_decimal_follows(self):
        """Review: the MES GP answer wrote ₹24,52,58,30.04 for 24525830.04; a decimal point marks it as one amount."""
        self.assertEqual(indian_grouping("Sales value ₹24,52,58,30.04 this year"), "Sales value ₹2,45,25,830.04 this year")
        self.assertEqual(indian_grouping("Costs ₹48,49,50 and ₹10,11"), "Costs ₹48,49,50 and ₹10,11")  # no decimal: may be a list

    def test_it_is_idempotent(self):
        once = indian_grouping("₹1,470,005,300.00 | 12,345,678 |")
        self.assertEqual(indian_grouping(once), once)

    def test_the_digits_never_change(self):
        import re
        for s in ("₹14,15,72,1485.43", "₹9876543210.12", "₹1,234,567", "₹100"):
            self.assertEqual(re.sub(r"\D", "", indian_grouping(s)), re.sub(r"\D", "", s))


class TestRouterAppliesIt(unittest.TestCase):
    def test_final_answer_comes_out_in_indian_grouping(self):
        from tests.test_verify import TestRouterRepair, _resp
        from core.llm_router import LLMRouter  # noqa: F401
        router, calls = TestRouterRepair._router(self, [
            _resp([{"toolUse": {"toolUseId": "a", "name": "get_customer_order_rankings", "input": {}}}], "tool_use"),
            _resp([{"text": "External process cost: ₹14,70,00,5300.00."}])])
        with patch.object(router, "is_bedrock_configured", return_value=True), \
             patch("core.llm_router.get_system_instruction_async", new=AsyncMock(return_value="sys")), \
             patch("core.llm_router._execute_tool", return_value=json.dumps({"external_process_cost": 1470005300.0})):
            res = asyncio.run(router.generate_chat(prompt="What is the external process cost?"))
        self.assertEqual(res.text, "External process cost: ₹1,47,00,05,300.00.")
        self.assertEqual(len(calls), 2)  # the figure was right, so no repair round either

    def test_streamed_answer_is_regrouped_even_when_an_amount_is_split_across_chunks(self):
        from core.llm_router import LLMRouter
        events_for = lambda parts: [{"contentBlockStart": {"contentBlockIndex": 0, "start": {}}}] + [  # noqa: E731
            {"contentBlockDelta": {"contentBlockIndex": 0, "delta": {"text": p}}} for p in parts] + [
            {"contentBlockStop": {"contentBlockIndex": 0}}, {"messageStop": {"stopReason": "end_turn"}}]
        tool_events = [
            {"contentBlockStart": {"contentBlockIndex": 0, "start": {"toolUse": {"toolUseId": "a", "name": "get_customer_order_rankings"}}}},
            {"contentBlockDelta": {"contentBlockIndex": 0, "delta": {"toolUse": {"input": "{}"}}}},
            {"contentBlockStop": {"contentBlockIndex": 0}}, {"messageStop": {"stopReason": "tool_use"}}]
        scripts = [tool_events, events_for(["External process cost: \u20b914,70,", "00,5300.00 and nothing else."])]
        seen = []

        class FakeStream:
            def converse_stream(self, **kwargs):
                seen.append(1)
                return {"stream": scripts[min(len(seen) - 1, 1)]}

        async def run():
            router = LLMRouter()
            router._bedrock_client = FakeStream()
            with patch.object(router, "is_bedrock_configured", return_value=True), \
                 patch("core.llm_router.get_system_instruction_async", new=AsyncMock(return_value="sys")), \
                 patch("core.llm_router._execute_tool", return_value=json.dumps({"external_process_cost": 1470005300.0})):
                chunks = [json.loads(c[6:]) async for c in router.generate_chat_stream(prompt="What is the external process cost?")]
            return "".join(c.get("text", "") for c in chunks)

        self.assertEqual(asyncio.run(run()), "External process cost: \u20b91,47,00,05,300.00 and nothing else.")

    def test_streamed_note_quotes_a_bare_figure_as_the_answer_shows_it(self):
        """The could-not-match note quotes the draft's figure; in a rupee answer it must read in the same Indian grouping."""
        from core.llm_router import LLMRouter
        events_for = lambda parts: [{"contentBlockStart": {"contentBlockIndex": 0, "start": {}}}] + [  # noqa: E731
            {"contentBlockDelta": {"contentBlockIndex": 0, "delta": {"text": p}}} for p in parts] + [
            {"contentBlockStop": {"contentBlockIndex": 0}}, {"messageStop": {"stopReason": "end_turn"}}]
        tool_events = [
            {"contentBlockStart": {"contentBlockIndex": 0, "start": {"toolUse": {"toolUseId": "a", "name": "get_customer_order_rankings"}}}},
            {"contentBlockDelta": {"contentBlockIndex": 0, "delta": {"toolUse": {"input": "{}"}}}},
            {"contentBlockStop": {"contentBlockIndex": 0}}, {"messageStop": {"stopReason": "tool_use"}}]
        scripts = [tool_events, events_for(["Costs in \u20b9: | External | 1,470,000,530.00 |"])]
        seen = []

        class FakeStream:
            def converse_stream(self, **kwargs):
                seen.append(1)
                return {"stream": scripts[min(len(seen) - 1, 1)]}

        async def run():
            router = LLMRouter()
            router._bedrock_client = FakeStream()
            with patch.object(router, "is_bedrock_configured", return_value=True), \
                 patch("core.llm_router.get_system_instruction_async", new=AsyncMock(return_value="sys")), \
                 patch("core.llm_router._execute_tool", return_value=json.dumps({"external_process_cost": 1470005300.0})):
                chunks = [json.loads(c[6:]) async for c in router.generate_chat_stream(prompt="What is the external process cost?")]
            return "".join(c.get("text", "") for c in chunks)

        text = asyncio.run(run())
        self.assertIn("| External | 1,47,00,00,530.00 |", text)
        self.assertIn("could not match 1,47,00,00,530.00", text)


if __name__ == "__main__":
    unittest.main()
