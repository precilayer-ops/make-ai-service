"""MES Actual vs Planned: the tool must give the MES Reports page's own figures.

tests/page_parity/actual_vs_planned.js is the MES code itself (the GET /actual-vs-planned handler and its filter helpers,
types removed). The same records go through it and through the Python port: the queries the handler sends and every job
row and card are compared, on random records and on the live MES records, where Mongo runs the hours aggregation.
"""
import json
import random
import shutil
import subprocess
import tempfile
import unittest
from datetime import datetime, timedelta
from pathlib import Path

from bson import ObjectId

from core import access
from core.identity import set_current_user
from services.mes_actual_vs_planned import actual_vs_planned, get_mes_actual_vs_planned, hours_pipeline, log_query, mcs_query
from services.mes_gp_report import PAGE_DEFAULT_STATUSES, in_production_window, log_window, project_filter

_HARNESS = Path(__file__).parent / "page_parity" / "actual_vs_planned.js"
_NODE = shutil.which("node")


def _iso(d):
    return d.strftime("%Y-%m-%dT%H:%M:%S.") + f"{d.microsecond // 1000:03d}Z"


def _plain(v):
    """A record as JSON gives it to the page: dates as ISO text, ids as hex."""
    if isinstance(v, dict):
        return {k: _plain(x) for k, x in v.items()}
    if isinstance(v, list):
        return [_plain(x) for x in v]
    if isinstance(v, datetime):
        return _iso(v)
    if isinstance(v, ObjectId):
        return str(v)
    return v


def _page(data):
    with tempfile.TemporaryDirectory() as tmp:
        f = Path(tmp) / "in.json"
        f.write_text(json.dumps(_plain(data)), encoding="utf-8")
        out = subprocess.run([_NODE, str(_HARNESS), str(f)], capture_output=True, text=True, encoding="utf-8", timeout=120)
    if out.returncode != 0:
        raise RuntimeError(out.stderr[-1500:])
    return json.loads(out.stdout.strip().splitlines()[-1])


def _filters(query):
    """The page's query string as the tool's filters: the handler's five statuses when none are sent, a 'from' date at
    00:00 and a 'to' date through 23:59:59.999 (UTC)."""
    day = lambda s: datetime.strptime(s, "%Y-%m-%d") if s else None  # noqa: E731
    to = lambda s: day(s) + timedelta(days=1, milliseconds=-1) if s else None  # noqa: E731
    return {"statuses": query["statuses"].split(",") if query.get("statuses") else PAGE_DEFAULT_STATUSES,
            "proj_start": day(query.get("projStartDate")), "proj_end": to(query.get("projEndDate")),
            "prod_start": day(query.get("prodStartDate")), "prod_end": to(query.get("prodEndDate")),
            "project_code": query.get("projectCode")}


def _jobs_in_window(logs, f):
    """TimeLog.distinct: the jobs with any timer, finished or not, clocked in inside the window."""
    if not (f["prod_start"] or f["prod_end"]):
        return None
    lo, hi = log_window(f)
    return sorted({log["projectId"] for log in logs if (lo is None or log["clockInTime"] >= lo) and (hi is None or log["clockInTime"] <= hi)})


