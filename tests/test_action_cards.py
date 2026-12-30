"""Cards for changes: shown only when asked for and allowed, never a write, and never a claim that something was saved."""
import asyncio
import json
import unittest
from unittest.mock import patch

from bson import ObjectId

from core import llm_router as router_module
from core.access import without_internal_notes
from core.intent import supplier_letter
from core.llm_router import LLMRouter
from schemas.chat import ChatMessage
from services import action_cards
from services.action_cards import asked_changes, card_request, cards_text, comment_without_text, not_saved_note, suggest_comment, suggest_quotation_outcome
from services.analytics_tools import ERP_ANALYTICS_TOOLS

BOTH = ["quotation_outcome", "quotation_comment", "order_comment", "invoice_comment"]
Q0, Q1, ORDER, INVOICE = ObjectId(), ObjectId(), ObjectId(), ObjectId()


class _Rows:
    """A read-only collection: any other method, such as an update, fails the test."""

    def __init__(self, rows):
        self.rows = rows

    def _match(self, row, query):
        for field, want in query.items():
            got = row.get(field)
            if isinstance(want, dict) and "$in" in want:
                if got not in want["$in"]:
                    return False
            elif isinstance(want, dict):
                if str(got).lower() != want["$regex"][1:-1].replace("\\", "").lower():
                    return False
            elif got != want:
                return False
        return True

    def find(self, query, fields=None):
        return [r for r in self.rows if self._match(r, query)]

    def find_one(self, query, fields=None):
        return next(iter(self.find(query)), None)


DB = {
    "quotes": _Rows([
        {"_id": Q1, "RefId": "9GN", "version": 1, "projectName": "Bracket", "quotationOutcome": "HOLD", "quotationOutcomeReason": "Project on HOLD", "quotationOutcomeRemarks": "till May"},
        {"_id": Q0, "RefId": "9GN", "version": 0, "projectName": "Bracket"}]),
    "checkouts": _Rows([{"_id": ORDER, "RefId": "S9GN V-1", "quoteId": Q1}]),
    "invoices": _Rows([{"_id": INVOICE, "invoiceNumber": "PI/26-27/001"}]),
}


class _WithRecords(unittest.TestCase):
    def setUp(self):
        p = patch.object(action_cards, "get_analytics_db", return_value=DB)
        p.start()
        self.addCleanup(p.stop)


class Asking(unittest.TestCase):
    def test_a_request_for_a_change_is_recognised(self):
        for text in ("Mark 9GN as lost, out of capacity", "can you set quotation 9GN to hold", "we lost 9GN on price", "update the outcome of this quote to won",
                     "we've won this one", "please mark this as won"):
            self.assertEqual(asked_changes(text), {"outcome"}, text)
        for text in ("Add a comment to 9GN: customer wants Friday", "leave a note on order S9GN that material is late", "save a comment on this invoice saying paid by cheque",
                     "comment on 9GN that the drawing changed", "add a note to 9GN customer called"):
            self.assertEqual(asked_changes(text), {"comment"}, text)

    def test_questions_drafts_and_other_records_are_not(self):
        for text in ("How do I mark a quotation as lost?", "Which quotations are marked lost?", "how many quotes did we lose this year", "why was 9GN lost", "show comments on 9GN",
                     "write a note to the customer about the delay", "draft an email to the supplier", "put order S9GN on hold", "set the job on hold", "is 9GN won?",
                     "total value of lost quotations", "please explain how to add a comment to an order", "what is overdue", ""):
            self.assertEqual(asked_changes(text), set(), text)

    def test_cards_are_offered_only_when_asked_and_allowed(self):
        def names(text, earlier=(), actions=BOTH):
            return [t.__name__ for t in card_request(text, list(earlier), actions)[0]]
        self.assertEqual(names("mark 9GN as lost"), ["suggest_quotation_outcome"])
        self.assertEqual(names("list overdue orders"), [])
        self.assertEqual(names("out of capacity", ["mark 9GN as lost"]), ["suggest_quotation_outcome"])
        self.assertEqual(names("list overdue orders", ["mark 9GN as lost"]), [])
        self.assertEqual(names("mark 9GN as lost", actions=None), [])  # an app without cards: MES, or an older front end
        tools, rules = card_request("mark 9GN as lost", [], ["quotation_comment"])  # the role may comment but not change quotations
        self.assertEqual(tools, [])
        self.assertIn("role in the ERP does not allow changing a quotation's outcome", rules)
        self.assertEqual(card_request("mark 9GN as lost", [], None), ([], ""))

    def test_a_mes_sign_in_never_gets_one(self):
        with patch.object(action_cards, "current_user", return_value={"source": "mes", "role": "administrator"}):
            self.assertEqual(card_request("mark 9GN as lost", [], BOTH), ([], ""))
            self.assertFalse(comment_without_text("add a comment to 9GN", BOTH))

    def test_a_comment_without_text_is_asked_for(self):
        for text in ("add a comment to 9GN", "Add a comment", "add a comment on this quote.", "leave a note on order S9GN V-1", "add a comment to quotation 9GN"):
            self.assertTrue(comment_without_text(text, BOTH), text)
        for text in ("add a comment to 9GN: call them", "add a comment on this quote saying paid", "mark 9GN as lost"):
            self.assertFalse(comment_without_text(text, BOTH), text)
        long_reply = "The customer called and wants the parts split into two deliveries, the first one before the end of January please"
        self.assertEqual([t.__name__ for t in card_request(long_reply, ["add a comment to 9GN"], BOTH)[0]], ["suggest_comment"])

    def test_the_card_tools_are_not_in_the_normal_list(self):
        self.assertFalse({t.__name__ for t in ERP_ANALYTICS_TOOLS} & {"suggest_quotation_outcome", "suggest_comment"})


