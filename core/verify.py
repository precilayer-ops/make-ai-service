"""Answer verification: a draft answer may only name records and money figures that the tools actually returned.

Deterministic (no extra model call). The router runs `check_answer` on a finished draft; if something is not backed
by the data it adds one repair message and lets the model fix the answer once. If a reference is still unbacked
afterwards, `closing_note` tells the user instead of letting it pass silently.

Checks:
  * record references (SO-2024-0012, NCR-17, PO123456, 24-character ids) must appear in the evidence;
  * money amounts (e.g. Rs 12,40,000 / $1,250.50 / INR 3 lakh) must match a number in the evidence, unless the
    sentence says it is a calculation (total, average, approx ...).
Evidence = everything earlier in the conversation: tool results, tool inputs, the user's words and earlier replies.
"""

from __future__ import annotations

import bisect
import json
import re
from typing import Any, Dict, List, Tuple

VERIFY_INTENTS = {"data", "cad_quote", "unknown"}
STATS: Dict[str, int] = {"checked": 0, "flagged": 0}

_ID_RE = re.compile(r"\b(?:[A-Z]{2,6}[-/]\d[\w/-]*|[A-Z]{2,6}\d{3,}[\w-]*|[0-9a-f]{24})\b")
_NOT_RECORDS = {"ISO", "ASTM", "DIN", "BS", "EN", "AISI", "SAE", "GST", "IEC", "ANSI", "UNS", "HRC", "HV", "AMS",
                "MIL", "JIS", "GB", "IS", "ASME", "NABL", "UTF", "RAL", "HSN", "SAC", "PAN", "TDS", "TCS"}
# Code-like tokens (letters and digits, e.g. 48GN, Q_17AC-V-0) leading several lines with no source in the
# conversation mean the list was made up.
_UNIT_RE = re.compile(r"^\d+(\.\d+)?[/-]?(hr|part|year|mm|cm|m|kg|g|mg|rpm|hrs?|min|mins|sec|s|pcs?|nos|inr|usd|hz|kw|mpa|hrc|hv|ra|um|am|pm|x|th|st|nd|rd|qty|days?|l|ml|kn|n|nm|v|a|w)$", re.I)
_MONTHS = {"jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"}
_LIST_THRESHOLD = 4
_MONEY_RE = re.compile(
    r"(?:₹|\$|€|£|\bRs\.?|\bINR|\bUSD|\bEUR)\s?(\d[\d,]*(?:\.\d+)?)\s*(lakhs?|crores?|cr|million|mn|k|K)?\b")
_SCALE = {"lakh": 1e5, "lakhs": 1e5, "crore": 1e7, "crores": 1e7, "cr": 1e7, "million": 1e6, "mn": 1e6, "k": 1e3}
_NUM_RE = re.compile(r"\d[\d,]*\.?\d*")
_DERIVED = re.compile(r"\b(total|sum|combined|altogether|together|average|avg|approx\w*|about|roughly|around|"
                      r"calculated|difference|estimate\w*|per unit|each|margin|saving\w*|increase|decrease)\b", re.I)


def _texts(content: Any, tools_only: bool = False) -> List[str]:
    out: List[str] = []
    for b in content if isinstance(content, list) else []:
        if not isinstance(b, dict):
            continue
        if "text" in b and not tools_only:
            out.append(str(b["text"]))
        if "toolResult" in b:
            out.extend(_texts(b["toolResult"].get("content"), tools_only=False))
        if "toolUse" in b:
            out.append(json.dumps(b["toolUse"].get("input") or {}, default=str))
    return out


def evidence_from(messages: List[Dict[str, Any]], history_len: int) -> str:
    """Text the answer may draw on: the conversation before this turn (including the user's question), plus only the
    tool calls and tool results of this turn. The model's own drafts and our repair notes never count."""
    history = [t for m in messages[:history_len] for t in _texts(m.get("content"))]
    this_turn = [t for m in messages[history_len:] for t in _texts(m.get("content"), tools_only=True)]
    return "\n".join(history + this_turn)


def _numbers(text: str) -> List[float]:
    vals = []
    for m in _NUM_RE.finditer(text):
        raw = m.group(0).replace(",", "").rstrip(".")
        try:
            vals.append(float(raw))
        except ValueError:
            pass
    return sorted(set(vals))


