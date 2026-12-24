"""MES GP Analysis by Account: the tool must give the MES Reports page's own figures.

tests/page_parity/gp_by_account.js is the MES code itself (the Project Cost report, the raw-material lot costing and the
tab's grouping, types removed). The same records go through it and through the Python port, and every job row, account,
card and the text the page shows are compared: on random records that cover lots issued and only linked, manual RM, missing
targets, rework, proration and both date filters, and on the live MES records with the tool's own database reads.
"""
import json
import random
import shutil
import subprocess
import tempfile
import unittest
from datetime import datetime, timedelta
from decimal import Decimal
from pathlib import Path
from unittest import mock

from bson import ObjectId

from core import access
from core.identity import set_current_user
from services.mes_gp_report import (
    PAGE_DEFAULT_STATUSES, _shown_money, _shown_pct, get_mes_gp_by_account, gp_by_account, in_production_window, job_costs, log_window, page_figures,
    project_filter,
)

_HARNESS = Path(__file__).parent / "page_parity" / "gp_by_account.js"
_NODE = shutil.which("node")


def _iso(d):
    return d.strftime("%Y-%m-%dT%H:%M:%S.") + f"{d.microsecond // 1000:03d}Z"


def _json(o):
    if isinstance(o, datetime):
        return _iso(o)
    if isinstance(o, ObjectId):
        return str(o)
    raise TypeError(type(o))


def _page(data):
    with tempfile.TemporaryDirectory() as tmp:
        f = Path(tmp) / "in.json"
        f.write_text(json.dumps(data, default=_json), encoding="utf-8")
        out = subprocess.run([_NODE, str(_HARNESS), str(f)], capture_output=True, text=True, encoding="utf-8", timeout=120)
    if out.returncode != 0:
        raise RuntimeError(out.stderr[-1500:])
    return json.loads(out.stdout.strip().splitlines()[-1])


def _filters(query):
    """The page's query string as the tool's filters: a 'from' date at 00:00, a 'to' date through 23:59:59.999 (UTC)."""
    day = lambda s: datetime.strptime(s, "%Y-%m-%d") if s else None  # noqa: E731
    to = lambda s: day(s) + timedelta(days=1, milliseconds=-1) if s else None  # noqa: E731
    return {"statuses": query["statuses"].split(",") if query.get("statuses") else None,
            "proj_start": day(query.get("projStartDate")), "proj_end": to(query.get("projEndDate")),
            "prod_start": day(query.get("prodStartDate")), "prod_end": to(query.get("prodEndDate"))}


def _dates(v):
    """The harness's Mongo filter with its ISO dates read back as datetimes."""
    if isinstance(v, dict):
        return {k: _dates(x) for k, x in v.items()}
    if isinstance(v, str) and v.endswith("Z") and v[:4].isdigit():
        return datetime.strptime(v, "%Y-%m-%dT%H:%M:%S.%fZ")
    return v


def _money(text):
    return Decimal(text.replace("₹", "").replace(",", ""))


class _Compare:
    def assert_same_as_page(self, page, accounts, total, limit=None):
        """Every account, project code and the total, as numbers and as the page shows them."""
        def same(want, got_totals, label):
            got = page_figures(got_totals)
            self.assertEqual(got["jobs"], want["jobs"], label)
            self.assertEqual(got["jobs_without_target"], want["noTarget"], label)
            for key, text in (("sales_value", "salesText"), ("rm_cost", "rmText"), ("conversion_cost", "convText"), ("quality_cost", "qualityText"),
                              ("total_cost", "totalCostText"), ("gross_profit", "grossProfitText")):
                self.assertEqual(Decimal(f"{got[key]:.2f}"), _money(want[text]), f"{label} {key}")
            self.assertEqual("—" if got["gp_pct"] is None else f"{got['gp_pct']:.1f}%", want["gpPctText"], f"{label} GP %")
            for key in ("sales", "rmCost", "convCost", "qualityCost"):
                self.assertAlmostEqual(got_totals[key], want[key], places=6, msg=f"{label} {key}")

        self.assertEqual([a["account"] for a in accounts], [a["account"] for a in page["accounts"]])
        for want, got in zip(page["accounts"], accounts):
            self.assertEqual(got["customer"], want["customer"], want["account"])
            same(want, got, want["account"])
            self.assertEqual([c["code"] for c in got["codes"]], [c["code"] for c in want["codes"]], want["account"])
            for wc, gc in zip(want["codes"], got["codes"]):
                same(wc, gc, wc["code"])
        same(page["total"], total, "total")


