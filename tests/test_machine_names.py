"""Machine names typed in any usual way find the machine, with or without spaces and dashes."""
import unittest

from services.mes_tools import resolve_machine_codes


class _Machines:
    """A tiny stand-in for the pl_machines collection that applies the $regex match the resolver builds."""
    def __init__(self, rows):
        self.rows = rows

    def find(self, query, _projection=None):
        import re
        rx = query["$or"][0]["code"]
        pat = re.compile(rx["$regex"], re.I)
        return [r for r in self.rows if pat.search(r["code"]) or pat.search(r.get("name", ""))]


class _Db(dict):
    pass


ROWS = [
    {"code": "VMC-1", "name": "HAAS VF2-2YT"}, {"code": "UMC-1", "name": "HAAS UMC500"},
    {"code": "VMC-7", "name": "HAAS VF2 SS"}, {"code": "VMC-5", "name": "HAAS VF2-SS 5axis"},
    {"code": "VMC-6", "name": "HAAS VF2-SS"}, {"code": "BDS-1", "name": "BANDSAW-1"}, {"code": "CMM", "name": "CMM-M574-1"},
]
DB = _Db({"pl_machines": _Machines(ROWS)})


class MachineNames(unittest.TestCase):
    def codes(self, text):
        return sorted(resolve_machine_codes(DB, text))

    def test_the_forms_people_type(self):
        for text in ("VMC-1", "vmc 1", "VMC1", "vmc1", "Vmc-1"):
            self.assertIn("VMC-1", self.codes(text), text)
        for text in ("UMC500", "umc 500", "HAAS UMC500", "umc-500", "haas umc 500"):
            self.assertEqual(self.codes(text), ["UMC-1"], text)

    def test_vf2_ss_matches_all_three_ss_machines(self):
        for text in ("VF2-SS", "vf2ss", "VF2 SS", "HAAS VF2-SS", "Haas VF-2SS"):
            self.assertEqual(self.codes(text), ["VMC-5", "VMC-6", "VMC-7"], text)

    def test_no_false_matches_and_empty_input(self):
        self.assertEqual(self.codes("lathe"), [])
        self.assertEqual(self.codes(""), [])
        self.assertEqual(self.codes("---"), [])


if __name__ == "__main__":
    unittest.main()
