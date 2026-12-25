import json
import os
import unittest

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _load(name):
    with open(os.path.join(BASE_DIR, "evals", name), encoding="utf-8") as f:
        return json.load(f)


class TestSmokeSet(unittest.TestCase):
    def test_every_smoke_question_is_in_the_bank_and_listed_once(self):
        bank = {q["id"] for q in _load("question_bank.json")["questions"]}
        ids = [s["id"] for s in _load("smoke_set.json")["questions"]]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertFalse(set(ids) - bank)

    def test_the_smoke_set_reaches_every_module_and_kind_of_the_bank(self):
        bank = {q["id"]: q for q in _load("question_bank.json")["questions"]}
        smoke = [bank[s["id"]] for s in _load("smoke_set.json")["questions"]]
        for field in ("module", "kind"):
            self.assertEqual({q[field] for q in smoke}, {q[field] for q in bank.values()}, field)


if __name__ == "__main__":
    unittest.main()
