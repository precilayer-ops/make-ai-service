import asyncio
import json
import os
import sys
import unittest
from unittest.mock import AsyncMock, patch

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from api.v1.conversations import _keep_for_mode
from core.guardrails import StreamSanitizer, sanitize_text, wants_technical
from core.intent import callable_tools, challenge_note, classify_intent, draft_note, select_tools
from core.llm_router import LLMRouter
from services.analytics_tools import ERP_ANALYTICS_TOOLS


class TestIntent(unittest.TestCase):
    def test_classification(self):
        cases = {
            "What is the milestone module in the sales order details page?": "app_howto",
            "What happens when a supplier accepts an RFQ offer?": "app_howto",
            "How many overdue sales orders do we have?": "data",
            "Write me a nc program for the haas vf2": "nc_cam",
            "Quote this part from the step file": "cad_quote",
            "What tolerance is typical for a press fit?": "general_mfg",
            "and what about last year": "unknown",
            "List the API endpoints for NCRs in the MES.": "app_howto",
            "What does the quote page in the ERP let a user do?": "app_howto",
            "How does Quaoar process an uploaded STEP file?": "app_howto",
            "How are invoices generated in the ERP?": "app_howto",
            "What does the dashboard show this year for in progress orders and the lead time tracker?": "data",
            "How does the CEDD tracker on the dashboard work?": "app_howto",
            "ready to ship": "data",  # short data questions still get a lookup
            "late po": "data",
            # a draft is a draft whatever its facts mention: a breakdown, a late PO, a HAAS machine
            "Write a breakdown report for VF2-SS: spindle overheating, replaced fan, 4 hours down": "draft",
            "Write an email to the supplier asking for an update on the late PO": "draft",
            "Draft an NCR description: bore diameter 25.08 measured, spec 25.00 +0.03/-0, 3 of 20 parts, HAAS VF2-SS": "draft",
            "write me a short note to the customer about a deviation request": "draft",
            "Draft a 5-why for NCR on oversize bore caused by tool wear": "unknown",  # an analysis, not a draft
            "Write an 8D report outline for repeated burrs on 9GN parts": "unknown",
            "Write an email to the customer about the 8D": "draft",  # a message about an analysis is a draft
            "Where do I write the NCR in MES?": "unknown",
        }
        for text, expected in cases.items():
            self.assertEqual(classify_intent(text), expected, text)

    def test_tool_selection_narrows_but_never_empties(self):
        names = lambda ts: {t.__name__ for t in ts}  # noqa: E731
        how = names(select_tools("app_howto", ERP_ANALYTICS_TOOLS))
        self.assertIn("find_in_code", how)
        self.assertNotIn("get_customer_order_rankings", how)
        data = names(select_tools("data", ERP_ANALYTICS_TOOLS))
        self.assertIn("get_purchase_order_summary", data)
        self.assertNotIn("find_in_code", data)
        self.assertEqual(len(select_tools("unknown", ERP_ANALYTICS_TOOLS)), len(ERP_ANALYTICS_TOOLS))
        self.assertIn("get_manufacturing_master_data", names(select_tools("data", ERP_ANALYTICS_TOOLS)))

    def test_a_permitted_tool_named_outside_the_offered_set_still_runs(self):
        how = select_tools("app_howto", ERP_ANALYTICS_TOOLS)
        runnable = callable_tools(how, ERP_ANALYTICS_TOOLS)
        self.assertIn("get_erp_dashboard_summary", runnable)  # not offered for a how-to question, but runs when asked for
        self.assertTrue({t.__name__ for t in how} <= set(runnable))
        self.assertFalse({"generate_haas_nc_program", "lint_nc_program"} & set(runnable))  # withheld unless offered
        nc = select_tools("nc_cam", ERP_ANALYTICS_TOOLS)
        self.assertIn("generate_haas_nc_program", callable_tools(nc, ERP_ANALYTICS_TOOLS))
        permitted = [t for t in ERP_ANALYTICS_TOOLS if t.__name__ != "get_erp_dashboard_summary"]
        self.assertNotIn("get_erp_dashboard_summary", callable_tools(how, permitted))  # never beyond what the person may use

    def test_nc_program_generators_only_when_the_conversation_is_about_nc_programs(self):
        names = lambda ts: {t.__name__ for t in ts}  # noqa: E731
        gen = {"generate_haas_nc_program", "lint_nc_program"}
        # follow-ups and short questions about NCRs, CAPAs, customers must never reach a G-code generator
        for intent, ctx in [("unknown", "open ncrs"), ("data", "who owns them Which CAPAs are open"),
                            ("unknown", "which is due back first What is out for external processing"), ("data", "which customers")]:
            self.assertFalse(gen & names(select_tools(intent, ERP_ANALYTICS_TOOLS, ctx)), ctx)
        # a real NC request, or a follow-up inside an NC conversation, keeps them
        for intent, ctx in [("nc_cam", "Write an NC program for a bracket"), ("unknown", "make it for fanuc Write an NC program for 4 holes"),
                            ("unknown", "drill 4 holes in a plate")]:
            self.assertTrue(gen <= names(select_tools(intent, ERP_ANALYTICS_TOOLS, ctx)), ctx)
        # without context the old behaviour is unchanged
        self.assertTrue(gen <= names(select_tools("unknown", ERP_ANALYTICS_TOOLS)))
        # a draft gets the data tools, never the generators, even when it names a HAAS machine
        draft = names(select_tools("draft", ERP_ANALYTICS_TOOLS, "Draft an NCR description: 3 of 20 parts, HAAS VF2-SS"))
        self.assertFalse(gen & draft)
        self.assertEqual(draft, names(select_tools("data", ERP_ANALYTICS_TOOLS)) - gen)

    def test_only_a_draft_request_gets_the_draft_note(self):
        text = "Write an email to the customer that 9GN will be 5 days late"
        self.assertIn("Add nothing else", draft_note("draft", text))
        self.assertIn("even if no record was found", draft_note("draft", text))
        self.assertIn("never name a supplier", draft_note("draft", text))
        self.assertIn("Never tell a customer a quotation's outcome", draft_note("draft", text))
        for intent in ("data", "unknown", "nc_cam"):
            self.assertEqual(draft_note(intent, text), "")

    def test_a_challenged_answer_is_checked_before_the_model_agrees(self):
        for text in ("Why did you leave out 1051BA-1691? It is in final QC.", "Why did you say the delay is from our supplier?",
                     "Your list doesn't match the count you gave earlier. Why?", "That's wrong.", "Are you sure?",
                     "I don't think that is right, can you check that again properly?", "Still wrong, check again."):
            self.assertIn("Check before you agree", challenge_note(text, True), text)
            self.assertEqual(challenge_note(text, False), "", text)  # nothing to challenge before a first answer
        for text in ("Which jobs are in final QC?", "List them.", "Only the ones on VMC machines, please.",
                     "How did you get that number?", "Is the right spindle speed for aluminium 12000?"):
            self.assertEqual(challenge_note(text, True), "", text)

    def test_a_written_analysis_is_written_even_without_records_but_keeps_its_causes(self):
        for text in ("Write an 8D report outline for repeated burrs on 9GN parts",
                     "Draft a 5-why for NCR on oversize bore caused by tool wear"):
            note = draft_note(classify_intent(text), text)
            self.assertIn("even if no record was found", note, text)
            self.assertIn("possible ones from general manufacturing practice", note, text)
            self.assertNotIn("Add nothing else", note, text)
        for text in ("What is an 8D report?", "Which CAPAs are open?", "Write an email to the customer about the 8D"):
            self.assertNotIn("ANALYSIS RULES", draft_note(classify_intent(text), text), text)


