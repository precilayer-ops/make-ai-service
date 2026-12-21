"""Machine utilisation: the tool must give the MES Reports page's own figures.

tests/page_parity/machine_utilisation.js holds the MES server's rules copied verbatim (run hours with overlapping timers merged,
working days, per machine and fleet utilisation). The same inputs go through that file and through the Python port and every
figure is compared: on random cases that cover overlaps, clipping, holidays, retired machines and missing capacity, and on the
live MES records.
"""
import json
import os
import random
import shutil
import subprocess
import tempfile
import unittest
from datetime import datetime, timedelta
from pathlib import Path

from services.shopfloor_reports import (
    count_working_days, get_machine_utilisation_report, machine_run_hours, machine_utilisation, parse_period,
)

_HARNESS = Path(__file__).parent / "page_parity" / "machine_utilisation.js"
_NODE = shutil.which("node")


def _iso(d):
    return d.strftime("%Y-%m-%dT%H:%M:%S.") + f"{d.microsecond // 1000:03d}Z"


def _run_mes_rules(machines, logs, downtime, start, end, working_days, holidays):
    payload = {
        "machines": machines, "dtLogs": downtime, "workingDays": working_days, "holidays": sorted(holidays),
        "logs": [{**l, "clockInTime": _iso(l["clockInTime"]), "clockOutTime": _iso(l["clockOutTime"])} for l in logs],
        "rangeStart": _iso(start), "rangeEnd": _iso(end),
    }
    with tempfile.TemporaryDirectory() as tmp:
        f = Path(tmp) / "in.json"
        f.write_text(json.dumps(payload), encoding="utf-8")
        out = subprocess.run([_NODE, str(_HARNESS), str(f)], capture_output=True, text=True, timeout=60, env={**os.environ, "TZ": "UTC"})
    if out.returncode != 0:
        raise RuntimeError(out.stderr[-500:])
    return json.loads(out.stdout.strip().splitlines()[-1])


_FIELDS = ("loggedHours", "downtimeHours", "capacityHours", "workingDays", "utilizationPct", "effectiveUtilPct")


def _assert_same(case, machines, logs, downtime, start, end, working_days, holidays):
    want = _run_mes_rules(machines, logs, downtime, start, end, working_days, holidays)
    days = count_working_days(start, end, working_days, holidays)
    got = machine_utilisation(machines, logs, downtime, start, end, days)
    case.assertEqual(got["fleet"], want["fleet"])
    case.assertEqual([m["code"] for m in got["machines"]], [m["code"] for m in want["machines"]])
    for g, w in zip(got["machines"], want["machines"]):
        for k in _FIELDS:
            case.assertAlmostEqual(g[k], w[k], places=6, msg=f"{g['code']} {k}")


@unittest.skipUnless(_NODE, "node is needed to run the MES page rules")
class UtilisationMatchesMesRules(unittest.TestCase):
    def test_hand_worked_case(self):
        """Two timers overlap 03:00-05:00 on 2 Nov, so 6 hours not 8; 5 working days after Sunday and the 3 Nov holiday."""
        t = lambda h: datetime(2026, 11, 2, h)
        logs = [{"machineCode": "A", "clockInTime": t(1), "clockOutTime": t(5)}, {"machineCode": "A", "clockInTime": t(3), "clockOutTime": t(7)}]
        machines = [{"code": "A", "name": "A", "status": "Active", "capacityHoursPerDay": 8}]
        days = count_working_days(datetime(2026, 11, 1), datetime(2026, 11, 7, 23, 59, 59), [1, 2, 3, 4, 5, 6], {"2026-11-03"})
        self.assertEqual(days, 5)
        r = machine_utilisation(machines, logs, [{"machineCode": "A", "durationMinutes": 90}], datetime(2026, 11, 1), datetime(2026, 11, 7, 23, 59, 59), days)
        m = r["machines"][0]
        self.assertEqual((m["loggedHours"], m["downtimeHours"], m["capacityHours"], m["utilizationPct"], m["effectiveUtilPct"]), (6, 1.5, 40, 15, 11.25))
        self.assertEqual(machine_run_hours(logs, datetime(2026, 11, 1), datetime(2026, 11, 8))["A"], 6)

    def test_timer_is_clipped_to_the_window(self):
        logs = [{"machineCode": "A", "clockInTime": datetime(2026, 10, 31, 20), "clockOutTime": datetime(2026, 11, 1, 4)}]
        self.assertEqual(machine_run_hours(logs, datetime(2026, 11, 1), datetime(2026, 11, 30))["A"], 4)

    def test_random_cases(self):
        rng = random.Random(20261221)
        for case in range(60):
            start = datetime(2026, 11, 1) + timedelta(days=rng.randint(0, 20))
            end = start + timedelta(days=rng.randint(0, 40), hours=rng.randint(0, 23), minutes=rng.randint(0, 59))
            machines = [{"code": f"M{i}", "name": f"Machine {i}", "category": "CNC", "capacityHoursPerDay": rng.choice([None, 0, 8, 10, 16, 7.5]),
                         "status": rng.choice(["Active", "Available", "retired", "Retired", "Maintenance"])} for i in range(rng.randint(1, 6))]
            logs = []
            for _ in range(rng.randint(0, 60)):
                a = start - timedelta(days=2) + timedelta(minutes=rng.randint(0, int((end - start).total_seconds() / 60) + 4000))
                logs.append({"machineCode": rng.choice([m["code"] for m in machines] + ["GHOST"]), "clockInTime": a,
                             "clockOutTime": a + timedelta(minutes=rng.randint(-20, 900))})
            downtime = [{"machineCode": rng.choice([m["code"] for m in machines]), "durationMinutes": rng.choice([None, 0, 15, 45, 200, 999])} for _ in range(rng.randint(0, 12))]
            working_days = rng.choice([[1, 2, 3, 4, 5, 6], [1, 2, 3, 4, 5], [0, 1, 2, 3, 4, 5, 6], [2, 4]])
            holidays = {(start + timedelta(days=rng.randint(0, 30))).date().isoformat() for _ in range(rng.randint(0, 4))}
            with self.subTest(case=case):
                _assert_same(self, machines, logs, downtime, start, end, working_days, holidays)


