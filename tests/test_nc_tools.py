import os
import re
import sys
import unittest

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from core.intent import classify_intent, select_tools
from services.analytics_tools import ERP_ANALYTICS_TOOLS
from services.nc_tools import generate_haas_nc_program, lint_nc_program


def codes(res):
    return {i["code"] for i in res["issues"]}


GOOD = """%
O01000 (TEST)
G21 G17 G40 G49 G80 G90
T1 M6
G00 G90 G54 X-30. Y15. S4000 M03
G43 H1 Z50. M08
G00 Z2.
G01 Z-0.5 F800.
G01 X120. F1600.
G00 Z50.
M05 M09
G91 G28 Z0
G90
M30
%"""


class TestGenerator(unittest.TestCase):
    def test_generated_program_is_clean_and_complete(self):
        res = generate_haas_nc_program("Bracket", 100, 60, 20, "20,15,5,18; 80,15,5,18; 50,40,10,20", "Aluminum 6061-T6")
        self.assertEqual(res["status"], "ok")
        self.assertTrue(res["lint"]["passed"], res["lint"]["issues"])
        prog = res["program"]
        self.assertTrue(prog.startswith("%") and prog.rstrip().endswith("%"))
        self.assertIn("M30", prog)
        self.assertEqual(prog.count("M6"), 3)  # face mill + two drill sizes
        self.assertIn("G83", prog)  # 18 mm deep in a 5 mm hole is a peck cycle
        self.assertIn("G81", prog)  # the 10 mm hole is shallow relative to its diameter
        self.assertIn("G80", prog)

    def test_rejects_hole_outside_stock_and_too_deep(self):
        self.assertEqual(generate_haas_nc_program("x", 50, 50, 10, "80,10,5,5")["status"], "error")
        self.assertEqual(generate_haas_nc_program("x", 50, 50, 10, "10,10,5,15")["status"], "error")
        self.assertEqual(generate_haas_nc_program("x", 0, 50, 10, "")["status"], "error")

    def test_stainless_runs_slower_than_aluminum(self):
        def spindle(mat):
            prog = generate_haas_nc_program("x", 100, 60, 20, "", mat)["program"]
            return int(re.search(r"S(\d+) M03", prog).group(1))
        self.assertGreater(spindle("Aluminum 6061-T6"), spindle("Stainless Steel 304"))


class TestLinter(unittest.TestCase):
    def test_good_program_passes(self):
        res = lint_nc_program(GOOD, stock_thickness_mm=20)
        self.assertTrue(res["passed"], res["issues"])

    def test_catches_classic_mistakes(self):
        bad = GOOD.replace("G43 H1 Z50. M08", "Z50. M08").replace("G21", "G20 G21").replace("X120.", "X120")
        res = lint_nc_program(bad, stock_thickness_mm=20)
        self.assertFalse(res["passed"])
        self.assertTrue({"MIXED_UNITS", "NO_DECIMAL", "NO_TOOL_LENGTH_OFFSET"} <= codes(res), codes(res))

    def test_catches_spindle_feed_and_depth_problems(self):
        res = lint_nc_program(GOOD.replace("S4000 M03", "").replace("F800.", "").replace("Z-0.5", "Z-25."), stock_thickness_mm=20)
        self.assertTrue({"SPINDLE_OFF", "NO_FEED", "TOO_DEEP"} <= codes(res), codes(res))

    def test_catches_rapid_into_stock_and_missing_end(self):
        res = lint_nc_program(GOOD.replace("G01 Z-0.5 F800.", "G00 Z-0.5").replace("M30\n", ""))
        self.assertTrue({"RAPID_BELOW_ZERO", "NO_PROGRAM_END"} <= codes(res), codes(res))

    def test_unclosed_canned_cycle_is_flagged_and_empty_rejected(self):
        prog = GOOD.replace("G01 Z-0.5 F800.", "G81 X10. Y10. Z-5. R2. F100.").replace("G01 X120. F1600.\nG00 Z50.\n", "X20. Y10.\n")
        self.assertIn("CYCLE_NOT_CANCELLED", codes(lint_nc_program(prog)))
        self.assertEqual(lint_nc_program("  ")["status"], "error")


class TestRegistration(unittest.TestCase):
    def test_tools_registered_and_offered_for_nc_questions(self):
        names = {t.__name__ for t in ERP_ANALYTICS_TOOLS}
        self.assertTrue({"generate_haas_nc_program", "lint_nc_program"} <= names)
        intent = classify_intent("Write an NC program for a bracket on the Haas")
        self.assertEqual(intent, "nc_cam")
        self.assertIn("lint_nc_program", {t.__name__ for t in select_tools(intent, ERP_ANALYTICS_TOOLS)})


if __name__ == "__main__":
    unittest.main()
