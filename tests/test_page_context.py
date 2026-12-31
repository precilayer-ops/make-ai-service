"""The chat knows the page behind it: which record is open, under the same access rules as the tools, in both apps."""
import asyncio
import json
import re
import unittest
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch

from bson import ObjectId
from fastapi import FastAPI
from fastapi.testclient import TestClient

from api.deps import get_current_user
from api.v1 import conversations
from api.v1.page_context import router as page_router
from core import access, page_context
from core.identity import set_current_user
from core.llm_router import LLMRouter
from core.page_context import _LIST_PAGES, _RECORD_PAGES, OpenPage, open_page

try:
    from services.analytics_tools import get_analytics_db, get_job_blockers, get_order_blockers, get_quotation_price_breakdown, get_sc_analytics_db, trace_reference
    from services.mes_tools import get_mes_db, get_mes_production_and_wip_summary, get_mes_quality_and_ncr_insights
    from services.shopfloor_reports import get_inspection_report, get_material_disposition_report
    get_analytics_db()["quotes"].estimated_document_count()
    _LIVE = True
except Exception:  # noqa: BLE001
    _LIVE = False

OID = "6650f1c2a9e4b1d2c3f4a5b6"
JOB = f"/preci/job-orders/{OID}"
PROJECTS = Path(__file__).resolve().parents[2]


def reading(path, record):
    """The page at this path, with its record given instead of read from the database."""
    prefix = path[:path.index(OID)]
    return patch.dict(page_context._RECORD_PAGES, {prefix: _RECORD_PAGES[prefix]._replace(read=lambda oid: record)})


