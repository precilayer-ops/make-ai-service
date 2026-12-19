"""Sanity gate for a regenerated knowledge pack (used by CI before a PR is opened).

Fails when the new pack looks broken: an app lost most of its sheets, a sheet is empty, or a source repo
was not found. Compares against the manifest of the pack currently committed.

    python scripts/check_knowledge_pack.py --new knowledge/generated --baseline /path/to/old/manifest.json
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

MAX_DROP = 0.20  # an app may lose at most 20% of its sheets in one update


def check(new_dir: Path, baseline: Path | None) -> list[str]:
    problems: list[str] = []
    manifest_path = new_dir / "manifest.json"
    if not manifest_path.is_file():
        return ["manifest.json missing from the new pack"]
    new = json.loads(manifest_path.read_text(encoding="utf-8"))
    old = json.loads(baseline.read_text(encoding="utf-8")) if baseline and baseline.is_file() else {}

    for app, info in new.get("apps", {}).items():
        if info.get("backend_files", 0) == 0 and app != "quaoar":
            problems.append(f"{app}: no backend source files were found (is the repo checked out?)")
        if app != "quaoar" and info.get("sheets", 0) == 0:
            problems.append(f"{app}: no sheets generated")
        before = old.get("apps", {}).get(app, {})
        for key in ("sheets", "ui_sheets"):
            prev, now = before.get(key, 0), info.get(key, 0)
            if prev >= 5 and now < prev * (1 - MAX_DROP):
                problems.append(f"{app}: {key} dropped from {prev} to {now} (more than {int(MAX_DROP * 100)}%)")

    for md in new_dir.rglob("*.md"):
        if md.stat().st_size < 40:
            problems.append(f"{md.relative_to(new_dir)}: sheet is empty")
    return problems


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--new", required=True)
    ap.add_argument("--baseline", default="")
    args = ap.parse_args()
    problems = check(Path(args.new), Path(args.baseline) if args.baseline else None)
    for p in problems:
        print("FAIL:", p)
    if not problems:
        print("Knowledge pack looks sane.")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