@unittest.skipUnless(_NODE, "node is needed to run the MES page rules")
class SameAsTheMesCodeOnRandomRecords(unittest.TestCase, _Compare):
    CODES = ["885BA", "870BA", "12RS", "7XP", "900ES", "13"]
    STATUSES = ["In QC", "Dispatched", "Ready to Dispatch"]

    def _records(self, rnd):
        jobs = [f"{rnd.choice(self.CODES)}-{n:03d}" for n in range(rnd.randint(0, 18))]
        start = datetime(2025, 12, 1)

        def when():
            return start + timedelta(minutes=rnd.randint(0, 150 * 24 * 60), milliseconds=rnd.choice([0, 1, 999]))

        projects = []
        for n, job in enumerate(jobs):
            p = {"_id": f"p{n}", "projectId": job, "status": rnd.choice(self.STATUSES), "startDate": when(),
                 "totalQty": rnd.choice([1, 5, 12, 0]), "partTargetCost": rnd.choice([None, 0, -5, 100, 1234.56, 77.7, 333.33]),
                 "rmCost": rnd.choice([None, 0, 45.5, 120]), "rmManualOverride": rnd.choice([True, False, None]),
                 "externalProcCost": rnd.choice([None, 0, 250, 99.99]), "repeatType": rnd.choice([None, None, "Rework", "Remake", "Repair", "New Repeat"]),
                 "finalProducedQty": rnd.choice([None, None, 0, 3, 10, -1])}
            if rnd.random() < 0.25:
                p["additionalCosts"] = rnd.choice([[], [{"totalCost": 100}, {"totalCost": None}], [{"totalCost": 40.25}]])
            projects.append(p)
        logs = []
        for job in jobs + ["999ZZ-001"]:
            for _ in range(rnd.choice([0, 0, 1, 2, 4, 7])):
                log = {"projectId": job, "clockInTime": when(), "totalHours": rnd.choice([0, 0.5, 2.25, 7.75, None]),
                       "machineCode": rnd.choice([None, "", "VMC-1", "UMC", "OLD"]), "operatorName": rnd.choice([None, "Asha", "Ravi", "Gone"]),
                       "activityType": rnd.choice(["production", "setup", None])}
                if rnd.random() < 0.5:
                    log["machineRate"] = rnd.choice([None, 0, 500])
                if rnd.random() < 0.5:
                    log["laborRate"] = rnd.choice([None, 300, 275.5])
                if rnd.random() < 0.6:
                    log["qtyProduced"] = rnd.choice([None, 0, 2, 5])
                    log["qtyRejected"] = rnd.choice([0, 1])
                logs.append(log)
        lots = []
        for n in range(rnd.randint(0, 10)):
            lot = {"_id": f"l{n}", "stockId": f"S{n}", "status": rnd.choice(["In Stock", "Partially Used", "On Hold", "Fully Used"]),
                   "pricingMode": rnd.choice([None, "per_unit", "per_kg", "lumpsum"]), "totalPrice": rnd.choice([None, "", 0, 1000, 333.33]),
                   "ratePerUnit": rnd.choice([None, 0, 25.5]), "ratePerKg": rnd.choice([None, 410]), "quantity": rnd.choice([None, 0, 4, 10]),
                   "originalWeightKg": rnd.choice([None, 12.5]), "weightKg": rnd.choice([None, 8])}
            if jobs and rnd.random() < 0.7:
                lot["linkedJobIds"] = rnd.sample(jobs, k=min(len(jobs), rnd.randint(1, 3)))
            if jobs and rnd.random() < 0.6:
                lot["withdrawals"] = [
                    {k: v for k, v in (("jobId", rnd.choice(jobs + [None])), ("jobIds", rnd.choice([None, rnd.sample(jobs, k=1)])),
                                       ("quantityWithdrawn", rnd.choice([None, 0, 1, 3])), ("weightWithdrawn", rnd.choice([None, 0, 2.5])),
                                       ("isFullWithdrawal", rnd.choice([None, True, False]))) if v is not None or rnd.random() < 0.3}
                    for _ in range(rnd.randint(1, 3))]
            lots.append(lot)
        codes = [{"code": c, "customer": rnd.choice(["", "Acme Pvt Ltd", "  Beta   Works "]),
                  "notes": rnd.choice(["", "PO Number: 1\r\nCustomer: Gamma  Co\r\nCustomer Email: x@y", "Customer:\nCustomer: Late"])} for c in self.CODES]
        machines = [{"code": "VMC-1", "hourlyRate": 400}, {"code": "UMC", "hourlyRate": None}, {"code": "OLD"}]
        operators = [{"label": "Asha", "hourlyRate": 250}, {"label": "Ravi", "hourlyRate": 180.5}, {"label": "Gone"}]
        if rnd.random() < 0.5:  # one name twice, an old inactive row with no rate: the row read last sets the rate
            operators.insert(rnd.randrange(len(operators) + 1), {"label": "Asha", "isActive": False})
        return projects, logs, lots, codes, machines, operators

    def _query(self, rnd):
        q = {"statuses": ",".join(self.STATUSES)}
        days = ["2025-12-15", "2026-01-01", "2026-01-31", "2026-02-14", "2026-03-31"]
        if rnd.random() < 0.5:
            a, b = sorted(rnd.sample(days, 2))
            q.update({k: v for k, v in (("prodStartDate", a), ("prodEndDate", b)) if rnd.random() < 0.85})
        if rnd.random() < 0.35:
            a, b = sorted(rnd.sample(days, 2))
            q.update({k: v for k, v in (("projStartDate", a), ("projEndDate", b)) if rnd.random() < 0.85})
        return q

    def test_random_records_give_the_page_figures(self):
        rnd = random.Random(20261223)
        for case in range(120):
            with self.subTest(case=case):
                projects, logs, lots, codes, machines, operators = self._records(rnd)
                query = self._query(rnd)
                f = _filters(query)
                win = log_window(f)
                jobs_in_window = None
                if f["prod_start"] or f["prod_end"]:  # TimeLog.distinct: any timer, finished or not, clocked in inside the window
                    jobs_in_window = {log["projectId"] for log in logs if log["clockInTime"] >= (win[0] or datetime.min) and log["clockInTime"] <= (win[1] or datetime.max)}
                page = _page({"query": query, "projects": projects, "jobsInWin": None if jobs_in_window is None else sorted(jobs_in_window),
                              "logs": logs, "lots": lots, "codes": codes, "machines": machines, "operators": operators})
                self.assertEqual(project_filter(f), _dates(page["projFilter"]))
                self.assertEqual(win, None if page["logWindow"] is None else (_dates(page["logWindow"]).get("$gte"), _dates(page["logWindow"]).get("$lte")))
                rows = job_costs(in_production_window(projects, jobs_in_window, f), logs, machines, operators, lots, codes, f)
                self.assertEqual(rows, page["rows"])
                accounts, total = gp_by_account(rows)
                self.assert_same_as_page(page, accounts, total)

    def test_shown_figures_round_like_the_page(self):
        # toLocaleString rounds the shortest decimal form, toFixed the exact binary value; both send halves away from zero.
        values = [0.125, 2.675, 1.005, 12.25, -0.125, 1234567.885, 0.05, 99.95, -12.25]
        js = ("const fmt = (n) => `₹${n.toLocaleString('en-IN', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;"
              f"console.log(JSON.stringify({json.dumps(values)}.map((v) => [fmt(v), v.toFixed(1)])))")
        out = json.loads(subprocess.run([_NODE, "-e", js], capture_output=True, text=True, encoding="utf-8", timeout=60).stdout)
        for v, (money, pct) in zip(values, out):
            self.assertEqual(Decimal(f"{_shown_money(v):.2f}"), _money(money), v)
            self.assertEqual(f"{_shown_pct(v):.1f}", pct, v)


