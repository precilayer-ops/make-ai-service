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
from core.verify import check_answer, checks_apply, evidence_from, find_unsupported, fix_file_names, fix_miscopied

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

    def test_a_how_to_answer_is_checked_once_live_data_was_read(self):
        self.assertFalse(checks_apply("app_howto", []))
        self.assertFalse(checks_apply("app_howto", ["get_knowledge_reference", "find_in_code", "read_code_file"]))
        self.assertTrue(checks_apply("app_howto", ["get_knowledge_reference", "get_erp_dashboard_summary"]))
        self.assertTrue(checks_apply("data", []))
        # machining answers from masters and advice stay unchecked, as before; ones that read shop-floor records are checked
        self.assertFalse(checks_apply("nc_cam", ["get_manufacturing_master_data", "get_cam_setup_and_tooling_advice", "generate_haas_nc_program"]))
        self.assertFalse(checks_apply("general_mfg", ["get_manufacturing_master_data"]))
        self.assertTrue(checks_apply("nc_cam", ["get_mes_production_and_wip_summary"]))

    def test_a_figure_with_its_decimal_point_moved_is_put_back(self):
        ev = json.dumps({"customers": [{"name": "Generic Company", "spend_inc_tax": 1674012212.3}]})
        text, fixed = fix_miscopied("| Generic Company | 70 | ₹16,74,01,221.23 |", ev)
        self.assertEqual(fixed, ["₹16,74,01,221.23"])
        self.assertEqual(find_unsupported(text, ev), ([], []))
        self.assertIn("1,674,012,212.30", text)

    def test_a_miscopy_that_could_be_two_figures_is_left_flagged(self):
        ev = json.dumps({"a": 123456.7, "b": 1234567})
        self.assertEqual(fix_miscopied("Sales ₹12,345.67 this year.", ev), ("Sales ₹12,345.67 this year.", []))

    def test_short_figures_and_percentages_are_not_repaired(self):
        ev = json.dumps({"gp_pct": 11.44, "amount": 52310.0})
        self.assertEqual(fix_miscopied("GP 1.144% on ₹5,231.", ev)[1], [])

    def test_a_miscopied_part_file_name_is_put_back(self):
        ev = json.dumps({"parts": ["F24.PES.110.003.02-TM01.stp", "F24.PES.110.004.02-TM02.stp", "A-1.step", "A-01.step"]})
        self.assertEqual(fix_file_names("F24.PES.110.003.002-TM01.stp costs more.", ev), "F24.PES.110.003.02-TM01.stp costs more.")
        for text in ("F24.PES.110.003.02-TM01.stp is right.", "F24.PES.110.005.002-TM02.stp is unknown.", "A-001.step could be two."):
            self.assertEqual(fix_file_names(text, ev), text)

    def test_repair_note_does_not_count_as_evidence(self):
        msgs = _with_draft("SO-2024-0099 first draft") + [{"role": "user", "content": [{"text": "[Verification] ... SO-2024-0099 ..."}]},
                                   {"role": "assistant", "content": [{"text": "SO-2024-0099 again"}]}]
        self.assertEqual(find_unsupported("SO-2024-0099 again", evidence_from(msgs, 1))[0], ["SO-2024-0099"])

    def test_skipped_without_tools_or_for_other_intents(self):
        self.assertEqual(check_answer("SO-2024-0099", _with_draft("x"), 1, ["get_knowledge_reference"], "general_mfg"), ([], []))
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
        call = _resp([{"toolUse": {"toolUseId": "a", "name": "get_customer_order_rankings", "input": {}}}], "tool_use")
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


