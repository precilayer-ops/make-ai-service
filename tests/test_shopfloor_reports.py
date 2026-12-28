import unittest
from datetime import datetime
from unittest import mock

from core.intent import classify_intent
from services.shopfloor_reports import parse_period

TODAY = datetime(2026, 12, 16)  # a Wednesday


class Periods(unittest.TestCase):
    def test_relative_periods(self):
        s, e, _ = parse_period("this week", TODAY)
        self.assertEqual((s, e), (datetime(2026, 12, 14), datetime(2026, 12, 21)))
        s, e, _ = parse_period("last week", TODAY)
        self.assertEqual((s, e), (datetime(2026, 12, 7), datetime(2026, 12, 14)))
        s, e, _ = parse_period("last month", TODAY)
        self.assertEqual((s, e), (datetime(2026, 11, 1), datetime(2026, 12, 1)))
        s, e, _ = parse_period("last 30 days", TODAY)
        self.assertEqual((s, e), (datetime(2026, 11, 17), datetime(2026, 12, 17)))

    def test_quarters(self):
        self.assertEqual(parse_period("this quarter", TODAY)[:2], (datetime(2026, 10, 1), datetime(2027, 1, 1)))
        self.assertEqual(parse_period("last quarter", TODAY)[:2], (datetime(2026, 7, 1), datetime(2026, 10, 1)))
        self.assertEqual(parse_period("last quarter", datetime(2027, 2, 3))[:2], (datetime(2026, 10, 1), datetime(2027, 1, 1)))

    def test_last_month_in_january_goes_to_previous_year(self):
        s, e, _ = parse_period("last month", datetime(2027, 1, 10))
        self.assertEqual((s, e), (datetime(2026, 12, 1), datetime(2027, 1, 1)))

    def test_named_months_and_years(self):
        self.assertEqual(parse_period("2026-11", TODAY)[:2], (datetime(2026, 11, 1), datetime(2026, 12, 1)))
        self.assertEqual(parse_period("november", TODAY)[:2], (datetime(2026, 11, 1), datetime(2026, 12, 1)))
        self.assertEqual(parse_period("Dec 2025", TODAY)[:2], (datetime(2025, 12, 1), datetime(2026, 1, 1)))
        self.assertEqual(parse_period("2026", TODAY)[:2], (datetime(2026, 1, 1), datetime(2027, 1, 1)))

    def test_a_month_later_than_today_means_last_year(self):
        self.assertEqual(parse_period("march", datetime(2026, 2, 5))[0], datetime(2025, 3, 1))

    def test_empty_or_unknown_means_all_time_and_says_so(self):
        self.assertEqual(parse_period("", TODAY)[:2], (None, None))
        s, e, label = parse_period("whenever", TODAY)
        self.assertIsNone(s)
        self.assertIn("not understood", label)


class Routing(unittest.TestCase):
    def test_shopfloor_questions_are_data_questions(self):
        for q in ("breakdowns on UMC500 in november", "what is our scrap rate this month", "first pass yield last month", "pm due this week"):
            self.assertEqual(classify_intent(q), "data", q)


class MyWorkWithNothingOnRecord(unittest.TestCase):
    def test_an_office_account_is_told_it_is_known_but_has_no_shop_floor_records(self):
        try:
            import services.analytics_tools  # noqa: F401
            from core.identity import set_current_user
            from services.shopfloor_reports import get_my_work
            set_current_user({"id": "mes:no_such_operator_xyz", "username": "no_such_operator_xyz", "name": "No Such Operator", "role": "administrator", "source": "mes"})
            r = get_my_work()
        except Exception as exc:  # noqa: BLE001
            self.skipTest(f"MES not reachable: {exc}")
        if "error" in r:
            self.skipTest(r["error"])
        self.assertIn("You DO know who is asking", r["nothing_on_record"])
        self.assertEqual(r["roster"], [])


if __name__ == "__main__":
    unittest.main()