try:
    from services.mes_tools import get_mes_db
    get_mes_db()["pl_projects"].estimated_document_count()
    _LIVE = True
except Exception:  # noqa: BLE001
    _LIVE = False


@unittest.skipUnless(_NODE and _LIVE, "node and the MES database are needed")
class SameAsTheMesCodeOnLiveRecords(unittest.TestCase, _Compare):
    """The tool against the MES code fed with records this test reads itself, for the filters people ask about."""

    def _page_for(self, query):
        db = get_mes_db().on_primary()  # as the MES page and the tool read it; fetched here, as other tests close the client
        f = _filters(query)
        q = {}
        if f["statuses"]:
            q["status"] = {"$in": f["statuses"]}
        if f["proj_start"]:
            q["startDate"] = {"$gte": f["proj_start"], "$lte": f["proj_end"]}
        projects = list(db["pl_projects"].find(q))
        ids = [p["projectId"] for p in projects if p.get("projectId")]
        jobs_in_window = None
        if f["prod_start"]:
            jobs_in_window = db["timelogs"].distinct("projectId", {"projectId": {"$in": ids}, "clockInTime": {"$gte": f["prod_start"], "$lte": f["prod_end"]}})
        return _page({"query": query, "projects": projects, "jobsInWin": jobs_in_window,
                      "logs": list(db["timelogs"].find({"clockOutTime": {"$exists": True}, "projectId": {"$in": ids}})),
                      "lots": list(db["pl_raw_materials"].find({"$or": [{"linkedJobIds": {"$in": ids}}, {"withdrawals.jobId": {"$in": ids}}, {"withdrawals.jobIds": {"$in": ids}}]})),
                      "codes": list(db["pl_project_codes"].find({})), "machines": list(db["pl_machines"].find({})),
                      "operators": list(db["pl_master_data"].find({"category": "operator"}))})

    def _check(self, query, **kwargs):
        page = self._page_for(query)
        got = get_mes_gp_by_account(limit=500, **kwargs)
        self.assertNotIn("error", got)
        cards, total = got["cards"], page["total"]
        self.assertEqual(Decimal(f"{cards['sales_value']:.2f}"), _money(total["salesText"]))
        self.assertEqual(Decimal(f"{cards['total_cost']:.2f}"), _money(total["totalCostText"]))
        self.assertEqual(Decimal(f"{cards['gross_profit']:.2f}"), _money(total["grossProfitText"]))
        self.assertEqual("—" if cards["gp_pct"] is None else f"{cards['gp_pct']:.1f}%", total["gpPctText"])
        self.assertEqual((cards["jobs"], cards["jobs_without_target"]), (total["jobs"], total["noTarget"]))
        self.assertEqual(got["accounts_count"], len(page["accounts"]))
        for want, a in zip(page["accounts"], got["accounts"]):
            self.assertEqual((a["account"], a["customer"] or ""), (want["account"], want["customer"]))
            self.assertEqual(Decimal(f"{a['sales_value']:.2f}"), _money(want["salesText"]), a["account"])
            self.assertEqual(Decimal(f"{a['gross_profit']:.2f}"), _money(want["grossProfitText"]), a["account"])
            self.assertEqual("—" if a["gp_pct"] is None else f"{a['gp_pct']:.1f}%", want["gpPctText"], a["account"])
        return got

    def test_the_tab_as_it_opens(self):
        got = self._check({"statuses": ",".join(PAGE_DEFAULT_STATUSES)})
        self.assertEqual(got["page_filters"], {"statuses": PAGE_DEFAULT_STATUSES})

    def test_this_year_by_project_date_and_by_production_date(self):
        y = datetime.utcnow().year
        got = self._check({"statuses": ",".join(PAGE_DEFAULT_STATUSES), "projStartDate": f"{y}-01-01", "projEndDate": f"{y}-12-31"}, period="this year")
        self.assertEqual(got["page_filters"]["project_date"], {"from": f"{y}-01-01", "to": f"{y}-12-31"})
        got = self._check({"statuses": ",".join(PAGE_DEFAULT_STATUSES), "prodStartDate": f"{y}-01-01", "prodEndDate": f"{y}-12-31"},
                          period="this year", date_basis="production")
        self.assertEqual(got["page_filters"]["production_date"], {"from": f"{y}-01-01", "to": f"{y}-12-31"})

    def test_the_same_figures_every_time(self):
        # An operator listed twice (an inactive row with no rate) once made the cost depend on which copy of the
        # database answered, because each returns rows in its own order and the last row of a name sets the rate.
        cards = [get_mes_gp_by_account(period="this year")["cards"] for _ in range(5)]
        self.assertEqual(cards, [cards[0]] * 5)

    def test_every_status_and_one_account(self):
        self._check({}, statuses="all")
        top = get_mes_gp_by_account(limit=1)["accounts"]
        if not top:
            self.skipTest("no jobs in the default statuses")
        one = get_mes_gp_by_account(account=top[0]["account"].lower())["account"]
        self.assertEqual(one["sales_value"], top[0]["sales_value"])
        self.assertAlmostEqual(sum(c["sales_value"] for c in one["project_codes"]), one["sales_value"], delta=0.01 * len(one["project_codes"]))