@unittest.skipUnless(_NODE, "node is needed to run the MES page rules")
class UtilisationOnLiveRecords(unittest.TestCase):
    def _live(self, period):
        from services.mes_tools import get_mes_db
        db = get_mes_db()
        start, end, _ = parse_period(period)
        range_end = min(end - timedelta(milliseconds=1), datetime.utcnow())
        settings = db["pl_settings"].find_one({}, {"workingDays": 1}) or {}
        working_days = settings.get("workingDays") or [1, 2, 3, 4, 5, 6]
        holidays = {h["date"].date().isoformat() for h in db["pl_holidays"].find({}, {"date": 1}) if isinstance(h.get("date"), datetime)}
        machines = list(db["pl_machines"].find({}, {"_id": 0, "code": 1, "name": 1, "category": 1, "status": 1, "capacityHoursPerDay": 1}))
        logs = list(db["timelogs"].find({"clockOutTime": {"$exists": True, "$gt": start}, "clockInTime": {"$lte": range_end}, "machineCode": {"$exists": True, "$ne": ""}},
                                        {"_id": 0, "machineCode": 1, "clockInTime": 1, "clockOutTime": 1}))
        logs = [l for l in logs if isinstance(l.get("clockInTime"), datetime) and isinstance(l.get("clockOutTime"), datetime)]
        downtime = list(db["downtimelogs"].find({"date": {"$gte": start, "$lte": range_end}, "machineCode": {"$exists": True, "$ne": ""}}, {"_id": 0, "machineCode": 1, "durationMinutes": 1}))
        return db, machines, logs, downtime, start, range_end, working_days, holidays

    def test_the_rules_agree_on_live_time_logs(self):
        for period in ("november", "october", "last 30 days"):
            _, machines, logs, downtime, start, end, wd, hol = self._live(period)
            if not logs:
                continue
            with self.subTest(period=period):
                _assert_same(self, machines, logs, downtime, start, end, wd, hol)

    def test_the_tool_reports_what_the_rules_give(self):
        _, machines, logs, downtime, start, end, wd, hol = self._live("november")
        if not logs:
            self.skipTest("no machine time logs in November here")
        want = _run_mes_rules(machines, logs, downtime, start, end, wd, hol)
        got = get_machine_utilisation_report(period="november", limit=50)
        self.assertEqual(got["fleet"], want["fleet"])
        by_code = {m["code"]: m for m in want["machines"]}
        for m in got["machines"]:
            for k in _FIELDS:
                self.assertAlmostEqual(m[k], by_code[m["code"]][k], places=6, msg=f"{m['code']} {k}")

    def test_a_machine_can_be_asked_for_by_a_typed_name_and_a_future_period_is_not_invented(self):
        r = get_machine_utilisation_report(period="november", machine="vmc2")
        self.assertEqual([m["code"] for m in r["machines"]], ["VMC-2"])
        self.assertIn("fleet", r)
        self.assertIn("not started", get_machine_utilisation_report(period="next month")["note"])