CODE_ANSWER = (
    "The milestone is completed like this:\n"
    "```javascript\nconst x = async () => { await completeMilestone(id); };\n```\n"
    "It lives in `src/Admin/Orders/MilestoneSection.js` and calls PATCH /sales-order/milestone/complete/:id.\n"
    "Next sentence stays.\n"
)
GCODE_ANSWER = "Program:\n```text\n%\nO1000\nG21 G90\nT1 M6\nG43 H1 Z50.\nM30\n%\n```\nDone.\n"


class TestSanitizer(unittest.TestCase):
    def test_drops_code_paths_and_endpoints_by_default(self):
        out = sanitize_text(CODE_ANSWER)
        self.assertNotIn("```", out)
        self.assertNotIn("MilestoneSection.js", out)
        self.assertNotIn("/sales-order/", out)
        self.assertIn("Next sentence stays.", out)

    def test_keeps_everything_when_user_asks_for_technical_detail(self):
        self.assertTrue(wants_technical("show me the code for milestone completion"))
        self.assertEqual(sanitize_text(CODE_ANSWER, allow_technical=True), CODE_ANSWER)

    def test_strips_thinking_even_when_streamed_and_technical_allowed(self):
        text = "<thinking>plan the answer\nmore thoughts</thinking>\nReal answer.\n"
        for allow in (False, True):
            for size in (1, 5, 100):
                san = StreamSanitizer(allow)
                out = "".join(san.feed(text[i:i + size]) for i in range(0, len(text), size)) + san.flush()
                self.assertEqual(out.strip(), "Real answer.", (allow, size))

    def test_path_replacement_reads_naturally(self):
        out = sanitize_text("Handled in the `src/a/Foo.js` file here.")
        self.assertNotIn("the the", out)
        self.assertNotIn("module file", out)

    def test_keeps_gcode_blocks(self):
        self.assertIn("G43 H1 Z50.", sanitize_text(GCODE_ANSWER))

    def test_streaming_matches_whole_text_for_any_chunking(self):
        whole = sanitize_text(CODE_ANSWER)
        for size in (1, 3, 7, 50):
            san = StreamSanitizer()
            out = "".join(san.feed(CODE_ANSWER[i:i + size]) for i in range(0, len(CODE_ANSWER), size)) + san.flush()
            self.assertEqual(out.rstrip("\n"), whole, size)

    def test_router_stream_sanitizes_model_output(self):
        deltas = [CODE_ANSWER[i:i + 9] for i in range(0, len(CODE_ANSWER), 9)]

        class FakeStream:
            def converse_stream(self, **kwargs):
                events = [{"contentBlockStart": {"contentBlockIndex": 0, "start": {}}}]
                events += [{"contentBlockDelta": {"contentBlockIndex": 0, "delta": {"text": d}}} for d in deltas]
                events += [{"contentBlockStop": {"contentBlockIndex": 0}}, {"messageStop": {"stopReason": "end_turn"}}]
                return {"stream": events}

        async def run():
            router = LLMRouter()
            router._bedrock_client = FakeStream()
            with patch.object(router, "is_bedrock_configured", return_value=True), \
                 patch("core.llm_router.get_system_instruction_async", new=AsyncMock(return_value="sys")):
                chunks = [json.loads(c[6:]) async for c in router.generate_chat_stream(prompt="thanks a lot")]
            return "".join(c.get("text", "") for c in chunks)

        text = asyncio.run(run())
        self.assertNotIn("```", text)
        self.assertNotIn("MilestoneSection.js", text)
        self.assertIn("Next sentence stays.", text)