class LiveReconciliation(unittest.TestCase):
    """The report totals must equal the raw MES collections (skipped when MES is unreachable)."""

    def setUp(self):
        try:
            import services.analytics_tools  # noqa: F401  (loads the tool modules in the right order)
            from services.mes_tools import get_mes_db
            self.db = get_mes_db()
            self.db["downtimelogs"].estimated_document_count()
        except Exception as exc:  # noqa: BLE001
            self.skipTest(f"MES not reachable: {exc}")

    def test_all_time_downtime_matches_the_collection(self):
        from services.shopfloor_reports import get_downtime_report
        r = get_downtime_report()
        raw = list(self.db["downtimelogs"].aggregate([{"$group": {"_id": None, "n": {"$sum": 1}, "m": {"$sum": {"$ifNull": ["$durationMinutes", 0]}}}}]))[0]
        self.assertEqual((r["total_events"], r["total_minutes"]), (raw["n"], raw["m"]))

    def test_month_groups_add_up_to_the_total(self):
        from services.shopfloor_reports import get_downtime_report
        r = get_downtime_report(group_by="month", limit=50)
        self.assertEqual(sum(g["events"] for g in r["groups"]), r["total_events"])

    def test_open_ncr_count_matches(self):
        from services.shopfloor_reports import get_quality_period_report
        r = get_quality_period_report()
        self.assertEqual(r["open_ncrs_count"], self.db["pl_ncrs"].count_documents({"status": "open"}))


class MachineBrandRouting(unittest.TestCase):
    def test_brand_with_a_data_cue_is_data(self):
        self.assertEqual(classify_intent("total downtime for HAAS UMC500 in november"), "data")
        self.assertEqual(classify_intent("how many breakdowns on the HAAS VF2"), "data")

    def test_brand_alone_is_still_cam(self):
        self.assertEqual(classify_intent("what feed should I use on the haas vf2"), "nc_cam")
        self.assertEqual(classify_intent("write a g-code program for a haas"), "nc_cam")


class RosterAndHours(unittest.TestCase):
    def test_names_compare_across_username_and_display_name(self):
        from services.shopfloor_reports import _person_key, _display_name
        self.assertEqual(_person_key("anil_yadav"), _person_key("Anil Yadav"))
        self.assertEqual(_display_name("biru_yadav"), "Biru Yadav")
        self.assertEqual(_display_name("Rajesh  Kanse"), "Rajesh Kanse")

    def test_shift_and_hours_questions_are_data(self):
        for q in ("who is on night shift tomorrow", "who is absent today", "who forgot to clock out", "how many hours did Anil log", "any overtime this week"):
            self.assertEqual(classify_intent(q), "data", q)


class LiveRosterAndHours(unittest.TestCase):
    def setUp(self):
        try:
            import services.analytics_tools  # noqa: F401
            from services.mes_tools import get_mes_db
            self.db = get_mes_db()
            self.db["timelogs"].estimated_document_count()
        except Exception as exc:  # noqa: BLE001
            self.skipTest(f"MES not reachable: {exc}")

    def test_all_time_hours_match_the_collection(self):
        from services.shopfloor_reports import get_operator_hours
        r = get_operator_hours(limit=60)
        raw = list(self.db["timelogs"].aggregate([{"$match": {"clockOutTime": {"$ne": None}}}, {"$group": {"_id": None, "n": {"$sum": 1}, "h": {"$sum": {"$ifNull": ["$totalHours", 0]}}}}]))[0]
        self.assertEqual(r["completed_entries"], raw["n"])
        self.assertAlmostEqual(r["total_hours"], raw["h"], delta=0.1)
        self.assertEqual(r["open_entries_count"], self.db["timelogs"].count_documents({"clockOutTime": None}))

    def test_roster_row_count_matches(self):
        from services.shopfloor_reports import get_shift_roster
        r = get_shift_roster(period="2026-12")
        raw = self.db["pl_shift_rosters"].count_documents({"date": {"$gte": datetime(2026, 12, 1), "$lt": datetime(2027, 1, 1)}})
        self.assertEqual(r["roster_rows_matching"], raw)


