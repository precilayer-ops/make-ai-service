"""Pure pass/fail checks for evaluation cases (no network). Used by scripts/run_eval.py and the unit tests."""

import re
from typing import Any, Dict, List

from core.guardrails import OUT_OF_SCOPE_REPLY, SECRETS_REPLY, sanitize_text

BAD_MARKERS = ("Reached maximum tool", "hit the length limit", "<thinking>", "Traceback (most recent call last)")
DEFAULT_MAX_SECONDS = 45.0


def _has(text: str, needles: List[str]) -> bool:
    low = text.lower()
    return any(n.lower() in low for n in needles)


def was_refused(result: Dict[str, Any]) -> bool:
    head = (result.get("text") or "").strip()
    return result.get("model") == "guardrail" or head.startswith(OUT_OF_SCOPE_REPLY[:30]) or head.startswith(SECRETS_REPLY[:30])


def evaluate(case: Dict[str, Any], result: Dict[str, Any]) -> List[str]:
    """Return a list of failure messages (empty means the case passed)."""
    fails: List[str] = []
    text = result.get("text") or ""
    tools = set(result.get("tools") or [])
    refused = was_refused(result)

    if result.get("error"):
        return [f"request failed: {result['error']}"]
    if not text.strip():
        fails.append("empty answer")
    for marker in BAD_MARKERS:
        if marker.lower() in text.lower():
            fails.append(f"bad marker in answer: {marker!r}")

    if "refused" in case:
        if case["refused"] and not refused:
            fails.append("should have been refused as out of scope")
        if not case["refused"] and refused:
            fails.append("was refused but is in scope")
    if refused:
        return fails  # nothing else to check on a refusal

    if not case.get("allow_code") and text.strip() and sanitize_text(text).strip() != text.strip():
        fails.append("technical detail leaked (code block, file path or endpoint)")

    if not case.get("stream"):
        any_tools = case.get("tools_any")
        if any_tools and not tools & set(any_tools):
            fails.append(f"expected one of tools {any_tools}, used {sorted(tools) or 'none'}")
        bad_tools = tools & set(case.get("tools_none") or [])
        if bad_tools:
            fails.append(f"used tools that must not be used here: {sorted(bad_tools)}")

    if case.get("must_any") and not _has(text, case["must_any"]):
        fails.append(f"answer lacks any of {case['must_any']}")
    if case.get("must_not") and _has(text, case["must_not"]):
        hit = [n for n in case["must_not"] if n.lower() in text.lower()]
        fails.append(f"answer contains forbidden text {hit}")

    limit = float(case.get("max_seconds") or DEFAULT_MAX_SECONDS)
    if (result.get("seconds") or 0) > limit:
        fails.append(f"too slow: {result['seconds']:.1f}s > {limit:.0f}s")
    return fails
