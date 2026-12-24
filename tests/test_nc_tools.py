import contextvars
import json
import os
import re
import sys
import unittest
from unittest import mock

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from core import access
from core.identity import set_current_user
from core.intent import classify_intent, select_tools
from services.analytics_tools import ERP_ANALYTICS_TOOLS
from core.llm_router import _execute_tool
from services.nc_tools import generate_haas_nc_program, lint_nc_program, start_sources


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
        self.assertEqual(generate_haas_nc_program("x", 50, 50, 10, "80,10,5,5", "Steel")["status"], "error")
        self.assertEqual(generate_haas_nc_program("x", 50, 50, 10, "10,10,5,15", "Steel")["status"], "error")
        self.assertEqual(generate_haas_nc_program("x", 0, 50, 10, "", "Steel")["status"], "error")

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

    def test_mes_sign_in_can_look_up_the_named_part(self):
        # MES once answered "no data for part 1025BA-1420" for a live job: its NC tool set had no part lookup.
        text = "Write a Haas NC program for part 1025BA-1420"
        set_current_user({"id": "mes:x", "username": "x", "role": "administrator", "source": "mes"})
        try:
            with mock.patch.object(access, "role_permissions", return_value={"production": "read"}):
                tools, _ = access.filter_tools(select_tools(classify_intent(text), ERP_ANALYTICS_TOOLS))
        finally:
            set_current_user(None)
        names = {t.__name__ for t in tools}
        self.assertIn("get_mes_production_and_wip_summary", names)
        self.assertNotIn("get_cam_setup_and_tooling_advice", names)


class TestOnlyFiguresTheUserGave(unittest.TestCase):
    """The generator cannot read a part's geometry: in a chat it builds only from figures the user typed or a tool returned."""

    @staticmethod
    def _in_chat(user_texts, call):
        def run():
            start_sources(user_texts)
            return call()
        return contextvars.Context().run(run)

    def test_made_up_part_is_refused(self):
        # MES dev, 2026-12-23: no sizes given, and the model sent the old docstring example holes and the default material.
        res = self._in_chat(
            ["Give me CAM setup and tooling advice for part 1025BA-1420: which tools, feeds and speeds should we use?"],
            lambda: generate_haas_nc_program("1025BA-1420", 100, 60, 20, "20,15,6.5,12; 60,15,6.5,12", "Aluminum 6061-T6"),
        )
        self.assertEqual(res["status"], "error")
        self.assertNotIn("program", res)
        for missing in ("100", "60", "20", "6.5", "12", "material 'Aluminum 6061-T6'"):
            self.assertIn(missing, res["error"])
        self.assertIn("Ask the user", res["error"])

    def test_facing_alone_needs_no_thickness(self):
        # Question bank qb-040: the model read "2 mm deep" as the stock thickness, then had none to give.
        res = self._in_chat(
            ["Write a Haas program to face a 100 x 50 mm aluminium block 2 mm deep with a 50 mm face mill"],
            lambda: generate_haas_nc_program("Block", 100, 50, 0, "", "aluminium", facing_depth_mm=2),
        )
        self.assertEqual(res["status"], "ok", res)
        self.assertTrue(res["lint"]["passed"], res["lint"]["issues"])
        self.assertIn("(STOCK 100.0 X 50.0 MM - ALUMINIUM)", res["program"])
        self.assertIn("G01 Z-2.0 ", res["program"])

    def test_holes_still_need_the_thickness(self):
        res = self._in_chat(
            ["Face a 100 x 60 mm steel block and drill a 6.5 mm hole 12 deep at X20 Y15"],
            lambda: generate_haas_nc_program("Block", 100, 60, 0, "20,15,6.5,12", "Steel"),
        )
        self.assertEqual(res["status"], "error")
        self.assertIn("stock thickness", res["error"])

    def test_figures_the_user_typed_are_used(self):
        res = self._in_chat(
            ["Face a 100 x 60 x 20 mm aluminium 6061 block", "and drill two 6.5 mm holes 12 deep at X20 Y15 and X60 Y15"],
            lambda: generate_haas_nc_program("Block", 100, 60, 20, "20,15,6.5,12; 60,15,6.5,12", "Aluminum 6061-T6"),
        )
        self.assertEqual(res["status"], "ok", res)

    def test_figures_a_data_tool_returned_are_used(self):
        def part_data():
            return {"bboxDx_mm": 100, "bboxDy_mm": 60, "bboxDz_mm": 20, "material": "Steel 1018", "holes": [[20, 15, 6.5, 12]]}
        registry = {"part_data": part_data, "generate_haas_nc_program": generate_haas_nc_program}

        def run():
            _execute_tool(registry, "part_data", {})
            return json.loads(_execute_tool(registry, "generate_haas_nc_program", {
                "part_name": "P1", "stock_x_mm": 100, "stock_y_mm": 60, "stock_z_mm": 20,
                "holes": "20,15,6.5,12", "material": "Steel 1018"}))
        res = self._in_chat(["Write the NC program for part P1"], run)
        self.assertEqual(res["status"], "ok", res)

    def test_one_made_up_hole_is_refused(self):
        res = self._in_chat(
            ["Face a 100 x 60 x 20 mm steel block and drill a 6.5 mm hole 12 deep at X20 Y15"],
            lambda: generate_haas_nc_program("Block", 100, 60, 20, "20,15,6.5,12; 45,30,6.5,12", "Steel"),
        )
        self.assertEqual(res["status"], "error")
        self.assertIn("Not given by the user or any tool result: 45, 30.", res["error"])


if __name__ == "__main__":
    unittest.main()