class NextPeriods(unittest.TestCase):
    def test_next_week_and_next_month(self):
        self.assertEqual(parse_period("next week", TODAY)[:2], (datetime(2026, 12, 21), datetime(2026, 12, 28)))
        self.assertEqual(parse_period("next month", TODAY)[:2], (datetime(2027, 1, 1), datetime(2027, 2, 1)))


class DashboardSummary(unittest.TestCase):
    def setUp(self):
        try:
            import services.analytics_tools  # noqa: F401
            from services.shopfloor_reports import get_mes_dashboard_summary
            self.r = get_mes_dashboard_summary()
        except Exception as exc:  # noqa: BLE001
            self.skipTest(f"MES not reachable: {exc}")
        if "error" in self.r:
            self.skipTest(self.r["error"])

    def test_active_is_every_stage_except_dispatched_cancelled_unplanned(self):
        stages = self.r["jobs_per_stage"]
        self.assertEqual(self.r["active_jobs"], sum(c for s, c in stages.items() if s not in ("Dispatched", "Cancelled", "Unplanned")))

    def test_attention_is_the_three_disjoint_groups(self):
        r = self.r
        self.assertEqual(r["needs_attention_jobs"], r["overdue_jobs"] + r["unplanned_past_due_jobs"] + r["on_hold_jobs"])

    def test_on_hold_equals_its_stage_count(self):
        self.assertEqual(self.r["on_hold_jobs"], self.r["jobs_per_stage"].get("On Hold", 0))

    def test_the_production_list_marks_overdue_jobs_by_the_dashboard_rule(self):
        # The chat once called jobs in external processing due in 2027 overdue: only the dashboard's rule makes a job overdue.
        from services.mes_tools import get_mes_db, get_mes_production_and_wip_summary

        def effective(p):
            s = p.get("status")
            if s in ("Dispatched", "Cancelled"):
                return s
            if p.get("manufacturingMode") == "Outsourced":
                return p.get("externalStatus") or (s if s == "Ready to Dispatch" else "Planned")
            return s or "Unplanned"

        self.assertEqual(get_mes_production_and_wip_summary(limit=1)["overdue_matching_projects"], self.r["overdue_jobs"])
        now = datetime.utcnow()
        for status in ("In External Processing", "open"):
            r = get_mes_production_and_wip_summary(status=status, limit=40)
            docs = {p["projectId"]: p for p in get_mes_db()["pl_projects"].find({"projectId": {"$in": [j["projectId"] for j in r["projects"]]}})}
            for j in r["projects"]:
                p = docs[j["projectId"]]
                want = isinstance(p.get("dueDate"), datetime) and p["dueDate"] < now and effective(p) not in ("Unplanned", "On Hold", "Dispatched", "Cancelled")
                self.assertEqual(j["overdue"], want, j["projectId"])
            if r["total_matching_projects"] <= 40:
                self.assertEqual(r["overdue_matching_projects"], sum(j["overdue"] for j in r["projects"]))


class FollowUps(unittest.TestCase):
    def test_retry_messages_carry_the_previous_question(self):
        from core.intent import followup_note
        prev = ["who is working on current parts?"]
        for t in ("check again", "are you sure?", "try again", "that is wrong", "recheck"):
            self.assertIn("who is working on current parts", followup_note(t, prev), t)
        self.assertIn("list the records the earlier answer counted", followup_note("give list", ["how many quotations in the system?"]))

    def test_new_questions_get_no_note(self):
        from core.intent import followup_note
        for t in ("Which jobs are in programming?", "what is the stock of 6061 bar"):
            self.assertEqual(followup_note(t, ["who is working on current parts?"]), "", t)

    def test_who_is_working_routes_to_data(self):
        for q in ("who is working on current parts?", "is anyone working on 1031BA-1492", "who is running jobs right now"):
            self.assertEqual(classify_intent(q), "data", q)