class TestModeSeparation(unittest.TestCase):
    def test_modes_do_not_share_assistant_answers(self):
        user = {"role": "user", "content": "q"}
        db_reply = {"role": "model", "mode": "database"}
        legacy_reply = {"role": "model"}
        est_reply = {"role": "model", "mode": "ai_estimate"}
        self.assertTrue(all(_keep_for_mode(d, True) for d in (user, est_reply)))
        self.assertFalse(any(_keep_for_mode(d, True) for d in (db_reply, legacy_reply)))
        self.assertTrue(all(_keep_for_mode(d, False) for d in (user, db_reply, legacy_reply)))
        self.assertFalse(_keep_for_mode(est_reply, False))


class TestCodeReadGate(unittest.TestCase):
    def _router(self, replies):
        calls = []

        class Fake:
            def converse(self, modelId, messages, system, inferenceConfig, toolConfig):
                calls.append({"messages": list(messages), "toolConfig": toolConfig})
                return replies[min(len(calls) - 1, len(replies) - 1)]

        router = LLMRouter()
        router._bedrock_client = Fake()
        return router, calls

    def test_howto_answer_without_code_read_is_sent_back_once(self):
        text = lambda t: {"stopReason": "end_turn", "output": {"message": {"role": "assistant", "content": [{"text": t}]}}}  # noqa: E731
        read = {"stopReason": "tool_use", "output": {"message": {"role": "assistant", "content": [
            {"toolUse": {"toolUseId": "r1", "name": "read_code_file", "input": {"file_path": "a.js"}}}]}}}
        router, calls = self._router([text("guess"), read, text("grounded answer")])
        with patch.object(router, "is_bedrock_configured", return_value=True), \
             patch("core.llm_router.get_system_instruction_async", new=AsyncMock(return_value="sys")), \
             patch("core.llm_router._execute_tool", return_value="{}"):
            res = asyncio.run(router.generate_chat(prompt="What happens when a supplier accepts an RFQ offer?"))
        self.assertEqual(res.text, "grounded answer")
        self.assertEqual(calls[1]["toolConfig"].get("toolChoice"), {"any": {}})
        self.assertIn("not read the source code", calls[1]["messages"][-1]["content"][0]["text"])

    def test_last_round_tells_model_to_stop_calling_tools(self):
        use = lambda i: {"stopReason": "tool_use", "output": {"message": {"role": "assistant", "content": [  # noqa: E731
            {"toolUse": {"toolUseId": f"t{i}", "name": "find_in_code", "input": {"query": f"q{i}"}}}]}}}
        replies = [use(i) for i in range(5)] + [{"stopReason": "end_turn", "output": {"message": {"role": "assistant", "content": [{"text": "final"}]}}}]
        router, calls = self._router(replies)
        with patch.object(router, "is_bedrock_configured", return_value=True), \
             patch("core.llm_router.get_system_instruction_async", new=AsyncMock(return_value="sys")), \
             patch("core.llm_router._execute_tool", return_value="{}"):
            res = asyncio.run(router.generate_chat(prompt="how does the quote pricing logic work in the erp"))
        self.assertEqual(res.text, "final")
        last_user = calls[-1]["messages"][-1]["content"]
        self.assertTrue(any("tool budget is used up" in b.get("text", "") for b in last_user))

    def test_tool_call_reported_with_max_tokens_is_still_executed(self):
        use = {"toolUse": {"toolUseId": "t", "name": "lint_nc_program", "input": {"program": "x"}}}
        replies = [{"stopReason": "max_tokens", "output": {"message": {"role": "assistant", "content": [use]}}},
                   {"stopReason": "end_turn", "output": {"message": {"role": "assistant", "content": [{"text": "linted"}]}}}]
        router, calls = self._router(replies)
        with patch.object(router, "is_bedrock_configured", return_value=True), \
             patch("core.llm_router.get_system_instruction_async", new=AsyncMock(return_value="sys")), \
             patch("core.llm_router._execute_tool", return_value="{}") as ex:
            res = asyncio.run(router.generate_chat(prompt="check this nc program for errors please"))
        self.assertEqual(res.text, "linted")
        self.assertEqual(ex.call_count, 1)

    def test_tool_call_with_empty_name_is_dropped_before_resending(self):
        bad = {"toolUse": {"toolUseId": "x", "name": "", "input": {}}}
        replies = [{"stopReason": "tool_use", "output": {"message": {"role": "assistant", "content": [bad, {"text": "hmm"}]}}},
                   {"stopReason": "end_turn", "output": {"message": {"role": "assistant", "content": [{"text": "ok"}]}}}]
        router, calls = self._router(replies)
        with patch.object(router, "is_bedrock_configured", return_value=True), \
             patch("core.llm_router.get_system_instruction_async", new=AsyncMock(return_value="sys")):
            asyncio.run(router.generate_chat(prompt="how many overdue sales orders do we have"))
        self.assertEqual(len(calls), 1)  # nothing valid to run, so the turn ends instead of looping
        for call in calls:
            for m in call["messages"]:
                for b in m["content"]:
                    self.assertNotEqual(b.get("toolUse", {"name": "x"}).get("name"), "")

    def test_empty_model_reply_is_not_stored_and_nudge_keeps_roles_alternating(self):
        empty = {"stopReason": "end_turn", "output": {"message": {"role": "assistant", "content": []}}}
        read = {"stopReason": "tool_use", "output": {"message": {"role": "assistant", "content": [
            {"toolUse": {"toolUseId": "r1", "name": "read_code_file", "input": {"file_path": "a.js"}}}]}}}
        final = {"stopReason": "end_turn", "output": {"message": {"role": "assistant", "content": [{"text": "grounded"}]}}}
        router, calls = self._router([empty, read, final])
        with patch.object(router, "is_bedrock_configured", return_value=True), \
             patch("core.llm_router.get_system_instruction_async", new=AsyncMock(return_value="sys")), \
             patch("core.llm_router._execute_tool", return_value="{}"):
            res = asyncio.run(router.generate_chat(prompt="how does the ncr module work in the mes"))
        self.assertEqual(res.text, "grounded")
        for call in calls:
            msgs = call["messages"]
            self.assertTrue(all(m["content"] for m in msgs), "no empty messages may be sent")
            self.assertTrue(all(a["role"] != b["role"] for a, b in zip(msgs, msgs[1:])), "roles must alternate")

    def test_data_question_is_not_sent_back(self):
        text = {"stopReason": "end_turn", "output": {"message": {"role": "assistant", "content": [{"text": "3 orders"}]}}}
        router, calls = self._router([text])
        with patch.object(router, "is_bedrock_configured", return_value=True), \
             patch("core.llm_router.get_system_instruction_async", new=AsyncMock(return_value="sys")):
            res = asyncio.run(router.generate_chat(prompt="How many overdue sales orders do we have?"))
        self.assertEqual(res.text, "3 orders")
        self.assertEqual(len(calls), 1)


