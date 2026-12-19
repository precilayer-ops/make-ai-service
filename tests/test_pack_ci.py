"""Tests for the CI sanity gate and reproducible pack output."""
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import check_knowledge_pack as gate  # noqa: E402


def _pack(root: Path, apps: dict) -> Path:
    root.mkdir(parents=True, exist_ok=True)
    (root / "manifest.json").write_text(json.dumps({"apps": apps}), encoding="utf-8")
    return root


GOOD = {"make": {"sheets": 100, "ui_sheets": 50, "backend_files": 10}, "quaoar": {"sheets": 3, "ui_sheets": 0, "backend_files": 0}}


class TestGate(unittest.TestCase):
    def test_passes_when_stable(self):
        with tempfile.TemporaryDirectory() as t:
            new = _pack(Path(t) / "new", GOOD)
            old = _pack(Path(t) / "old", GOOD)
            self.assertEqual(gate.check(new, old / "manifest.json"), [])

    def test_fails_on_big_drop(self):
        with tempfile.TemporaryDirectory() as t:
            new = _pack(Path(t) / "new", {"make": {"sheets": 50, "ui_sheets": 50, "backend_files": 10}})
            old = _pack(Path(t) / "old", GOOD)
            self.assertTrue(any("sheets dropped" in p for p in gate.check(new, old / "manifest.json")))

    def test_fails_when_repo_missing(self):
        with tempfile.TemporaryDirectory() as t:
            new = _pack(Path(t) / "new", {"make": {"sheets": 0, "ui_sheets": 0, "backend_files": 0}})
            problems = gate.check(new, None)
            self.assertTrue(any("no backend source files" in p for p in problems))

    def test_fails_on_empty_sheet(self):
        with tempfile.TemporaryDirectory() as t:
            new = _pack(Path(t) / "new", GOOD)
            (new / "make").mkdir()
            (new / "make" / "x.md").write_text("", encoding="utf-8")
            self.assertTrue(any("empty" in p for p in gate.check(new, None)))


if __name__ == "__main__":
    unittest.main()
