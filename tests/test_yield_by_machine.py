"""First pass yield and rejects by machine: the quality report must give the MES Time Tracking report's By Resource figures.

tests/page_parity/yield_by_machine.js holds the MES server's rules copied verbatim (job finals shared out over the logs, then
the per machine buckets). The same logs go through that file and through the Python port and every figure is compared: on
random cases and on the live MES time logs.
"""
import json
import random
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from services.shopfloor_reports import _date_filter, get_quality_period_report, parse_period, yield_by_machine

_HARNESS = Path(__file__).parent / "page_parity" / "yield_by_machine.js"
_NODE = shutil.which("node")


def _run_mes_rules(logs, finals):
    with tempfile.TemporaryDirectory() as tmp:
        f = Path(tmp) / "in.json"
        f.write_text(json.dumps({"logs": logs, "finals": [[k, *v] for k, v in finals.items()]}), encoding="utf-8")
        out = subprocess.run([_NODE, str(_HARNESS), str(f)], capture_output=True, text=True, timeout=60)
    if out.returncode != 0:
        raise RuntimeError(out.stderr[-500:])
    return json.loads(out.stdout.strip().splitlines()[-1])


def _assert_same(case, logs, finals):
    want = _run_mes_rules(logs, finals)
    got = {r["machine"]: r for r in yield_by_machine(logs, finals, {})}
    case.assertEqual(set(got), set(want))
    for code, w in want.items():
        g = got[code]
        case.assertEqual((g["logs"], g["logs_with_quantities"], g["quantity_data"]), (w["count"], w["qtyAwareCount"], w["qtyDataQuality"]), code)
        case.assertEqual((g["first_pass_yield_percent"], g["scrap_percent"]), (w["fpyPct"], w["scrapPct"]), code)
        for k, wk in (("hours", "hours"), ("produced", "produced"), ("rejected", "rejected")):
            case.assertAlmostEqual(g[k], w[wk], delta=0.005 + 1e-9, msg=f"{code} {k}")


class YieldByMachine(unittest.TestCase):
    def rows(self, logs, finals):
        return {r["machine"]: r for r in yield_by_machine(logs, finals, {"M1": "Mill 1"})}

    def test_a_job_final_is_shared_by_each_logs_produced_count(self):
        logs = [{"projectId": "J", "machineCode": "M1", "qtyProduced": 30, "qtyRejected": 0, "totalHours": 1},
                {"projectId": "J", "machineCode": "M2", "qtyProduced": 10, "qtyRejected": 0, "totalHours": 5}]
        r = self.rows(logs, {"J": (20, 4)})
        self.assertEqual((r["M1"]["produced"], r["M1"]["rejected"]), (15, 3))
        self.assertEqual((r["M2"]["produced"], r["M2"]["rejected"]), (5, 1))
        self.assertEqual((r["M1"]["first_pass_yield_percent"], r["M1"]["scrap_percent"], r["M1"]["name"]), (80, 20, "Mill 1"))

    def test_hours_share_the_final_when_no_log_has_a_count(self):
        logs = [{"projectId": "J", "machineCode": "M1", "totalHours": 3}, {"projectId": "J", "machineCode": "M2", "totalHours": 1}]
        r = self.rows(logs, {"J": (8, 2)})
        self.assertEqual((r["M1"]["produced"], r["M1"]["rejected"], r["M1"]["quantity_data"]), (6, 1.5, "complete"))

    def test_logs_without_counts_or_final_add_hours_only(self):
        logs = [{"projectId": "J", "machineCode": "M1", "totalHours": 2, "qtyProduced": 9, "qtyRejected": 1},
                {"projectId": "K", "machineCode": "M1", "totalHours": 4}, {"machineCode": None, "totalHours": 1}]
        r = self.rows(logs, {})
        self.assertEqual((r["M1"]["hours"], r["M1"]["produced"], r["M1"]["rejected"], r["M1"]["quantity_data"]), (6, 9, 1, "partial"))
        self.assertEqual((r["No Resource"]["first_pass_yield_percent"], r["No Resource"]["quantity_data"]), (None, "legacy"))

    def test_most_rejects_first_and_percent_rounds_like_javascript(self):
        logs = [{"machineCode": "A", "qtyProduced": 3, "qtyRejected": 0}, {"machineCode": "B", "qtyProduced": 8, "qtyRejected": 1}]
        self.assertEqual(list(self.rows(logs, {})), ["B", "A"])
        self.assertEqual(self.rows([{"machineCode": "A", "qtyProduced": 8, "qtyRejected": 1}], {})["A"]["scrap_percent"], 12.5)


@unittest.skipUnless(_NODE, "node is needed to run the MES report rules")
class YieldMatchesMesRules(unittest.TestCase):
    def test_random_cases(self):
        rng = random.Random(20261223)
        for case in range(200):
            logs = []
            for _ in range(rng.randint(0, 30)):
                log = {"projectId": rng.choice(["A", "B", "C", "", None]), "machineCode": rng.choice(["M1", "M2", "", None]),
                       "totalHours": rng.choice([None, 0, round(rng.uniform(0, 9), 3)])}
                if rng.random() < 0.6:
                    log["qtyProduced"] = rng.choice([None, 0, rng.randint(0, 40)])
                if rng.random() < 0.6:
                    log["qtyRejected"] = rng.choice([None, 0, rng.randint(0, 5)])
                logs.append(log)
            finals = {k: (rng.choice([0, rng.randint(1, 80)]), rng.choice([0, rng.randint(0, 6)])) for k in "ABC" if rng.random() < 0.6}
            with self.subTest(case=case):
                _assert_same(self, logs, finals)

    def test_the_rules_agree_on_live_time_logs(self):
        from services.mes_tools import get_mes_db
        db = get_mes_db()
        for period in ("", "this quarter", "last month"):
            start, end, _ = parse_period(period)
            logs = list(db["timelogs"].find({"clockOutTime": {"$exists": True}, **_date_filter("clockInTime", start, end)},
                                            {"_id": 0, "projectId": 1, "machineCode": 1, "totalHours": 1, "qtyProduced": 1, "qtyRejected": 1}))
            ids = list({l["projectId"] for l in logs if l.get("projectId")})
            finals = {p["projectId"]: (p.get("finalProducedQty") or 0, p.get("finalRejectedQty") or 0) for p in db["pl_projects"].find(
                {"projectId": {"$in": ids}, "finalProducedQty": {"$exists": True, "$ne": None}}, {"projectId": 1, "finalProducedQty": 1, "finalRejectedQty": 1})}
            with self.subTest(period=period or "all time"):
                _assert_same(self, logs, finals)

    def test_the_report_gives_by_machine_and_filters_to_a_typed_machine(self):
        r = get_quality_period_report(period="this quarter", machine="umc500")
        self.assertTrue(all(m["machine"] == "UMC-1" for m in r["by_machine"]))
        self.assertIn("by_machine", r["rules"])
        self.assertNotIn("machine_note", r)
        r = get_quality_period_report(period="this quarter", machine="no such machine xyz")
        self.assertEqual(r["by_machine"], [])
        self.assertIn("No machine called", r["machine_note"])


if __name__ == "__main__":
    unittest.main()