class TestFallbackOrder(unittest.TestCase):
    def test_plain_text_path_tries_nova_last_and_engineering_path_unchanged(self):
        from config import settings
        from core.llm_router import select_bedrock_models
        with patch.object(settings, "BEDROCK_FAST_MODEL", "fast"), patch.object(settings, "BEDROCK_ENG_MODEL", "eng"), \
             patch.object(settings, "BEDROCK_FALLBACK_MODEL", "nova"):
            _, plain = select_bedrock_models("Show open POs", None, None, "auto")
            _, eng = select_bedrock_models("Check GD&T tolerance and CAM setup", None, None, "auto")
        self.assertEqual(plain, ["fast", "eng", "nova"])
        self.assertEqual(eng, ["eng", "fast", "nova"])


if __name__ == "__main__":
    unittest.main()


class FollowUpContext(unittest.TestCase):
    def test_short_followup_carries_previous_question(self):
        from core.intent import followup_note
        note = followup_note("How does it work with zoho?", ["what is the use of company option in the sidebar"])
        self.assertIn("company option", note)

    def test_new_standalone_question_gets_no_note(self):
        from core.intent import followup_note
        self.assertEqual(followup_note("Explain the G83 peck drilling cycle in detail for aluminium parts please", ["x"]), "")
        self.assertEqual(followup_note("How does it work with zoho?", []), "")