# What the spend tool returned on dev (ex-tax gross profit block and one customer row), written the way a tool returns it.
_SPEND_EVIDENCE = json.dumps({"gross_profit": {
    "ex_tax": {"order_value": 1415721485.43, "supplier_po_cost": 11269093.17, "external_process_cost": 1400004000.0, "logistics_cost": 1283766.95,
               "total_cost": 1412556860.12, "gross_profit": 3164625.31, "gross_profit_percent": 0.22},
    "inc_tax": {"external_process_cost": 1470005300.0, "supplier_po_cost": 11281018.41},
    "by_customer": [{"company": "Generic Company", "ex_tax": {"supplier_po_cost": 11202426.51, "gross_profit_percent": 0.23}, "inc_tax": {}}]}})


def _flagged(answer, evidence=_SPEND_EVIDENCE, tools_used=True):
    return find_unsupported(answer, evidence, tools_used)[1]


class TestFiguresMustMatchToTheirPrecision(unittest.TestCase):
    """On dev the chat wrote External Process Cost 1,470,000,530.00 where the tool returned 1,470,005,300.00 (a 0.0003% slip the old
    1% tolerance let through, in a sentence the word 'total' used to exempt)."""

    def test_the_dev_slip_is_caught_even_in_a_total_sentence(self):
        self.assertEqual(_flagged("External Process Cost: ₹1,470,000,530.00"), ["₹1,470,000,530.00"])
        self.assertEqual(_flagged("Total external process cost (including tax): ₹1,470,000,530.00"), ["₹1,470,000,530.00"])

    def test_the_right_figure_passes_in_either_digit_grouping(self):
        self.assertEqual(_flagged("External Process Cost: ₹1,470,005,300.00"), [])
        self.assertEqual(_flagged("External Process Cost: ₹1,47,00,05,300.00"), [])

    def test_a_customers_figure_given_as_the_total_is_a_different_number(self):
        # the other dev slip: 11,202,426.51 is Generic Company's row, the total is 11,269,093.17; both are real figures, so only the
        # tool's total field (tested in the spend tests) prevents it. A figure that is in neither is caught:
        self.assertEqual(_flagged("Total supplier PO cost: ₹11,229,093.17"), ["₹11,229,093.17"])

    def test_rounding_to_the_shown_precision_is_fine_but_not_beyond(self):
        self.assertEqual(_flagged("Gross profit ₹3,164,625"), [])          # whole rupees
        self.assertEqual(_flagged("Gross profit ₹3,164,626"), ["₹3,164,626"])
        self.assertEqual(_flagged("Order value is ₹1,415.7 million"), [])   # one decimal of a million
        self.assertEqual(_flagged("Order value is ₹1,415.8 million"), ["₹1,415.8 million"])
        self.assertEqual(_flagged("Order value is ₹141.6 crore"), [])
        self.assertEqual(_flagged("Order value is ₹141.7 crore"), ["₹141.7 crore"])

    def test_table_cells_without_a_currency_sign_are_checked(self):
        self.assertEqual(_flagged("| Generic Company | 11,202,426.51 | 0.23% |"), [])
        self.assertEqual(_flagged("| Generic Company | 11,202,462.51 | 0.23% |"), ["11,202,462.51"])

    def test_percentages_are_checked_when_a_tool_was_used(self):
        self.assertEqual(_flagged("Gross profit margin is 0.22%"), [])
        self.assertEqual(_flagged("Gross profit margin is 0.25%"), ["0.25%"])
        self.assertEqual(_flagged("Tolerance of 0.25% is typical for this alloy", tools_used=False), [])

    def test_a_list_of_numbers_is_not_a_figure_but_a_figure_before_a_comma_is_checked(self):
        """Review: "weeks 48,49,50" was read as 484,950 and flagged; a figure followed by a comma was not checked at all."""
        self.assertEqual(_flagged("Spend in weeks 48,49,50 was ₹11,202,426.51"), [])
        self.assertEqual(_flagged("PO cost 11,202,462.51, logistics 1,283,766.95"), ["11,202,462.51"])

    def test_a_division_the_answer_writes_out_is_checked(self):
        """On prod 'Average PO Value: ₹2,17,003.40 (₹7,22,62,132.53 total PO value / 333 POs)' was flagged though the division is exact."""
        ev = json.dumps({"total_po_value": 72262132.53, "po_count": 333})
        self.assertEqual(_flagged("Average PO Value: ₹2,17,003.40 (₹7,22,62,132.53 total PO value / 333 POs)", ev), [])
        self.assertEqual(_flagged("Average: ₹2,17,003.40 (₹7,22,62,132.53 ÷ 333)", ev), [])
        self.assertEqual(_flagged("Average PO Value: ₹2,17,003.41 (₹7,22,62,132.53 total PO value / 333 POs)", ev), ["₹2,17,003.41"])
        self.assertEqual(_flagged("Average PO Value: ₹2,17,003.40 (₹7,22,62,132.53 / 332 POs)", ev), ["₹2,17,003.40"])  # 332 was not returned
        self.assertEqual(_flagged("Average PO Value: ₹2,17,003.40", ev), ["₹2,17,003.40"])  # a division not shown is not guessed

    def test_a_percentage_above_a_thousand_is_read_whole(self):
        """On prod the sales conversion ratio 1,046.79% was read as 046.79% and wrongly flagged, adding a 'could not match' note."""
        ev = json.dumps({"sales_conversion": {"summary": {"quote_to_order_ratio_ex_tax": 1046.79}}})
        self.assertEqual(_flagged("Quote-to-Order Ratio: 1,046.79%", ev), [])
        self.assertIn("1,046.97%", _flagged("Quote-to-Order Ratio: 1,046.97%", ev))
        self.assertEqual(_flagged("Quote-to-Order Ratio: 1046.79%", ev), [])

    def test_a_calculation_must_be_an_exact_sum_or_difference_of_returned_figures(self):
        self.assertEqual(_flagged("Total of the PO and logistics costs: ₹12,552,860.12"), [])   # 11,269,093.17 + 1,283,766.95
        self.assertEqual(_flagged("The difference is ₹1,412,556,860.12"), [])                    # a returned figure
        self.assertEqual(_flagged("Combined cost: ₹12,552,861.12"), ["₹12,552,861.12"])
        self.assertEqual(_flagged("Order value less costs is about ₹3,164,000"), [])             # 'about' allows 1%

    def test_small_counts_and_years_are_not_figures(self):
        self.assertEqual(_flagged("There are 75 orders from 2 companies in 2026, 12 of them shipped."), [])
        self.assertEqual(_flagged("The 1,177 tools owned include 102 scrapped", evidence="x 1177 y 102"), [])


