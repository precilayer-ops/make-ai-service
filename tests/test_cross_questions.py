import importlib
import json
import os
import unittest

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class TestCrossQuestions(unittest.TestCase):
    def test_every_test_is_well_formed_and_listed_once(self):
        with open(os.path.join(BASE_DIR, "evals", "cross_questions.json"), encoding="utf-8") as f:
            tests = json.load(f)["tests"]
        ids = [t["id"] for t in tests]
        self.assertEqual(len(ids), len(set(ids)))
        for t in tests:
            self.assertIn(t["chat"], ("make", "mes"), t["id"])
            self.assertGreaterEqual(len(t["turns"]), 2, t["id"])  # a challenge needs an answer to challenge
            self.assertTrue(t["expect"].strip() and t["kind"].strip(), t["id"])
            if "check" in t:  # the runner fetches this record itself, so it must name a real tool
                module, _, name = t["check"]["tool"].rpartition(".")
                self.assertTrue(callable(getattr(importlib.import_module(module), name)), t["id"])
        self.assertEqual({t["chat"] for t in tests}, {"make", "mes"})


if __name__ == "__main__":
    unittest.main()
