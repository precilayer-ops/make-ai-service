import json
import unittest
from datetime import datetime

from core.timefmt import india_times


class IndiaTimes(unittest.TestCase):
    def test_a_utc_time_is_given_in_india_time(self):
        self.assertEqual(india_times("2026-12-23T02:42:18.243000"), "2026-12-23T08:12:18+05:30")
        self.assertEqual(india_times("2026-12-23T19:07:00Z"), "2026-12-24T00:37:00+05:30")
        self.assertEqual(india_times("2026-12-23 02:42:18+00:00"), "2026-12-23T08:12:18+05:30")

    def test_a_calendar_date_stays_that_date(self):
        self.assertEqual(india_times("2026-12-25T00:00:00"), "2026-12-25")  # date picker: UTC midnight
        self.assertEqual(india_times("2026-12-24T18:30:00.000Z"), "2026-12-25")  # midnight in India

    def test_other_values_are_left_alone(self):
        value = {"note": "Due 2026-12-23T02:42:18 per MES", "id": "1031BA-1516", "day": "2026-12-23", "n": 4,
                 "at": "2026-12-23T02:42:18+05:30", "rows": [None, True, 1.5]}
        self.assertEqual(india_times(value), value)

    def test_nested_values_are_converted(self):
        self.assertEqual(india_times({"rows": [{"clockInTime": "2026-12-23T04:35:17.508000"}]}),
                         {"rows": [{"clockInTime": "2026-12-23T10:05:17+05:30"}]})

    def test_the_model_reads_tool_times_in_india_time(self):
        from core.llm_router import _execute_tool
        out = json.loads(_execute_tool({"t": lambda: {"at": datetime(2026, 12, 23, 2, 42, 18)}}, "t", {}))
        self.assertEqual(out["at"], "2026-12-23T08:12:18+05:30")


if __name__ == "__main__":
    unittest.main()