class OpenPages(unittest.TestCase):
    def setUp(self):
        set_current_user(None)

    tearDown = setUp

    def test_a_record_page_gives_its_number_facts_and_lookup(self):
        with reading(JOB, ("1051BA-1691", "1051BA-1691", {"status": "In Programming", "due": None})):
            for path in (JOB, JOB + "/", JOB + "/mcs"):
                page = open_page(path)
                self.assertEqual(page.label, "1051BA-1691", path)
                self.assertIn("MES job 1051BA-1691", page.note)
                self.assertIn('{"status": "In Programming"}', page.note)  # an empty field is left out, not shown as null
                self.assertIn('get_mes_production_and_wip_summary(project_query="1051BA-1691")', page.note)
                self.assertTrue(page.prompts)

    def test_it_means_the_new_record_only_after_the_person_opened_it(self):
        with reading(JOB, ("1051BA-1691", "1051BA-1691", {})):
            self.assertIn("even if earlier messages were about another record", open_page(JOB).note)
            self.assertIn("unless it clearly continues your previous answer", open_page(JOB, asked_before_here=True).note)

    def test_a_report_is_never_narrowed_to_the_open_record(self):
        """The exception comes last, after the lookup, so the lookup does not win for "show the disposition report"."""
        with reading(JOB, ("1051BA-1691", "1051BA-1691", {})):
            note = open_page(JOB).note
        self.assertNotIn("a question that names no record means", note)
        self.assertGreater(note.index("asks for a report"), note.rindex("project_query="))
        self.assertIn("without saying 'this' or 'it'", note)  # "write an 8D report for this NCR" is about the open one

    def test_a_list_page_names_only_the_page(self):
        page = open_page("/preci/ncrs")
        self.assertIsNone(page.label)
        self.assertIn("the NCRs page", page.note)
        self.assertIn("How many NCRs are open?", page.prompts)
        self.assertEqual(open_page("/admin/purchase-orders").prompts, ())  # MAKE keeps its own

    def test_other_pages_missing_records_and_errors_add_nothing(self):
        for path in (None, "", "/", "/profile", "/preci/job-orders/new", f"/admin/unknown/{OID}", "/preci/ncrs/{$ne:1}", JOB + "/edit", "/" * 5000):
            self.assertEqual(open_page(path), OpenPage(), path)
        for record in (None, (None, None, {})):
            with reading(JOB, record):
                self.assertEqual(open_page(JOB), OpenPage())
        with patch.dict(page_context._RECORD_PAGES, {"/preci/job-orders/": _RECORD_PAGES["/preci/job-orders/"]._replace(
                read=lambda oid: 1 / 0)}):
            self.assertEqual(open_page(JOB), OpenPage())

    def test_a_question_is_offered_only_with_the_tool_that_answers_it(self):
        inspection = f"/preci/qc-inspections/{OID}"
        set_current_user({"id": "mes:x", "username": "x", "role": "operator", "source": "mes"})
        for allowed, offered in (({"quality": "read"}, False), ({"quality": "read", "production": "read"}, True)):
            pages = {**access.TOOL_PAGES, "get_inspection_report": ("inspections", ["quality"]), "get_job_blockers": ("production", ["production"])}
            with patch.object(access, "role_permissions", return_value=allowed), patch.object(access, "TOOL_PAGES", pages), \
                    reading(inspection, ("INS-1 (914BA-1286)", "914BA-1286", {})):
                page = open_page(inspection)
            self.assertEqual(page.label, "INS-1 (914BA-1286)")
            self.assertEqual("What is blocking this job?" in page.prompts, offered)
            self.assertEqual("get_job_blockers" in page.note, offered)
            self.assertIn('get_inspection_report(job="914BA-1286")', page.note)

    def test_a_role_that_may_not_read_the_record_is_told_nothing(self):
        ncr = f"/preci/ncrs/{OID}"
        set_current_user({"id": "mes:x", "username": "x", "role": "operator", "source": "mes"})
        with patch.object(access, "role_permissions", return_value={"job_orders": "read"}), \
             reading(JOB, ("J-1", "J-1", {})), reading(ncr, ("NCR-1", "NCR-1", {})):
            self.assertEqual(open_page(JOB).label, "J-1")
            self.assertEqual(open_page(ncr), OpenPage())

    def test_a_mes_sign_in_never_reads_a_make_record(self):
        set_current_user({"id": "mes:x", "username": "x", "role": "administrator", "source": "mes"})
        for prefix in _RECORD_PAGES:
            with reading(prefix + OID, ("X-1", "X-1", {})):
                self.assertEqual(open_page(prefix + OID).label, "X-1" if prefix.startswith("/preci/") else None, prefix)

    def test_the_pages_are_routes_of_the_apps(self):
        """A renamed route would silently switch the feature off for that page."""
        apps = {"/admin/": (PROJECTS / "8xp_ndcs_make_frontend/src/App.js", ""),
                "/preci/": (PROJECTS / "precilayer-mes-system/client/src/App.tsx", "/preci/")}
        for root, (source, shown_root) in apps.items():
            if not source.exists():
                self.skipTest(f"{source} is not on this machine")
            routes = {re.sub(r":\w+", ":id", r) for r in re.findall(r'path="([^"]+)"', source.read_text(encoding="utf-8"))}
            for page in [p + ":id" for p in _RECORD_PAGES] + list(_LIST_PAGES):
                if page.startswith(root):
                    self.assertIn(shown_root + page[len(root):], routes, page)