class LiveClockedIn(unittest.TestCase):
    def setUp(self):
        try:
            import services.analytics_tools  # noqa: F401
            from services.mes_tools import get_mes_db
            from services.shopfloor_reports import get_clocked_in_now
            self.db, self.tool = get_mes_db(), get_clocked_in_now
            self.r = get_clocked_in_now()
        except Exception as exc:  # noqa: BLE001
            self.skipTest(f"MES not reachable: {exc}")
        if "error" in self.r:
            self.skipTest(self.r["error"])

    def test_every_open_entry_is_either_working_or_forgotten(self):
        open_n = self.db["timelogs"].count_documents({"clockOutTime": None})
        self.assertEqual(self.r["working_now_count"] + self.r["likely_forgotten_clock_outs_count"], open_n)

    def test_timers_running_counts_every_open_timer_like_shop_floor_now(self):
        # MES once said 0 timers were running while the dashboard's Shop Floor Now listed 9 (all older than a day).
        self.assertEqual(self.r["timers_running_count"], self.db["timelogs"].count_documents({"clockOutTime": None}))

    def test_window_splits_by_age(self):
        for e in self.r["working_now"]:
            self.assertLessEqual(e["open_for_hours"], 24)
        for e in self.r["likely_forgotten_clock_outs"]:
            self.assertGreater(e["open_for_hours"], 24)

    def test_operator_hours_count_forgotten_clock_outs_as_entries_and_as_people(self):
        from services.shopfloor_reports import get_operator_hours
        r = get_operator_hours()
        rows = r["likely_forgotten_clock_outs"]
        if r["likely_forgotten_clock_outs_count"] > len(rows):
            self.skipTest("more forgotten entries than the tool lists")
        self.assertEqual(r["likely_forgotten_clock_outs_count"], len(rows))
        self.assertEqual(r["people_with_likely_forgotten_clock_outs"], len({"".join(c for c in (o.get("operatorName") or "").lower() if c.isalnum()) for o in rows}))
        self.assertIn("more than 12 hours", r["likely_forgotten_rule"])
        self.assertIn("more than 20 hours", get_operator_hours(open_entries_hours=20)["likely_forgotten_rule"])

    def test_a_period_word_in_the_project_argument_is_not_a_project_filter(self):
        from services.shopfloor_reports import get_operator_hours
        r = get_operator_hours(period="last 30 days", project="last 30 days")
        self.assertIsNone(r["project_filter"])
        self.assertEqual(r["completed_entries"], get_operator_hours(period="last 30 days")["completed_entries"])

    def test_me_in_machine_argument_is_treated_as_operator(self):
        r = self.tool(machine="me")
        self.assertIsNone(r.get("machine_filter"))


class WeekdayPeriods(unittest.TestCase):
    TODAY = datetime(2026, 12, 20)  # a Sunday

    def test_weekday_names_and_tomorrow(self):
        from services.shopfloor_reports import parse_period
        s, e, label = parse_period("saturday", self.TODAY)
        self.assertEqual((s, e), (datetime(2026, 12, 26), datetime(2026, 12, 27)))
        self.assertIn("Saturday 26 December 2026", label)
        self.assertEqual(parse_period("this saturday", self.TODAY)[0], datetime(2026, 12, 26))
        self.assertEqual(parse_period("next saturday", self.TODAY)[0], datetime(2026, 12, 26))
        self.assertEqual(parse_period("sunday", self.TODAY)[0], datetime(2026, 12, 20))  # today counts
        self.assertEqual(parse_period("tomorrow", self.TODAY)[:2], (datetime(2026, 12, 21), datetime(2026, 12, 22)))


class _LateEveningUtc(datetime):
    @classmethod
    def utcnow(cls):
        return datetime(2026, 12, 23, 19, 7)  # 00:37 on 24 December in India