def _close(sorted_vals: List[float], x: float) -> bool:
    tol = max(0.51, abs(x) * 0.01)  # rounding to whole units or 1% is fine
    i = bisect.bisect_left(sorted_vals, x - tol)
    return i < len(sorted_vals) and sorted_vals[i] <= x + tol


def _sentence_of(text: str, pos: int) -> str:
    start = max(text.rfind(".", 0, pos), text.rfind("\n", 0, pos))
    end_candidates = [e for e in (text.find("\n", pos), text.find(". ", pos)) if e != -1]
    return text[start + 1: min(end_candidates) if end_candidates else len(text)]


def find_unsupported(answer: str, evidence: str) -> Tuple[List[str], List[str]]:
    """(unbacked record references, unbacked money amounts) in the answer."""
    ev_norm = re.sub(r"[^A-Z0-9]", "", evidence.upper())
    ev_nums = _numbers(evidence)
    refs: List[str] = []
    for m in _ID_RE.finditer(answer):
        tok = m.group(0)
        if re.split(r"[-/\d]", tok, maxsplit=1)[0] in _NOT_RECORDS:
            continue
        if re.sub(r"[^A-Z0-9]", "", tok.upper()) not in ev_norm and tok not in refs:
            refs.append(tok)
    # A made-up record list has an unbacked id at the START of several lines ("1. Q_17AC-V-0", "- 48GN", "| 48GN |").
    # Inline mentions (6061-T6, 3-axis, 60/hr) are ordinary manufacturing text and are not checked this way.
    generic: List[str] = []
    for line in answer.splitlines():
        first = re.match(r"[\s>*\-\u2022\d.)|]*([A-Za-z0-9][A-Za-z0-9_/-]*)", line)
        tok = first.group(1) if first else ""
        segs = re.split(r"[-_/]", tok)
        if (len(tok) < 4 or not re.search(r"\d", tok) or not re.search(r"[A-Za-z]", tok) or tok in refs or tok in generic
                or _UNIT_RE.match(tok) or segs[0].upper() in _NOT_RECORDS
                or any(sg.isalpha() and sg[:3].lower() in _MONTHS and len(sg) <= 9 for sg in segs)):
            continue
        if re.sub(r"[^A-Z0-9]", "", tok.upper()) not in ev_norm:
            generic.append(tok)
    if len(generic) >= _LIST_THRESHOLD:
        refs.extend(generic[:8])
    amounts: List[str] = []
    for m in _MONEY_RE.finditer(answer):
        try:
            val = float(m.group(1).replace(",", "")) * _SCALE.get((m.group(2) or "").lower(), 1.0)
        except ValueError:
            continue
        if val < 100 or _close(ev_nums, val) or _DERIVED.search(_sentence_of(answer, m.start())):
            continue
        shown = m.group(0).strip()
        if shown not in amounts:
            amounts.append(shown)
    return refs, amounts


def check_answer(answer: str, messages: List[Dict[str, Any]], history_len: int, tool_names: List[str], intent: str) -> Tuple[List[str], List[str]]:
    """Run the check when it applies (live-data and ambiguous intents). With no tool used, only the conversation so
    far counts as evidence, so any list of records or money figures that came from nowhere is flagged."""
    if intent not in VERIFY_INTENTS or not (answer or "").strip():
        return [], []
    STATS["checked"] += 1
    refs, amounts = find_unsupported(answer, evidence_from(messages, history_len))
    if refs or amounts:
        STATS["flagged"] += 1
    return refs, amounts


def repair_notice(refs: List[str], amounts: List[str]) -> str:
    items = ", ".join((refs + amounts)[:8])
    return (f"[Verification] These items in your draft are not in the data the tools returned: {items}. "
            "Do not state anything you did not retrieve. If you can look them up, call the tool; otherwise remove or "
            "replace them and say what could not be found. Then give the corrected final answer in plain business wording.")


def closing_note(refs: List[str]) -> str:
    """Shown only when a record reference is still unbacked after the repair round."""
    if not refs:
        return ""
    return "\n\n_Note: I could not confirm " + ", ".join(refs[:5]) + " in the live data, so treat that reference with caution._"