class OfferedToWhoCanOpenReports(unittest.TestCase):
    """MES's GP report is MES data: a MES sign-in gets it when its role can open Reports, the MAKE chat always."""

    def _tools(self, role, perms):
        from services.analytics_tools import ERP_ANALYTICS_TOOLS
        set_current_user({"id": "mes:x", "username": "x", "role": role, "source": "mes"})
        try:
            with mock.patch.object(access, "role_permissions", return_value=perms):
                tools, note = access.filter_tools(ERP_ANALYTICS_TOOLS)
        finally:
            set_current_user(None)
        return {t.__name__ for t in tools}, note

    def test_mes_sign_ins(self):
        names, note = self._tools("administrator", None)
        self.assertIn("get_mes_gp_by_account", names)
        self.assertIn("get_mes_gp_by_account", note)  # the MES-only scope note no longer rules out GP
        names, _ = self._tools("production_manager", {"reports": "read"})
        self.assertIn("get_mes_gp_by_account", names)
        names, note = self._tools("operator", {"production": "read"})
        self.assertNotIn("get_mes_gp_by_account", names)
        self.assertIn("sales value and gross profit", note)

    def test_make_chat(self):
        from services.analytics_tools import ERP_ANALYTICS_TOOLS
        self.assertIn("get_mes_gp_by_account", {t.__name__ for t in access.filter_tools(ERP_ANALYTICS_TOOLS)[0]})


if __name__ == "__main__":
    unittest.main()
