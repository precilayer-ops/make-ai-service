import unittest
from datetime import datetime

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