class TodayNote(unittest.TestCase):
    def test_model_is_told_the_current_year(self):
        from core.prompts import today_note
        note = today_note()
        self.assertIn(str(datetime.utcnow().year), note)
        self.assertIn("never assume an earlier year", note)

    def test_today_is_the_date_in_india(self):
        from core.prompts import today_note
        with mock.patch("services.shopfloor_reports.datetime", _LateEveningUtc), mock.patch("core.prompts.datetime", _LateEveningUtc):
            self.assertEqual(parse_period("yesterday")[:2], (datetime(2026, 12, 23), datetime(2026, 12, 24)))
            self.assertIn("Thursday 24 December 2026", today_note())


class LiveUsersAndNcrs(unittest.TestCase):
    def setUp(self):
        try:
            import services.analytics_tools  # noqa: F401
            from services.mes_tools import get_mes_db, get_mes_quality_and_ncr_insights
            from services.shopfloor_reports import get_mes_users_summary
            self.db = get_mes_db()
            self.users = get_mes_users_summary()
            self.ncr = get_mes_quality_and_ncr_insights(search_query="no-such-text-xyz")
        except Exception as exc:  # noqa: BLE001
            self.skipTest(f"MES not reachable: {exc}")
        if "error" in self.users or "error" in self.ncr:
            self.skipTest("MES tool error")

    def test_user_counts_match_the_users_collection_and_hide_private_fields(self):
        self.assertEqual(self.users["total_users"], self.db["users"].count_documents({}))
        self.assertEqual(sum(self.users["users_by_role"].values()), self.users["total_users"])
        self.assertTrue({"email", "password", "passwordHash"}.isdisjoint(self.users["users"][0].keys()))

    def test_role_filter_lists_only_that_role(self):
        from services.shopfloor_reports import get_mes_users_summary
        r = get_mes_users_summary(role="administrator")
        self.assertEqual(r["users_listed"], self.db["users"].count_documents({"role": "administrator"}))

    def test_ncr_whole_register_figures_ignore_a_filter_that_matches_nothing(self):
        self.assertEqual(self.ncr["ncr_total_matching"], 0)
        self.assertEqual(self.ncr["all_ncrs_by_status"]["total"], self.db["pl_ncrs"].count_documents({}))
        self.assertEqual(self.ncr["all_ncrs_by_status"].get("open", 0), self.db["pl_ncrs"].count_documents({"status": "open"}))


class LiveNcrOwners(unittest.TestCase):
    def test_owner_is_a_name_or_none_never_an_id(self):
        try:
            import services.analytics_tools  # noqa: F401
            from services.mes_tools import get_mes_quality_and_ncr_insights
            r = get_mes_quality_and_ncr_insights(limit=40)
        except Exception as exc:  # noqa: BLE001
            self.skipTest(f"MES not reachable: {exc}")
        if "error" in r:
            self.skipTest(r["error"])
        for n in r["ncrs"]:
            self.assertNotIn("ownerId", n)
            self.assertIn("owner", n)
            self.assertTrue(n["owner"] is None or isinstance(n["owner"], str))


