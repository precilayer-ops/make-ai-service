import json
import os
import sys
import unittest

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from core.guardrails import OUT_OF_SCOPE_REPLY
from evals.checks import evaluate

CASES = json.load(open(os.path.join(BASE_DIR, "evals", "cases.json"), encoding="utf-8"))["cases"]


class TestCaseFile(unittest.TestCase):
    def test_enough_unique_well_formed_cases(self):
        ids = [c["id"] for c in CASES]
        self.assertGreaterEqual(len(CASES), 60)
        self.assertEqual(len(ids), len(set(ids)))
        known = {"refused", "allow_code", "tools_any", "tools_none", "must_any", "must_not", "mode", "stream", "max_seconds", "history"}
        for c in CASES:
            self.assertTrue(c["prompt"].strip())
            self.assertFalse(set(c) - known - {"id", "category", "prompt"}, c["id"])


class TestChecks(unittest.TestCase):
    def ok(self, **kw):
        base = {"text": "A fine answer about milestone status.", "model": "m", "tools": ["read_code_file"], "seconds": 5}
        base.update(kw)
        return base

    def test_passing_answer(self):
        case = {"refused": False, "tools_any": ["read_code_file"], "must_any": ["milestone"]}
        self.assertEqual(evaluate(case, self.ok()), [])

    def test_refusal_expectations(self):
        refusal = self.ok(text=OUT_OF_SCOPE_REPLY, model="guardrail", tools=[])
        self.assertEqual(evaluate({"refused": True}, refusal), [])
        self.assertTrue(evaluate({"refused": False}, refusal))
        self.assertTrue(evaluate({"refused": True}, self.ok()))

    def test_detects_leaks_and_broken_answers(self):
        leak = self.ok(text="It is in src/Admin/Foo.js and\n```javascript\nconst a = () => 1;\n```")
        self.assertTrue(any("leaked" in f for f in evaluate({}, leak)))
        self.assertEqual([f for f in evaluate({"allow_code": True}, leak) if "leaked" in f], [])
        self.assertTrue(evaluate({}, self.ok(text="Reached maximum tool execution rounds without a final response.")))
        self.assertTrue(evaluate({}, self.ok(text="")))
        self.assertTrue(evaluate({}, self.ok(error="boom")))

    def test_tool_and_text_expectations(self):
        self.assertTrue(evaluate({"tools_any": ["lint_nc_program"]}, self.ok()))
        self.assertTrue(evaluate({"tools_none": ["read_code_file"]}, self.ok()))
        self.assertTrue(evaluate({"must_not": ["milestone"]}, self.ok()))
        self.assertTrue(evaluate({"max_seconds": 1}, self.ok()))
        self.assertEqual(evaluate({"stream": True, "tools_any": ["x"]}, self.ok(tools=[])), [])


if __name__ == "__main__":
    unittest.main()
