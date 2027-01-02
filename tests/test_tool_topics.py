"""Only the tools for a question's subject are offered; the rest are one call away (no Bedrock calls)."""

import asyncio
import json
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from core import llm_router as router_module
from core.identity import set_current_user
from core.intent import nc_context, resolve_intent, select_tools
from core.llm_router import LLMRouter, _tool_setup
from core.tool_topics import _ALWAYS, _CODE, _TOPICS, narrow_to_topics, show_more_tools
from services.analytics_tools import ERP_ANALYTICS_TOOLS


def offered(text, earlier=(), page_note=""):
    earlier = list(earlier)
    intent = resolve_intent(text, earlier)
    tools = select_tools(intent, ERP_ANALYTICS_TOOLS, nc_context(text, earlier))
    return {t.__name__ for t in narrow_to_topics(tools, intent, text, earlier, page_note)}


class TestPicker(unittest.TestCase):
    def test_every_tool_belongs_to_a_subject(self):
        known = _ALWAYS | _CODE | set().union(*(names for _, names in _TOPICS))
        self.assertEqual(known, {t.__name__ for t in ERP_ANALYTICS_TOOLS})

    def test_a_named_subject_gets_its_tools_and_not_the_others(self):
        for text, tool in (
            ("Which invoices are overdue?", "get_customer_invoice_status_summary"),
            ("Explain this quotation's price", "get_quotation_price_breakdown"),
            ("Show open NCRs", "get_mes_quality_and_ncr_insights"),
            ("who is on night shift tomorrow", "get_shift_roster"),
            ("Which supplier POs are late?", "get_supplier_scorecard_and_delay_radar"),
            ("What is blocking project 16GN?", "get_job_blockers"),
            ("Is heat number 4521 in the store?", "get_raw_material_report"),
            ("Best selling month in 2026", "get_sales_analytics"),
        ):
            names = offered(text)
            self.assertIn(tool, names, text)
            self.assertIn("show_more_tools", names, text)
            self.assertLess(len(names), 30, text)
        self.assertNotIn("get_shift_roster", offered("Which invoices are overdue?"))

    def test_no_clear_subject_or_an_overview_keeps_the_full_list(self):
        for text in ("give list", "who didnt come today", "How is this month compared to last?",
                     "Summarise this week's production for the morning meeting"):
            names = offered(text)
            self.assertNotIn("show_more_tools", names, text)
            self.assertGreater(len(names), 40, text)

    def test_a_follow_up_keeps_the_subject_of_the_earlier_question(self):
        self.assertIn("get_mes_quality_and_ncr_insights", offered("who owns them", ["open ncrs"]))
        self.assertIn("get_mes_quality_and_ncr_insights", offered("give the list with customers", ["open ncrs", "who owns them"]))

    def test_a_tool_the_open_page_names_is_kept(self):
        note = 'OPEN RECORD: ... look it up first: get_milestone_summary(reference="9GN")'
        self.assertNotIn("get_milestone_summary", offered("Show open NCRs"))
        self.assertIn("get_milestone_summary", offered("Show open NCRs", page_note=note))

    def test_short_intents_are_left_alone(self):
        self.assertNotIn("show_more_tools", offered("Write an NC program to face a block"))


class TestYearFilter(unittest.TestCase):
    """A tool's year filter is only offered when the person names a period."""

    def _with_year(self, text, earlier=()):
        set_current_user(None)
        earlier = list(earlier)
        configs = _tool_setup(resolve_intent(text, earlier), ERP_ANALYTICS_TOOLS, text, earlier)[:2]
        return [{t["toolSpec"]["name"] for t in c["tools"] if "year" in t["toolSpec"]["inputSchema"]["json"]["properties"]}
                for c in configs]

    def test_no_period_no_year_filter_in_either_list(self):
        for text in ("Which quotation has the highest value?", "Which invoices are overdue?", "Show open NCRs",
                     "Who may approve quotations?"):
            for names in self._with_year(text):
                self.assertLessEqual(names, {"get_erp_dashboard_summary"}, text)

    def test_the_erp_dashboard_keeps_it(self):
        self.assertIn("get_erp_dashboard_summary", self._with_year("Which invoices are overdue?")[1])

    def test_a_named_period_keeps_it(self):
        for text in ("Highest quotation in 2026", "Highest quotation this year", "quotations by month", "quotations in May",
                     "quotations for FY 25-26", "quotations since March"):
            self.assertIn("get_quotation_values", self._with_year(text)[0], text)

    def test_a_follow_up_keeps_the_period_of_the_earlier_question(self):
        self.assertIn("get_quotation_values", self._with_year("and the lowest?", ["Highest quotation in 2026"])[0])


class TestShowMoreTools(unittest.TestCase):
    """The model is offered the full list from the next round once it asks for it, or calls a tool it was not offered."""

    def _rounds(self, first_call, stream):
        rounds = []

        def reply(tool_config):
            rounds.append({t["toolSpec"]["name"] for t in tool_config["tools"]})
            return first_call if len(rounds) == 1 else None

        class FakeClient:
            def converse(self, **kwargs):
                name = reply(kwargs["toolConfig"])
                content = [{"toolUse": {"toolUseId": "t1", "name": name, "input": {}}}] if name else [{"text": "Done."}]
                return {"output": {"message": {"role": "assistant", "content": content}},
                        "stopReason": "tool_use" if name else "end_turn", "usage": {}}

            def converse_stream(self, **kwargs):
                name = reply(kwargs["toolConfig"])
                start = {"toolUse": {"toolUseId": "t1", "name": name}} if name else {}
                delta = {"toolUse": {"input": "{}"}} if name else {"text": "Done."}
                return {"stream": iter([
                    {"contentBlockStart": {"contentBlockIndex": 0, "start": start}},
                    {"contentBlockDelta": {"contentBlockIndex": 0, "delta": delta}},
                    {"contentBlockStop": {"contentBlockIndex": 0}},
                    {"messageStop": {"stopReason": "tool_use" if name else "end_turn"}},
                ])}

        router = LLMRouter()
        router._bedrock_client = FakeClient()

        async def run():
            set_current_user(None)  # not whoever an earlier test signed in
            if not stream:
                return (await router.generate_chat(prompt="Which invoices are overdue?")).tool_names
            lines = [line async for line in router.generate_chat_stream(prompt="Which invoices are overdue?")]
            return json.loads(lines[-1][len("data: "):])["usage"]["tool_names"]

        with patch.object(LLMRouter, "is_bedrock_configured", return_value=True), \
                patch.object(router_module, "_execute_tool", return_value="{}"), \
                patch.object(router_module, "get_system_instruction_async", return_value="system"):
            return rounds, asyncio.run(run())

    def test_the_full_list_follows(self):
        for stream in (False, True):
            for call in (show_more_tools.__name__, "get_shift_roster"):
                rounds, used = self._rounds(call, stream)
                self.assertNotIn("get_shift_roster", rounds[0])
                self.assertIn("get_shift_roster", rounds[1])
                self.assertEqual(used, [] if call == show_more_tools.__name__ else [call])

    def test_an_offered_tool_keeps_the_short_list(self):
        for stream in (False, True):
            rounds, _ = self._rounds("get_customer_invoice_status_summary", stream)
            self.assertEqual(rounds[0], rounds[1])


if __name__ == "__main__":
    unittest.main()