class TestTopicChanges(unittest.TestCase):
    def test_a_new_topic_in_the_same_chat_does_not_inherit_the_previous_intent(self):
        from core.intent import nc_context, resolve_intent
        earlier = ["how do I set the work offset G54 on a Haas"]
        self.assertEqual(resolve_intent("Who has the administrator role in MES?", earlier), "unknown")
        self.assertEqual(nc_context("Who has the administrator role in MES?", earlier), "Who has the administrator role in MES?")

    def test_a_short_follow_up_still_inherits(self):
        from core.intent import nc_context, resolve_intent
        self.assertEqual(resolve_intent("give list", ["How many active jobs are there?"]), "data")
        # a follow-up to a draft is a question about it, not a new draft
        self.assertEqual(resolve_intent("why is it late?", ["Write an email to the customer that 9GN will be 5 days late"]), "data")
        self.assertIn("G54", nc_context("make it for fanuc", ["Write an NC program with G54 for a bracket"]))


class TestFreeFormToolsSkipNcrs(unittest.TestCase):
    def test_both_free_form_tools_send_ncr_questions_to_the_ncr_tool(self):
        from services.analytics_tools import aggregate_database_records, query_database_records
        for res in (query_database_records("pl_ncrs", "{}"), aggregate_database_records("PL_NCRS", '[{"$match": {}}]')):
            self.assertIn("get_mes_quality_and_ncr_insights", res["error"])


class TestCustomerRankings(unittest.TestCase):
    def test_value_ranking_leaves_out_cancelled_orders_and_orders_by_money(self):
        try:
            from services.analytics_tools import get_analytics_db, get_customer_order_rankings
            db = get_analytics_db()
            by_count = get_customer_order_rankings(top_n=50)
            by_value = get_customer_order_rankings(top_n=50, sort_by="value")
            live = db["checkouts"].count_documents({"status": {"$nin": ["refunded", "cancelled"]}})
        except Exception as exc:  # noqa: BLE001
            self.skipTest(f"MAKE not reachable: {exc}")
        self.assertEqual(by_value["ranked_by"], "total order value")
        spend = [c["total_spent"] for c in by_value["top_customers"]]
        self.assertEqual(spend, sorted(spend, reverse=True))
        counts = [c["order_count"] for c in by_count["top_customers"]]
        self.assertEqual(counts, sorted(counts, reverse=True))
        self.assertLessEqual(sum(counts), live)