class NewRecordFacts(unittest.TestCase):
    """The facts of a CAPA, an inspection and a disposition, from records made up for the test."""

    def _read(self, reader, collections):
        db = {name: MagicMock(**{"find_one.return_value": one, "find.return_value": many}) for name, (one, many) in collections.items()}
        with patch.object(page_context, "get_mes_db", return_value=db):
            return reader(ObjectId(OID))

    def test_a_capa_says_what_is_left_to_close_it(self):
        number, reference, facts = self._read(page_context._capa, {"pl_capas": ({
            "capaNumber": "CAPA-1", "status": "open", "rootCause": "Wrong offset", "correctiveAction": " ", "ncrIds": ["x"],
            "approvers": [{"signedOffAt": "2026-12-16"}, {}]}, None), "pl_ncrs": (None, [{"ncrNumber": "NCR-7"}])})
        self.assertEqual((number, reference), ("CAPA-1", "CAPA-1"))
        self.assertEqual(facts["not_filled_in"], ["corrective action", "preventive action"])
        self.assertEqual((facts["sign_offs"], facts["ncrs"], facts["effectiveness_verified"]), ("1 of 2 approvers", ["NCR-7"], False))

    def test_an_inspection_names_its_job_and_what_failed(self):
        number, reference, facts = self._read(page_context._inspection, {"qualityinspections": ({
            "inspectionNumber": "INS-00288-41caff99b8bd43608dc564957ea5eff2", "jobKey": "914BA-1286", "status": "failed",
            "characteristics": [{"name": "Bore", "measuredValue": "10.2", "result": "fail"}, {"name": "Length", "result": "pass"}, {"name": "Slot"}]}, None)})
        self.assertEqual((number, reference), ("INS-00288 (914BA-1286)", "914BA-1286"))
        self.assertEqual(facts["failed_checks"], [{"name": "Bore", "measuredValue": "10.2"}])
        self.assertEqual(facts["checks_recorded"], "2 of 3")

    def test_a_disposition_reads_as_the_page_shows_it(self):
        number, reference, facts = self._read(page_context._disposition, {"pl_material_dispositions": ({
            "recordNumber": "MSD-1", "disposition": "UseAsIs", "status": "QC Review", "snapshot": {"jobId": "957BA-1273"}}, None)})
        self.assertEqual((number, reference, facts["status"]), ("957BA-1273 (Use as-is)", "957BA-1273", "QC Review"))


class ChatUsesThePage(unittest.TestCase):
    def tearDown(self):
        set_current_user(None)

    def _client(self):
        app = FastAPI()
        app.include_router(conversations.router)
        app.include_router(page_router)
        app.dependency_overrides[get_current_user] = lambda: {"id": "u1", "userType": "admin", "source": "make"}
        return TestClient(app)

    def test_the_chip_shows_the_record_and_its_questions(self):
        with reading(JOB, ("1051BA-1691", "1051BA-1691", {})):
            got = self._client().get("/page-context", params={"path": JOB}).json()
        self.assertEqual(got["label"], "1051BA-1691")
        self.assertIn({"label": "What is blocking this job?", "prompt": "What is blocking this job?"}, got["prompts"])
        self.assertEqual(self._client().get("/page-context", params={"path": "/x"}).json(), {"label": None, "prompts": []})

    def test_each_message_carries_the_page_it_was_asked_on(self):
        notes = []

        async def fake_stream(**kwargs):
            notes.append(kwargs["page_note"])
            yield 'data: {"text": "ok", "done": true}\n\n'

        async def plain(stream, **kwargs):
            async for chunk in stream:
                yield chunk

        other = JOB.replace("a5b6", "a5b7")
        with patch.object(conversations, "_get_conversations_coll", AsyncMock(return_value=None)), \
             patch.object(conversations, "_get_messages_coll", AsyncMock(return_value=None)), \
             patch.object(conversations, "_allow_mem_fallback", return_value=True), \
             patch.object(conversations, "get_system_instruction_async", AsyncMock(return_value="sys")), \
             patch.object(conversations.llm_router, "generate_chat_stream", fake_stream), \
             patch.object(conversations, "audited_sse_stream", plain), \
             patch.object(conversations, "open_page", lambda path, same: OpenPage(note=f"{path[-1]} {same}")):
            c = self._client()
            conv = c.post("/conversations", json={"title": "t"}).json()["id"]
            for body in ({"page_path": JOB}, {"page_path": JOB}, {"page_path": other}, {}, {"page_path": other, "ai_estimate": True}):
                self.assertEqual(c.post(f"/conversations/{conv}/messages", json={"content": "why is this delayed?", **body}).status_code, 200)
        # first question here, asked again on the same page, another record opened, an app that sends no page, an estimate
        self.assertEqual(notes, ["6 False", "6 True", "7 False", "", ""])

    def _ask(self, answer, page_note):
        calls = []

        class Fake:
            def converse_stream(self, **kwargs):
                calls.append(kwargs["messages"])
                return {"stream": [{"contentBlockStart": {"contentBlockIndex": 0, "start": {}}},
                                   {"contentBlockDelta": {"contentBlockIndex": 0, "delta": {"text": answer}}},
                                   {"contentBlockStop": {"contentBlockIndex": 0}}, {"messageStop": {"stopReason": "end_turn"}}]}

        async def run():
            router = LLMRouter()
            router._bedrock_client = Fake()
            with patch.object(router, "is_bedrock_configured", return_value=True), \
                 patch("core.llm_router.get_system_instruction_async", new=AsyncMock(return_value="sys")):
                return "".join([json.loads(c[6:]).get("text", "") async for c in
                                router.generate_chat_stream(prompt="what is the total of this invoice?", page_note=page_note)])
        return asyncio.run(run()), calls

    def test_the_note_ends_the_question_and_its_facts_may_be_stated(self):
        answer = "Invoice PKPL-12 totals ₹5,936.48."
        text, calls = self._ask(answer, 'OPEN RECORD: customer invoice PKPL-12: {"total_incl_tax": 5936.48}')
        self.assertTrue(calls[0][-1]["content"][-1]["text"].startswith("OPEN RECORD"))
        self.assertEqual((text, len(calls)), (answer, 1))
        _text, calls = self._ask(answer, "")  # the same figure from nowhere is still sent back for correction
        self.assertGreater(len(calls), 1)