class SameAsTheMesCodeOnRandomRecords(unittest.TestCase):
    CODES = ["1003BA", "957BA", "12RS", "7XP"]

    def _records(self, rnd):
        start = datetime(2025, 12, 1)

        def when():
            return start + timedelta(minutes=rnd.randint(0, 150 * 24 * 60), milliseconds=rnd.choice([0, 1, 999]))

        projects = []
        for n in range(rnd.randint(0, 25)):
            p = {"_id": ObjectId(), "projectId": rnd.choice([f"{rnd.choice(self.CODES)}-{n:03d}"] * 9 + [None, ""]),
                 "partName": rnd.choice([None, "", "Bracket"]), "partNumber": rnd.choice([None, "PN-7"]),
                 "status": rnd.choice(["In QC", "Dispatched", "Ready to Dispatch"]), "startDate": when(), "dueDate": rnd.choice([None, when()]),
                 "totalQty": rnd.choice([None, 0, 1, 5, 12, 37])}
            if rnd.random() < 0.8:
                p["operations"] = [{"estimatedMinutes": rnd.choice([None, 0, 15, 42.5, 120])} for _ in range(rnd.randint(0, 4))]
            projects.append(p)
        mcs = []
        for p in projects:
            for _ in range(rnd.choice([0, 0, 1, 2])):
                m = {"projectId": p["_id"]}
                if rnd.random() < 0.85:
                    m["setupPlan"] = [{"cycleTimeMin": rnd.choice([None, 0, 3.5, 12, 47.25])} for _ in range(rnd.randint(0, 3))]
                mcs.append(m)
        jobs = [p["projectId"] for p in projects if p["projectId"]]
        logs = [{"projectId": rnd.choice(jobs + ["999ZZ-001"]), "clockInTime": when()} for _ in range(rnd.randint(0, 40)) if jobs]
        hours = [{"_id": j, "totalHours": rnd.choice([0, 0.5, 2.333, 7.75, 31.004, 120])} for j in dict.fromkeys(jobs) if rnd.random() < 0.8]
        return projects, mcs, logs, hours

    def _query(self, rnd):
        q = {"statuses": rnd.choice([",".join(PAGE_DEFAULT_STATUSES), "Dispatched", ""])}
        days = ["2025-12-15", "2026-01-01", "2026-01-31", "2026-02-14", "2026-03-31"]
        for a_key, b_key, chance in (("prodStartDate", "prodEndDate", 0.4), ("projStartDate", "projEndDate", 0.35)):
            if rnd.random() < chance:
                a, b = sorted(rnd.sample(days, 2))
                q.update({k: v for k, v in ((a_key, a), (b_key, b)) if rnd.random() < 0.85})
        if rnd.random() < 0.3:
            q["projectCode"] = rnd.choice(self.CODES)
        return {k: v for k, v in q.items() if v}

    def test_random_records_give_the_page_figures(self):
        rnd = random.Random(20261224)
        for case in range(150):
            with self.subTest(case=case):
                projects, mcs, logs, hours = self._records(rnd)
                query = self._query(rnd)
                f = _filters(query)
                jobs_in_window = _jobs_in_window(logs, f)
                page = _page({"query": query, "projects": projects, "jobsInWin": jobs_in_window, "mcs": mcs, "hours": hours})
                on_page = in_production_window(projects, None if jobs_in_window is None else set(jobs_in_window), f)
                self.assertEqual(_plain(project_filter(f)), page.pop("projFilter"))
                self.assertEqual(_plain(mcs_query([p["_id"] for p in on_page])), page.pop("mcsQuery"))
                self.assertEqual(_plain(hours_pipeline(log_query([p["projectId"] for p in on_page if p["projectId"]], f))), page.pop("pipeline"))
                self.assertEqual(_plain(actual_vs_planned(on_page, mcs, hours)), page)


try:
    from services.mes_tools import get_mes_db
    get_mes_db()["pl_projects"].estimated_document_count()
    _LIVE = True
except Exception:  # noqa: BLE001
    _LIVE = False