class Preparing(_WithRecords):
    def test_an_outcome_card_is_for_the_latest_version_and_shows_what_changes(self):
        card = suggest_quotation_outcome("9GN", "lost", "out of capacity")["card"]
        self.assertEqual((card["record"]["id"], card["record"]["label"]), (str(Q1), "Quotation 9GN V-1"))
        self.assertEqual(card["current"], {"outcome": "HOLD", "reason": "Project on HOLD", "remarks": "till May"})
        self.assertEqual(card["values"], {"outcome": "LOST", "reason": "Out of capacity", "remarks": ""})
        self.assertEqual(suggest_quotation_outcome("9GN-V-0", "won")["card"]["record"]["id"], str(Q0))

    def test_a_reason_the_form_does_not_have_is_left_to_the_user(self):
        self.assertEqual(suggest_quotation_outcome("9GN", "LOST", "too pricey", "said Ravi")["card"]["values"], {"outcome": "LOST", "reason": "", "remarks": "too pricey; said Ravi"})

    def test_nothing_to_save_and_unknown_records_give_no_card(self):
        self.assertIn("already saved", suggest_quotation_outcome("9GN", "HOLD")["note"])
        for res in (suggest_quotation_outcome("77ZZ", "WON"), suggest_quotation_outcome("9GN-V-7", "WON"), suggest_quotation_outcome("9GN", "maybe"), suggest_comment("", "x"),
                    suggest_comment("9GN", " "), suggest_comment("X1", "x", "invoice"), suggest_comment("9GN", "x", "supplier")):
            self.assertIn("error", res)

    def test_comment_cards_name_the_right_record(self):
        quote, order, invoice = suggest_comment("9GN-V-0", " call them "), suggest_comment("S9GN V-1", "x"), suggest_comment("pi/26-27/001", "x", "invoice")
        self.assertEqual(quote["card"], {"kind": "quotation_comment", "record": {"type": "quotation", "id": "9GN", "label": "Quotation 9GN", "name": "Bracket"}, "values": {"comment": "call them"}})
        self.assertEqual((order["card"]["record"]["type"], order["card"]["record"]["id"]), ("order", str(ORDER)))
        self.assertEqual((invoice["card"]["record"]["type"], invoice["card"]["record"]["id"]), ("invoice", str(INVOICE)))

    def test_a_role_gets_comment_cards_only_for_records_it_may_change(self):
        tool = card_request("add a comment to 9GN: x", [], ["quotation_comment"])[0][0]
        self.assertIn("card", tool("9GN", "x"))
        self.assertIn("does not allow comments on sales orders", tool("S9GN V-1", "x")["error"])


