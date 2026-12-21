"""Tool Library: the tool must give the figures the Tool Library page shows.

tests/page_parity/tool_library.js holds the page's rules copied from the MES client (stock buckets, status filters, the
On Machine / In Spare decision). The same records go through it and the Python port, on random libraries and on the live data.
"""
import json
import os
import random
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from services.shopfloor_reports import get_tooling_report, tool_assembly_location, tool_matches_status, tool_total_owned

_HARNESS = Path(__file__).parent / "page_parity" / "tool_library.js"
_NODE = shutil.which("node")
_STATUSES = ["", "IN_USE", "AT_REGRIND", "AT_REPAIR", "SCRAPPED", "LOW_STOCK"]


def _run_page(defs, assemblies, slots, machines, status):
    with tempfile.TemporaryDirectory() as tmp:
        f = Path(tmp) / "in.json"
        f.write_text(json.dumps({"defs": defs, "assemblies": assemblies, "slots": slots, "machines": machines, "status": status}, default=str), encoding="utf-8")
        out = subprocess.run([_NODE, str(_HARNESS), str(f)], capture_output=True, text=True, timeout=60, env={**os.environ})
    if out.returncode != 0:
        raise RuntimeError(out.stderr[-500:])
    return json.loads(out.stdout.strip().splitlines()[-1])


def _compare(case, defs, assemblies, slots, machines):
    machine_by_id = {str(m["_id"]): m for m in machines}
    slot_by_assembly = {str(s["toolAssemblyId"]): s for s in slots if s.get("toolAssemblyId")}
    for status in _STATUSES:
        page = _run_page(defs, assemblies, slots, machines, status)
        for d, p in zip(defs, page["defs"]):
            with case.subTest(tool=str(d["_id"]), status=status):
                case.assertEqual(tool_total_owned(d), p["total"])
                case.assertEqual(tool_matches_status(d, status), p["matches"])
                case.assertEqual(tool_matches_status(d, "low_stock"), p["low"])
    page = _run_page(defs, assemblies, slots, machines, "")
    for a, p in zip(assemblies, page["assemblies"]):
        got = tool_assembly_location(a, slot_by_assembly, machine_by_id)
        with case.subTest(assembly=str(a["_id"])):
            case.assertEqual(got["where"], p["where"])
            if p["where"] == "On Machine":
                case.assertEqual(got["machine"], p["machine"])
                case.assertEqual(got["slot"], p["slot"])
            else:
                case.assertEqual(got["crib_location"], p["crib"])


@unittest.skipUnless(_NODE, "node is needed to run the page rules")
class ToolLibraryMatchesPage(unittest.TestCase):
    def test_hand_worked_cases(self):
        d = {"qtyOnHand": 5, "qtyInUse": 2, "qtyAtRegrind": 1, "qtyAtRepair": 0, "qtyScrapped": 3}
        self.assertEqual(tool_total_owned(d), 11)
        self.assertTrue(tool_matches_status(d, "low_stock"))                     # 5 <= default level 5
        self.assertFalse(tool_matches_status({**d, "qtyOnHand": 6}, "low_stock"))
        self.assertFalse(tool_matches_status({**d, "qtyOnHand": 6, "reorderLevel": 5}, "low_stock"))
        self.assertTrue(tool_matches_status({**d, "qtyOnHand": 6, "reorderLevel": 10}, "low_stock"))
        self.assertTrue(tool_matches_status({}, "low_stock"))                    # no stock at all counts as low
        self.assertTrue(tool_matches_status(d, "at regrind"))
        self.assertFalse(tool_matches_status(d, "at_repair"))

    def test_random_libraries(self):
        rng = random.Random(7)
        for case in range(25):
            machines = [{"_id": f"m{i}", "code": f"VMC-{i}", "name": f"Machine {i}"} for i in range(4)]
            defs = [{"_id": f"d{i}", **{k: rng.choice([None, 0, 0, 1, 3, 5, 6, 12]) for k in ("qtyOnHand", "qtyInUse", "qtyAtRegrind", "qtyAtRepair", "qtyScrapped")},
                     "reorderLevel": rng.choice([None, 0, 2, 5, 10])} for i in range(rng.randint(1, 12))]
            assemblies = [{"_id": f"a{i}", "cribLocation": rng.choice([None, "", "R1-B2"])} for i in range(rng.randint(1, 8))]
            slots = [{"_id": f"s{i}", "machineId": rng.choice(["m0", "m1", "m9"]), "slotNumber": i, "toolAssemblyId": rng.choice([None, "", f"a{rng.randint(0, 9)}"])}
                     for i in range(rng.randint(0, 8))]
            with self.subTest(case=case):
                _compare(self, defs, assemblies, slots, machines)


@unittest.skipUnless(_NODE, "node is needed to run the page rules")
class ToolLibraryOnLiveRecords(unittest.TestCase):
    def test_live_library_agrees_with_the_page_rules(self):
        from services.mes_tools import get_mes_db
        db = get_mes_db()
        defs, assemblies = list(db["pl_tool_definitions"].find({})), list(db["pl_tool_assemblies"].find({}))
        slots, machines = list(db["pl_machine_tool_slots"].find({})), list(db["pl_machines"].find({}, {"code": 1, "name": 1}))
        for s in slots:  # the page works on ids as strings
            s["machineId"], s["toolAssemblyId"] = (str(s["machineId"]) if s.get("machineId") else None), (str(s["toolAssemblyId"]) if s.get("toolAssemblyId") else None)
        _compare(self, [{**d, "_id": str(d["_id"])} for d in defs], [{**a, "_id": str(a["_id"])} for a in assemblies], slots, [{**m, "_id": str(m["_id"])} for m in machines])

    def test_the_tool_totals_match_an_independent_sum(self):
        from services.mes_tools import get_mes_db
        db = get_mes_db()
        r = get_tooling_report()
        want = list(db["pl_tool_definitions"].aggregate([{"$group": {"_id": None, "n": {"$sum": 1}, "avail": {"$sum": {"$ifNull": ["$qtyOnHand", 0]}}, "scrap": {"$sum": {"$ifNull": ["$qtyScrapped", 0]}}}}]))[0]
        self.assertEqual(r["summary"]["cutting_tool_types"], want["n"])
        self.assertEqual(r["summary"]["quantities"]["available"], want["avail"])
        self.assertEqual(r["summary"]["quantities"]["scrapped"], want["scrap"])

    def test_search_status_and_machine_filters(self):
        low = get_tooling_report(status="low_stock", limit=50)
        self.assertEqual(low["matching_cutting_tools"], low["summary"]["low_stock_types"])
        self.assertTrue(all(t["low_stock"] for t in low["cutting_tools"]))
        self.assertTrue(all("drill" in (t["name"] or "").lower() or "drill" in (t["kind"] or "").lower() or "drill" in (t["manufacturer"] or "").lower() for t in get_tooling_report(search="drill", limit=50)["cutting_tools"]))
        self.assertIn("machine_note", get_tooling_report(machine="nonexistent-machine-zz"))


if __name__ == "__main__":
    unittest.main()