@unittest.skipUnless(_NODE and _LIVE, "node and the MES database are needed")
class SameAsTheMesCodeOnLiveRecords(unittest.TestCase):
    """The tool against the MES code fed with records this test reads itself, for the filters people ask about."""

    def _check(self, query, **kwargs):
        db = get_mes_db().on_primary()  # fetched here, as other tests close the client
        f = _filters(query)
        q = {}
        if f["statuses"]:
            q["status"] = {"$in": f["statuses"]}
        if f["proj_start"]:
            q["startDate"] = {"$gte": f["proj_start"], "$lte": f["proj_end"]}
        if f["project_code"]:
            q["projectId"] = {"$regex": f"^{f['project_code']}-"}
        projects = list(db["pl_projects"].find(q))
        ids = [p["projectId"] for p in projects if p.get("projectId")]
        jobs_in_window = None
        if f["prod_start"]:
            jobs_in_window = db["timelogs"].distinct("projectId", {"projectId": {"$in": ids}, "clockInTime": {"$gte": f["prod_start"], "$lte": f["prod_end"]}})
            projects = [p for p in projects if p.get("projectId") in set(jobs_in_window)]
        logs = {"clockOutTime": {"$exists": True}, "projectId": {"$in": [p["projectId"] for p in projects if p.get("projectId")]}}
        win = log_window(f)
        if win:
            logs["clockInTime"] = {"$gte": win[0], "$lte": win[1]}
        hours = list(db["timelogs"].aggregate([{"$match": logs}, {"$group": {"_id": "$projectId", "totalHours": {"$sum": {"$ifNull": ["$totalHours", 0]}}}}]))
        mcs = list(db["pl_mcs"].find({"projectId": {"$in": [p["_id"] for p in projects]}, "status": {"$ne": "SUPERSEDED"}}))
        page = _page({"query": query, "projects": projects, "jobsInWin": jobs_in_window, "mcs": mcs, "hours": hours})

        got = get_mes_actual_vs_planned(limit=10000, **kwargs)
        self.assertNotIn("error", got)
        self.assertEqual(got["cards"], {"total_jobs": page["totalJobs"], "jobs_with_both": page["jobsWithBothData"], "over_estimate": page["overEstimate"],
                                        "under_or_on_target": page["underEstimate"], "avg_variance_pct": page["avgVariancePct"]})
        want = {r["projectId"]: r for r in page["rows"]}
        self.assertEqual(len(got["jobs"]), len(want))
        for j in got["jobs"]:
            r = want[j["job"]]
            self.assertEqual((j["planned_hours"] or 0, j["actual_hours"] or 0, j["variance_hours"], j["variance_pct"], j["qty"]),
                             (r["plannedHrs"], r["actualHrs"], r["varianceHrs"], r["variancePct"], r["qty"]), j["job"])
        return got

    def test_the_tab_as_it_opens(self):
        got = self._check({"statuses": ",".join(PAGE_DEFAULT_STATUSES)})
        variances = [j["variance_hours"] for j in got["jobs"] if j["variance_hours"] is not None]
        self.assertEqual(variances, sorted(variances, reverse=True))  # most over plan first

    def test_last_month_by_production_date_and_one_project_code(self):
        first = datetime.utcnow().replace(day=1)
        last_month_end = first - timedelta(days=1)
        a, b = f"{last_month_end:%Y-%m}-01", f"{last_month_end:%Y-%m-%d}"
        self._check({"statuses": ",".join(PAGE_DEFAULT_STATUSES), "prodStartDate": a, "prodEndDate": b}, period="last month", date_basis="production")
        top = get_mes_actual_vs_planned(limit=1)["jobs"]
        if top:
            code = top[0]["job"].split("-")[0]
            got = self._check({"statuses": ",".join(PAGE_DEFAULT_STATUSES), "projectCode": code}, project_code=code.lower())
            self.assertTrue(all(j["job"].startswith(code + "-") for j in got["jobs"]))


class OfferedToWhoCanOpenReports(unittest.TestCase):
    """MES data: a MES sign-in gets it when its role can open Reports, the MAKE chat always."""

    def _names(self, role, perms):
        from unittest import mock
        from services.analytics_tools import ERP_ANALYTICS_TOOLS
        set_current_user({"id": "mes:x", "username": "x", "role": role, "source": "mes"})
        try:
            with mock.patch.object(access, "role_permissions", return_value=perms):
                return {t.__name__ for t in access.filter_tools(ERP_ANALYTICS_TOOLS)[0]}
        finally:
            set_current_user(None)

    def test_offered(self):
        from services.analytics_tools import ERP_ANALYTICS_TOOLS
        self.assertIn("get_mes_actual_vs_planned", self._names("administrator", None))
        self.assertIn("get_mes_actual_vs_planned", self._names("production_manager", {"reports": "read"}))
        self.assertNotIn("get_mes_actual_vs_planned", self._names("operator", {"production": "read"}))
        self.assertIn("get_mes_actual_vs_planned", {t.__name__ for t in access.filter_tools(ERP_ANALYTICS_TOOLS)[0]})


if __name__ == "__main__":
    unittest.main()