class TestUnresolvedFiguresGetANote(unittest.TestCase):
    def test_closing_note_names_figures_still_unbacked(self):
        from core.verify import closing_note
        self.assertEqual(closing_note([], []), "")
        self.assertIn("₹1,470,000,530.00", closing_note([], ["₹1,470,000,530.00"]))
        self.assertIn("could not confirm SO-9", closing_note(["SO-9"], []))


class TestRouterFigureRepair(unittest.TestCase):
    def _run(self, replies):
        router, calls = TestRouterRepair._router(self, replies)
        evidence = json.dumps({"external_process_cost": 1470005300.0, "supplier_po_cost": 11269093.17})
        with patch.object(router, "is_bedrock_configured", return_value=True), \
             patch("core.llm_router.get_system_instruction_async", new=AsyncMock(return_value="sys")), \
             patch("core.llm_router._execute_tool", return_value=evidence):
            return asyncio.run(router.generate_chat(prompt="What is the total external process cost and supplier PO cost?")), calls

    def test_a_miscopied_figure_is_sent_back_once_and_the_corrected_answer_is_used(self):
        call = _resp([{"toolUse": {"toolUseId": "a", "name": "get_customer_order_rankings", "input": {}}}], "tool_use")
        bad = _resp([{"text": "External process cost: ₹1,470,000,530.00 and supplier PO cost: ₹11,269,093.17."}])
        good = _resp([{"text": "External process cost: ₹1,470,005,300.00 and supplier PO cost: ₹11,269,093.17."}])
        res, calls = self._run([call, bad, good])
        self.assertEqual(res.text, "External process cost: ₹1,47,00,05,300.00 and supplier PO cost: ₹1,12,69,093.17.")  # regrouped Indian style
        self.assertEqual(len(calls), 3)
        self.assertIn("[Verification]", json.dumps(calls[2]))
        self.assertIn("1,470,000,530.00", json.dumps(calls[2]))

    def test_a_figure_that_stays_wrong_is_marked_not_passed_silently(self):
        call = _resp([{"toolUse": {"toolUseId": "a", "name": "get_customer_order_rankings", "input": {}}}], "tool_use")
        bad = _resp([{"text": "External process cost: ₹1,470,000,530.00."}])
        res, calls = self._run([call, bad, bad])
        self.assertIn("External process cost: ₹1,47,00,00,530.00", res.text)
        self.assertIn("could not match ₹1,47,00,00,530.00", res.text)  # the note quotes it as the answer shows it
        self.assertEqual(len(calls), 3)

    def test_correct_figures_cost_no_extra_call_and_get_no_note(self):
        call = _resp([{"toolUse": {"toolUseId": "a", "name": "get_customer_order_rankings", "input": {}}}], "tool_use")
        res, calls = self._run([call, _resp([{"text": "External process cost: ₹1,47,00,05,300.00."}])])
        self.assertEqual(len(calls), 2)
        self.assertNotIn("could not match", res.text)