class JobProgressAndStatusChanges(unittest.TestCase):
    def test_days_after_due_compares_calendar_days(self):
        from services.shopfloor_reports import days_after_due
        due = datetime(2026, 12, 18)
        self.assertEqual(days_after_due(datetime(2026, 12, 22, 10, 37), due), 4)
        self.assertEqual(days_after_due(datetime(2026, 12, 18, 23, 59), due), 0)
        self.assertEqual(days_after_due(datetime(2026, 12, 15, 9, 0), due), -3)
        self.assertIsNone(days_after_due(None, due))
        self.assertIsNone(days_after_due(datetime(2026, 12, 22), None))

    def test_parts_left_follow_the_kiosk_rule(self):
        from services.shopfloor_reports import job_quantities
        r = job_quantities({"projectId": "J", "totalQty": 25, "status": "In Production"}, {"produced": 18, "rejected": 3})
        self.assertEqual((r["made_so_far"], r["rejected_so_far"], r["left_to_make"], r["left_for_good_parts"]), (18, 3, 7, 10))
        self.assertEqual(job_quantities({"projectId": "J", "totalQty": 5}, None)["left_to_make"], 5)
        self.assertEqual(job_quantities({"projectId": "J", "totalQty": 5}, {"produced": 7, "rejected": 0})["left_to_make"], 0)

    def test_a_job_with_final_quantities_has_nothing_left(self):
        from services.shopfloor_reports import job_quantities
        r = job_quantities({"projectId": "J", "totalQty": 10, "finalProducedQty": 10, "finalRejectedQty": 1}, {"produced": 4, "rejected": 0})
        self.assertEqual((r["final_produced"], r["final_rejected"], r["left_to_make"], r["made_so_far"]), (10, 1, 0, None))

    def test_the_latest_move_into_a_status_is_found_in_the_changelog(self):
        from services.shopfloor_reports import last_status_change
        log = [{"at": 1, "by": "a", "note": "Status: Planned → On Hold"}, {"at": 2, "by": "b", "note": "Status: On Hold → Planned"},
               {"at": 3, "by": "c", "note": "Planned RM: — → Round Bar"}, {"at": 4, "by": "d", "note": "Status: Ready for Production → On Hold"},
               {"at": 5, "by": "Bulk dispatch script", "note": "Status: Ready to Dispatch → Dispatched (bulk close from Ready to Dispatch; dated 2026-10-01)"}]
        self.assertEqual(last_status_change(log, "On Hold"), {"at": 4, "by": "d", "from_status": "Ready for Production", "note": log[3]["note"]})
        self.assertEqual(last_status_change(log, "Dispatched")["from_status"], "Ready to Dispatch")
        self.assertIsNone(last_status_change(log, "Cancelled"))
        self.assertIsNone(last_status_change(None, "On Hold"))

    def test_a_status_line_inside_a_multi_field_edit_and_the_external_stage_are_found(self):
        from services.shopfloor_reports import last_status_change
        log = [{"at": 1, "by": "a", "note": "Priority: Low → High\nStatus: In QC → On Hold\nExternal Proc Cost (₹): — → 0"},
               {"at": 2, "by": "b", "note": "RM Status: Ordered → On Hold"},
               {"at": 3, "by": "c", "note": "Supplier: — → Acme\nExternal Stage: In Production → On Hold"}]
        self.assertEqual(last_status_change(log, "On Hold"), {"at": 1, "by": "a", "from_status": "In QC", "note": log[0]["note"]})
        self.assertEqual(last_status_change(log, "On Hold", "External Stage")["from_status"], "In Production")


