import unittest
from unittest import mock

from core import access
from core.identity import set_current_user


def _tool(name):
    def fn(operator=None, period=None):
        """doc"""
        return {"operator": operator, "machines": [{"code": "VMC-1", "hourlyRate": 900}]}
    fn.__name__ = name
    return fn


NAMES = ["get_mes_production_and_wip_summary", "get_operator_hours", "get_quoted_vs_actual_variance", "get_sales_analytics",
         "query_database_records", "read_code_file", "get_knowledge_reference", "get_my_work"]


def run_as(role, perms, source="mes"):
    set_current_user({"id": "mes:x", "username": "x", "role": role, "source": source})
    with mock.patch.object(access, "role_permissions", return_value=perms):
        tools, note = access.filter_tools([_tool(n) for n in NAMES])
    return {t.__name__: t for t in tools}, note


class Filtering(unittest.TestCase):
    def tearDown(self):
        set_current_user(None)

    def test_how_to_and_definition_questions_are_never_made_an_access_problem(self):
        _tools, note = run_as("operator", {"production": "read"})
        self.assertIn("How-to questions", note)
        self.assertIn("never refuse one because of the person's role", note)
        self.assertNotIn("source code and server logs are for administrators", note)
        reply = access.denied_tool_reply("read_code_file")
        self.assertIn("get_knowledge_reference", reply["error"])

    def test_make_sign_ins_are_unrestricted_and_read_both(self):
        tools, note = run_as("whatever", {}, "make")
        self.assertEqual(len(tools), len(NAMES))
        self.assertEqual(note, "")

    def test_mes_administrators_get_every_mes_tool_but_no_make_data(self):
        for role in ("administrator", "admin"):
            tools, note = run_as(role, {})
            self.assertEqual(sorted(tools), sorted(set(NAMES) - {"get_quoted_vs_actual_variance", "get_sales_analytics"}))
            self.assertIn("MES shop-floor data only", note)

    def test_a_mes_sign_in_reads_mes_only_even_through_the_free_form_query(self):
        seen = {}
        def query_database_records(collection_name="x", database=None):
            seen["database"] = database
            return {}
        set_current_user({"id": "mes:x", "username": "x", "role": "administrator", "source": "mes"})
        tools, _ = access.filter_tools([query_database_records, _tool("get_sales_analytics")])
        self.assertEqual([t.__name__ for t in tools], ["query_database_records"])
        tools[0](collection_name="invoices", database="make")  # the model asks for MAKE: it still reads MES
        self.assertEqual(seen["database"], "mes")
        set_current_user({"id": "make:a", "username": "a", "role": "admin", "source": "make"})
        self.assertEqual(len(access.filter_tools([query_database_records, _tool("get_sales_analytics")])[0]), 2)

    def test_no_user_means_no_restriction(self):
        set_current_user(None)
        self.assertEqual(len(access.filter_tools([_tool(n) for n in NAMES])[0]), len(NAMES))

    def test_pages_unlock_their_topics_only(self):
        tools, note = run_as("operator", {"production": "read", "time_tracking": "read"})
        self.assertIn("get_mes_production_and_wip_summary", tools)
        self.assertIn("get_operator_hours", tools)
        self.assertIn("get_knowledge_reference", tools)
        self.assertIn("get_my_work", tools)
        for blocked in ("get_quoted_vs_actual_variance", "get_sales_analytics", "query_database_records", "read_code_file"):
            self.assertNotIn(blocked, tools)
        self.assertIn("MES shop-floor data only", note)

    def test_page_with_none_or_missing_does_not_unlock(self):
        tools, _ = run_as("x", {"production": "none"})
        self.assertNotIn("get_mes_production_and_wip_summary", tools)

    def test_unknown_or_inactive_role_gets_only_open_tools(self):
        tools, _ = run_as("ghost", None)
        self.assertEqual(sorted(tools), ["get_knowledge_reference", "get_my_work", "get_operator_hours"])  # own hours only
        self.assertTrue(tools["get_operator_hours"](operator="Anil").get("access_denied"))

    def test_own_hours_allowed_without_time_tracking_but_not_others(self):
        tools, _ = run_as("technician", {"production": "read"})
        fn = tools["get_operator_hours"]
        self.assertTrue(fn(operator="me").get("operator") == "me")
        self.assertTrue(fn(operator="Anil Yadav").get("access_denied"))
        self.assertTrue(fn().get("access_denied"))

    def test_money_fields_hidden_without_reports(self):
        tools, note = run_as("operator", {"production": "read", "time_tracking": "read"})
        self.assertNotIn("hourlyRate", str(tools["get_operator_hours"](operator="me")))
        self.assertIn("hourly rates", note)

    def test_money_fields_kept_with_reports(self):
        tools, _ = run_as("project_engineer", {"production": "read", "time_tracking": "read", "reports": "read"})
        self.assertIn("hourlyRate", str(tools["get_operator_hours"](operator="me")))

    def test_legacy_role_names_resolve_like_mes(self):
        self.assertEqual(access.resolve_role("sales"), "project_manager")
        self.assertEqual(access.resolve_role("admin"), "administrator")


class LiveMatrix(unittest.TestCase):
    def setUp(self):
        try:
            import services.analytics_tools  # noqa: F401
            access._cache.clear()
            self.admin = access.role_permissions("administrator")
        except Exception as exc:  # noqa: BLE001
            self.skipTest(f"MES not reachable: {exc}")
        if not self.admin:
            self.skipTest("no roles on this MES")

    def tearDown(self):
        set_current_user(None)

    def test_every_tool_with_a_page_mapping_exists(self):
        from services.analytics_tools import ERP_ANALYTICS_TOOLS
        names = {t.__name__ for t in ERP_ANALYTICS_TOOLS}
        for n in list(access.TOOL_PAGES) + list(access.ADMIN_ONLY):
            self.assertIn(n, names, n)

    def test_mapped_pages_are_real_mes_pages(self):
        known = set(self.admin)
        for name, (_, pages) in access.TOOL_PAGES.items():
            for p in pages:
                self.assertIn(p, known, f"{name}: {p}")

    def test_operator_cannot_reach_costs_or_sales(self):
        from services.analytics_tools import ERP_ANALYTICS_TOOLS
        set_current_user({"id": "mes:x", "username": "x", "role": "operator", "source": "mes"})
        names = {t.__name__ for t in access.filter_tools(ERP_ANALYTICS_TOOLS)[0]}
        self.assertNotIn("get_quoted_vs_actual_variance", names)
        self.assertNotIn("get_sales_analytics", names)
        self.assertNotIn("query_database_records", names)
        self.assertIn("get_mes_production_and_wip_summary", names)


if __name__ == "__main__":
    unittest.main()


class DeniedReply(unittest.TestCase):
    def tearDown(self):
        set_current_user(None)

    def test_calling_a_blocked_tool_gives_a_clear_refusal(self):
        from core.llm_router import _execute_tool
        set_current_user({"id": "mes:x", "username": "x", "role": "operator", "source": "mes"})
        out = _execute_tool({}, "get_sales_analytics", {})
        self.assertIn("access_denied", out)
        self.assertIn("MES data only", out)
        self.assertIn("Unknown tool", _execute_tool({}, "no_such_tool", {}))
        set_current_user(None)
        self.assertIn("Unknown tool", _execute_tool({}, "get_sales_analytics", {}))