if __name__ == "__main__":
    unittest.main()


class _Coll:
    def __init__(self, docs):
        self.docs = docs

    def find(self, flt=None, proj=None):
        flt = flt or {}
        st = (flt.get("status") or {}).get("$in")
        return [d for d in self.docs if st is None or d.get("status") in st]

    def find_one(self, *a, **k):
        return self.docs[0] if self.docs else None


class ReportsPageDefaultsOnDev(unittest.TestCase):
    """On dev the chat said 65.3% (VMC-3 522h) while the Reports page said 53.2% (VMC-3 410h). Two causes: the page counts exactly 30
    days back from now (26 working days, not 25), and its default view only counts time on jobs in five statuses."""

    def _run(self, logs, projects, now):
        from unittest import mock

        import services.shopfloor_reports as sr

        db = {
            "pl_settings": _Coll([{"workingDays": [1, 2, 3, 4, 5, 6]}]), "pl_holidays": _Coll([]),
            "pl_machines": _Coll([{"code": "VMC-1", "name": "Haas", "capacityHoursPerDay": 20, "status": "Available"}]),
            "timelogs": _Coll(logs), "downtimelogs": _Coll([]), "pl_projects": _Coll(projects),
        }

        class _Db(dict):
            name = "stand-in"

        class _Meta(type):
            def __instancecheck__(cls, obj):
                return isinstance(obj, datetime)

            def __call__(cls, *args, **kwargs):
                return datetime(*args, **kwargs)

        class _Dt(metaclass=_Meta):
            utcnow = staticmethod(lambda: now)
            strptime = staticmethod(datetime.strptime)
            combine = staticmethod(datetime.combine)

        with mock.patch.object(sr, "get_mes_db", return_value=_Db(db)), mock.patch.object(sr, "datetime", _Dt):
            return sr.get_machine_utilisation_report()

    def test_default_window_is_exactly_30_days_back_from_now(self):
        now = datetime(2026, 12, 21, 8, 38, 20)
        r = self._run([], [], now)
        self.assertEqual(r["window"], "2026-11-21 to 2026-12-21")
        self.assertEqual(r["fleet"]["workingDays"], count_working_days(now - timedelta(days=30), now, [1, 2, 3, 4, 5, 6], set()))
        self.assertEqual(r["fleet"]["workingDays"], 26)  # 21 November is a Saturday and counts, as on the page

    def test_the_page_default_view_counts_only_jobs_in_its_five_statuses(self):
        now = datetime(2026, 12, 21, 8, 38, 20)
        t0 = datetime(2026, 12, 1, 8, 0)
        log = lambda pid, day, h: {"machineCode": "VMC-1", "projectId": pid, "clockInTime": t0 + timedelta(days=day), "clockOutTime": t0 + timedelta(days=day, hours=h)}
        logs = [log("J-QC", 0, 10), log("J-PROD", 2, 30)]  # the second job is still In Production (different days, so no overlap)
        projects = [{"projectId": "J-QC", "status": "In QC"}, {"projectId": "J-PROD", "status": "In Production"}]
        r = self._run(logs, projects, now)
        self.assertEqual(r["machines"][0]["loggedHours"], 40)  # the whole shop
        screen = r["reports_page_default_view"]
        self.assertEqual(screen["machines"][0]["loggedHours"], 10)  # what the Reports page shows by default
        self.assertEqual(screen["fleet"]["loggedHours"], 10)

    def test_each_of_the_five_statuses_counts_and_the_others_do_not(self):
        now = datetime(2026, 12, 21, 8, 38, 20)
        t0 = datetime(2026, 12, 1, 8, 0)
        counted = ["In QC", "QC", "In External Processing", "Ready to Dispatch", "Dispatched"]
        left_out = ["In Production", "Planned", "Completed", "Unplanned", "On Hold"]
        projects, logs = [], []
        for n, status in enumerate(counted + left_out):
            projects.append({"projectId": f"J{n}", "status": status})
            logs.append({"machineCode": "VMC-1", "projectId": f"J{n}", "clockInTime": t0 + timedelta(days=n), "clockOutTime": t0 + timedelta(days=n, hours=2)})
        r = self._run(logs, projects, now)
        self.assertEqual(r["machines"][0]["loggedHours"], 20)
        self.assertEqual(r["reports_page_default_view"]["machines"][0]["loggedHours"], 10)  # five jobs of two hours