@unittest.skipUnless(_LIVE, "database not available")
class LiveRecords(unittest.TestCase):
    def test_the_newest_record_of_every_kind_opens_and_its_lookup_finds_it(self):
        make, sc, mes = get_analytics_db(), get_sc_analytics_db(), get_mes_db()
        records = {"/admin/admin-quote/": make["quotes"], "/admin/orders/": make["checkouts"], "/admin/invoice-details/": make["invoices"],
                   "/admin/purchase-order-details/": sc["purchaseorders"], "/admin/bill-details/": sc["bills"], "/admin/rfq-details/": sc["rfqoffers"],
                   "/admin/offers-details/": sc["rfqoffers"], "/preci/job-orders/": mes["pl_projects"], "/preci/ncrs/": mes["pl_ncrs"],
                   "/preci/qms/capas/": mes["pl_capas"], "/preci/qc-inspections/": mes["qualityinspections"],
                   "/preci/material-dispositions/": mes["pl_material_dispositions"]}
        self.assertEqual(set(records), set(_RECORD_PAGES))
        found = {"trace_reference": lambda r: trace_reference(r)["found"],
                 "get_mes_production_and_wip_summary": lambda r: get_mes_production_and_wip_summary(project_query=r)["total_matching_projects"],
                 "get_mes_quality_and_ncr_insights": lambda r: sum(get_mes_quality_and_ncr_insights(search_query=r)[k] for k in ("ncr_total_matching", "capa_total_matching")),
                 "get_inspection_report": lambda r: get_inspection_report(job=r)["total"],
                 "get_material_disposition_report": lambda r: get_material_disposition_report(search=r)["total"],
                 "get_job_blockers": lambda r: get_job_blockers(r)["found"], "get_order_blockers": lambda r: get_order_blockers(r)["found"],
                 "get_quotation_price_breakdown": lambda r: get_quotation_price_breakdown(r)["found"]}
        for prefix, coll in records.items():
            newest = coll.find_one({"deletedAt": None}, {"_id": 1}, sort=[("_id", -1)])
            with self.subTest(prefix):
                page = open_page(prefix + str(newest["_id"]))
                self.assertTrue(page.label)
                lookups = re.findall(r'(\w+)\(\w+="([^"]+)"\)', page.note)
                self.assertTrue(lookups or prefix == "/admin/bill-details/", page.note)  # a bill with no purchase order has nothing to look up
                for tool, reference in lookups:
                    self.assertTrue(found[tool](reference), page.note)


if __name__ == "__main__":
    unittest.main()