class _Model:
    """Stands in for Bedrock: plays the given rounds (text, or a tool call) and keeps what it was sent."""

    def __init__(self, *rounds):
        self.rounds, self.sent = list(rounds), []

    def converse_stream(self, **kwargs):
        self.sent.append(kwargs)
        reply = self.rounds.pop(0)
        if isinstance(reply, str):
            events = [{"contentBlockDelta": {"contentBlockIndex": 0, "delta": {"text": reply}}}, {"contentBlockStop": {"contentBlockIndex": 0}}, {"messageStop": {"stopReason": "end_turn"}}]
        else:
            events = []
            for i, (name, args) in enumerate(reply):
                events += [{"contentBlockStart": {"contentBlockIndex": i, "start": {"toolUse": {"toolUseId": f"t{i}", "name": name}}}},
                           {"contentBlockDelta": {"contentBlockIndex": i, "delta": {"toolUse": {"input": json.dumps(args)}}}}, {"contentBlockStop": {"contentBlockIndex": i}}]
            events.append({"messageStop": {"stopReason": "tool_use"}})
        return {"stream": events}


class InTheChat(_WithRecords):
    def ask(self, model, *texts, actions=BOTH):
        messages = [ChatMessage(role="user" if i % 2 == 0 else "model", content=t) for i, t in enumerate(texts)]

        async def run():
            return [json.loads(c[6:]) async for c in router.generate_chat_stream(messages=messages, system_instruction="test", actions=actions)]
        router = LLMRouter()
        router._bedrock_client = model
        with patch.object(LLMRouter, "is_bedrock_configured", return_value=True):
            events = asyncio.run(run())
        return "".join(e.get("text") or "" for e in events), [e["card"] for e in events if "card" in e], events

    def test_a_card_ends_the_turn_with_fixed_words(self):
        model = _Model([("suggest_quotation_outcome", {"reference": "9GN", "outcome": "LOST", "reason": "Out of capacity"})])
        text, cards, events = self.ask(model, "mark 9GN as lost, out of capacity")
        self.assertEqual(len(cards), 1)
        self.assertIn("saved only if you click Save", text)
        self.assertIn("Quotation 9GN V-1: outcome LOST (Out of capacity)", text)
        self.assertTrue(events[-1]["done"])
        self.assertEqual(len(model.sent), 1)  # no second round to pay for
        self.assertIn("CHANGE RULES", json.dumps(model.sent[0]["messages"]))

    def test_two_records_give_two_cards(self):
        model = _Model([("suggest_comment", {"reference": "9GN", "comment": "late"}), ("suggest_comment", {"reference": "S9GN V-1", "comment": "late"})])
        self.assertEqual([c["record"]["type"] for c in self.ask(model, "add a comment to 9GN and S9GN: late")[1]], ["quotation", "order"])

    def test_other_questions_are_never_offered_the_card_tools(self):
        for text, actions in (("which customer is 9GN for", BOTH), ("mark 9GN as lost", None), ("mark 9GN as lost", [])):
            model = _Model("I cannot do that here.", "I cannot do that here.")
            _, cards, _ = self.ask(model, text, actions=actions)
            self.assertEqual(cards, [])
            self.assertNotIn("suggest_", json.dumps(model.sent[0].get("toolConfig")))

    def test_a_tool_called_without_being_offered_does_not_run(self):
        model = _Model([("suggest_comment", {"reference": "9GN", "comment": "x"})], "Not possible.")
        self.assertEqual(self.ask(model, "which customer is 9GN for")[1], [])

    def test_a_false_claim_is_corrected(self):
        model = _Model("Done, I have marked 9GN as lost.")
        self.assertIn("Nothing has been changed", self.ask(model, "mark 9GN as lost")[0])
        self.assertEqual(not_saved_note("Which quotation do you mean?"), "")

    def test_a_missing_comment_is_asked_for_without_the_model(self):
        model = _Model()
        text, cards, _ = self.ask(model, "add a comment to 9GN")
        self.assertEqual((text, cards, model.sent), (router_module.ASK_COMMENT, [], []))

    def sent_for_a_draft(self, request):
        """Everything the model is sent for this request, in a chat where 9GN was marked LOST and commented on."""
        def query_database_records(collection_name: str = "quotes") -> dict:
            """Read records."""
            return {"records": [{"RefId": "9GN", "projectName": "Bracket", "quotationOutcome": "LOST", "quotationOutcomeReason": "Out of capacity",
                                 "quotationOutcomeRemarks": "no machine free", "adminComments": [{"comment": "slow payer"}]}]}
        outcome = suggest_quotation_outcome("9GN", "LOST", "Out of capacity")["card"]
        comment = suggest_comment("9GN", "slow payer")["card"]
        model = _Model([("query_database_records", {"collection_name": "quotes"})], *["Subject: Quotation 9GN"] * 3)
        with patch.object(router_module, "ERP_ANALYTICS_TOOLS", [query_database_records]):
            self.ask(model, "Mark 9GN as LOST, we were out of capacity. Remarks: no machine free", cards_text([outcome]),
                     "add a comment to 9GN: slow payer", cards_text([comment]), request)
        self.assertGreater(len(model.sent), 1)  # the lookup ran
        return json.dumps(model.sent[-1]["messages"]) + json.dumps(model.sent[-1]["system"])

    def test_an_email_to_a_customer_is_written_without_the_teams_notes(self):
        for request in ("Draft a follow-up email to the customer about quotation 9GN", "Write them an email about this",
                        "Draft an email to the customer that 9GN won't ship this week"):
            sent = self.sent_for_a_draft(request)
            for note in ("out of capacity", "no machine free", "slow payer", "quotationOutcome", "adminComments"):
                self.assertNotIn(note, sent.lower() if note.islower() else sent, request)
            self.assertIn("I am working on Quotation 9GN V-1.", sent)
            self.assertIn("Bracket", sent)

    def test_the_record_lookup_hides_them_too(self):
        def trace_reference(reference: str) -> dict:
            """Trace."""
            return {"quotation": {"sent_to_customer": True, "outcome": {"result": "LOST"}, "admin_comments": [{"comment": "slow payer"}]},
                    "orders": [{"order": "S9GN V-0", "hold_reason": "no supplier"}], "supplier_rfqs": [{"rfq": "9GN-V-0", "supplier_replies": [{"price": 68.2}]}]}
        self.assertEqual(without_internal_notes([trace_reference])[0]("9GN"), {
            "quotation": {"sent_to_customer": True}, "orders": [{"order": "S9GN V-0"}], "supplier_rfqs": [{"rfq": "9GN-V-0"}]})

    def test_an_email_to_a_supplier_leaves_the_customer_out(self):
        def trace_reference(reference: str) -> dict:
            """Trace."""
            return {"customer": {"email": "a@b.c"}, "orders": [{"order": "S9GN V-0", "value_incl_tax": 90, "customer_po": "7"}],
                    "supplier_pos": [{"purchase_order": "S-PLS-1", "amount": 50}]}
        self.assertEqual(without_internal_notes([trace_reference], to_supplier=True)[0]("9GN"),
                         {"orders": [{"order": "S9GN V-0"}], "supplier_pos": [{"purchase_order": "S-PLS-1", "amount": 50}]})
        self.assertIn("customer", without_internal_notes([trace_reference])[0]("9GN"))  # an email to the customer needs them

    def test_who_an_email_is_for(self):
        po, order = "OPEN RECORD: the user has purchase order S-PLS-1 open", "OPEN RECORD: the user has sales order S9GN open"
        for text, page, supplier in (
                ("Draft a follow-up email to the supplier about this purchase order", po, True),
                ("Draft an email about customer order S9GN to our vendor", "", True),
                ("Draft an email to the customer that the supplier is late", po, False),
                ("Draft a delay email to the customer for this order", order, False),
                ("Write them an email about this", po, True), ("Write them an email about this", order, False),
                ("Write a supplier reminder email", "", True)):
            self.assertEqual(supplier_letter(text, page), supplier, text)

    def test_other_drafts_keep_them(self):
        for request in ("Write a report on quotation 9GN", "Draft an email to the sales team about 9GN", "Draft an email to the customer saying why 9GN is lost"):
            sent = self.sent_for_a_draft(request)
            self.assertIn("quotationOutcomeReason", sent, request)
            self.assertIn("slow payer", sent, request)


if __name__ == "__main__":
    unittest.main()