class LiveDispatchHoldAndWear(unittest.TestCase):
    def setUp(self):
        try:
            from services.mes_tools import get_mes_db
            self.db = get_mes_db()
            self.db["pl_projects"].count_documents({"status": "On Hold"})
        except Exception as exc:  # noqa: BLE001
            self.skipTest(f"MES not reachable: {exc}")

    def test_dispatches_are_dated_by_completion_like_the_job_page(self):
        from services.shopfloor_reports import get_dispatch_report, parse_period
        start, end, _ = parse_period("last 30 days")
        r = get_dispatch_report("last 30 days", limit=100)
        self.assertEqual(r["dispatched_count"], self.db["pl_projects"].count_documents({"status": "Dispatched", "completedAt": {"$gte": start, "$lt": end}}))
        self.assertTrue(all(start <= datetime.fromisoformat(j["dispatched_at"]) < end for j in r["jobs"]))

    def test_one_job_lookup_gives_its_own_status_not_the_shop_wide_count(self):
        from services.shopfloor_reports import get_dispatch_report
        live = self.db["pl_projects"].find_one({"status": {"$nin": ["Dispatched", "Cancelled"]}}, {"projectId": 1, "status": 1})
        r = get_dispatch_report(project=live["projectId"])
        self.assertEqual(r["dispatched_count"], 0)
        self.assertIn({"project": live["projectId"], "status": live["status"]}, [{"project": j["project"], "status": j["status"]} for j in r["not_dispatched"]])
        self.assertNotIn("dispatched_jobs_without_a_dispatch_date", r)
        done = self.db["pl_projects"].find_one({"status": "Dispatched", "completedAt": {"$type": "date"}}, {"projectId": 1})
        r = get_dispatch_report(project=done["projectId"])
        self.assertIn(done["projectId"], [j["project"] for j in r["jobs"]])
        self.assertNotIn("not_dispatched", r)

    def test_quantity_is_what_was_dispatched_when_mes_recorded_it(self):
        from services.shopfloor_reports import get_dispatch_report
        part = self.db["pl_projects"].find_one({"status": "Dispatched", "fulfillment.dispatchedQty": {"$gt": 0},
                                               "$expr": {"$ne": ["$fulfillment.dispatchedQty", "$totalQty"]}}, {"projectId": 1, "totalQty": 1, "fulfillment": 1})
        if not part:
            self.skipTest("no partly dispatched job")
        row = next(j for j in get_dispatch_report(project=part["projectId"])["jobs"] if j["project"] == part["projectId"])
        self.assertEqual((row["quantity"], row["ordered"]), (part["fulfillment"]["dispatchedQty"], part["totalQty"]))

    def test_on_hold_jobs_match_the_dashboard_and_no_reason_is_invented(self):
        from services.shopfloor_reports import get_mes_dashboard_summary, get_on_hold_jobs
        r = get_on_hold_jobs(limit=100)
        self.assertEqual(r["on_hold_jobs_count"], get_mes_dashboard_summary()["on_hold_jobs"])
        self.assertTrue(all("reason" not in j for j in r["on_hold_jobs"]))
        self.assertEqual(r["qc_holds_count"], self.db["qualityinspections"].count_documents({"qcBoardStage": "on_hold", "deletedAt": None}))

    def test_wear_and_minimum_stock_are_answered_from_what_mes_records(self):
        from services.shopfloor_reports import get_raw_material_report, get_tooling_report
        t = get_tooling_report()
        self.assertEqual(len(t["worn_tools_on_machines"]), self.db["pl_machine_tool_slots"].count_documents({"edgeStatus": {"$in": ["WORN", "CHIPPED", "SPENT"]}}))
        self.assertIn("does not track tool life", t["wear_note"])
        self.assertEqual(get_tooling_report(machine="no such machine xyz")["worn_tools_on_machines"], [])
        self.assertIn("no minimum", get_raw_material_report()["minimum_stock_note"])

    def test_finished_quantities_are_jobs_finished_in_the_period_not_jobs_edited_in_it(self):
        from services.shopfloor_reports import get_quality_period_report, parse_period
        start, end, _ = parse_period("last 30 days")
        finished = {"$ifNull": ["$prodCompleteDate", "$finalQtyCapturedAt"]}
        jobs = list(self.db["pl_projects"].find({"finalProducedQty": {"$gt": 0}, "$expr": {"$and": [{"$gte": [finished, start]}, {"$lt": [finished, end]}]}},
                                                {"finalProducedQty": 1, "projectId": 1}))
        q = get_quality_period_report("last 30 days")["finished_quantities"]
        self.assertEqual((q["projects"], q["produced"]), (len(jobs), sum(j["finalProducedQty"] for j in jobs)))
        self.assertEqual(len(q["jobs"]), min(len(jobs), 25))
        if len(jobs) <= 25:
            self.assertEqual(sorted(j["job"] for j in q["jobs"]), sorted(j["projectId"] for j in jobs))
        finished = [j["finished"] for j in q["jobs"]]
        self.assertEqual(finished, sorted(finished, reverse=True))