class TestCalculationWordsInAnyForm(unittest.TestCase):
    """Found by running a 22-question set: 'outstanding bills totaling ₹1,945.66' (219.60 + 1,726.06, both returned) was flagged
    because only the word 'total' counted as a calculation."""

    EV = "pending 219.60 approved 1726.06 paid 48000.50"

    def test_inflected_calculation_words_allow_an_exact_sum(self):
        for sentence in ("Outstanding bills totaling ₹1,945.66.", "Bills sum to ₹1,945.66.", "Combined, that is ₹1,945.66.", "Adding them gives ₹1,945.66."):
            self.assertEqual(find_unsupported(sentence, self.EV)[1], [], sentence)

    def test_but_a_wrong_sum_is_still_flagged(self):
        self.assertEqual(find_unsupported("Outstanding bills totaling ₹1,945.67.", self.EV)[1], ["₹1,945.67"])


class TestRepairAndNumberFormatWording(unittest.TestCase):
    def test_repair_notice_tells_the_model_not_to_mention_the_correction(self):
        from core.verify import repair_notice
        text = repair_notice([], ["₹1,00"])
        self.assertIn("do not mention this check", text)
        self.assertIn("earlier draft", text)

    def test_inr_prompt_asks_for_indian_grouping_and_never_million(self):
        from unittest.mock import patch
        import core.prompts as prompts
        with patch("services.analytics_tools.get_org_currency", return_value={"currency": "INR", "currency_symbol": "₹"}):
            p = prompts.get_system_instruction()
        self.assertIn("Indian digit grouping", p)
        self.assertIn("1,47,00,05,300.00", p)
        self.assertIn("NEVER million", p)
        with patch("services.analytics_tools.get_org_currency", return_value={"currency": "USD", "currency_symbol": "$"}):
            self.assertNotIn("Indian digit grouping", prompts.get_system_instruction())

    def test_indian_grouped_and_crore_figures_match_what_the_tool_returned(self):
        ev = json.dumps({"external_process_cost": 1470005300.0})
        self.assertEqual(find_unsupported("External process: ₹1,47,00,05,300.00", ev, True)[1], [])
        self.assertEqual(find_unsupported("External process: ₹147.00 crore", ev, True)[1], [])
        self.assertEqual(find_unsupported("External process: ₹1,47,00,00,530.00", ev, True)[1], ["₹1,47,00,00,530.00"])
