"""Answer verification: a draft answer may only name records and money figures that the tools actually returned.

Deterministic (no extra model call). The router runs `check_answer` on a finished draft; if something is not backed
by the data it adds one repair message and lets the model fix the answer once. If a reference is still unbacked
afterwards, `closing_note` tells the user instead of letting it pass silently.

Checks:
  * record references (SO-2024-0012, NCR-17, PO123456, 24-character ids) must appear in the evidence;
  * money amounts (e.g. Rs 12,40,000 / $1,250.50 / INR 3 lakh), and bare figures such as table cells (1,415,697,569.67)
    and percentages (1.02%) when a tool was used, must equal a number in the evidence to the precision shown (a figure
    shown to the paisa must match to the paisa; 12.4 lakh may differ by 0.05 lakh). Wording that says "about" or
    "approximately" gets a 1% margin. A sentence that says it is a calculation (total, difference, average ...) must
    still match a returned figure, or be the exact sum or difference of two returned figures, or the result of a division
    the sentence writes out ("₹7,22,62,132.53 total / 333 POs") between two returned figures: a label such as
    "Total Cost" is not a licence for a wrong number.
Evidence = everything earlier in the conversation: tool results, tool inputs, the user's words and earlier replies.
"""

from __future__ import annotations

import bisect
import json
import re
from typing import Any, Dict, List, Tuple

VERIFY_INTENTS = {"data", "cad_quote", "draft", "unknown"}
# Tools that return notes, source code, logs, engineering masters or machining help rather than business records: an
# answer that read only these is checked only for a live-data intent, as before (CAD quotes are one).
_NON_RECORD_TOOLS = {"get_knowledge_reference", "find_in_code", "read_code_file", "search_codebase", "read_pm2_logs",
                     "get_manufacturing_master_data", "get_cam_setup_and_tooling_advice", "estimate_cad_part_cost",
                     "generate_haas_nc_program", "lint_nc_program"}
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
# A figure with no currency sign: thousands-grouped (1,415,697,569.67 or lakh style 1,41,56,97,569) or 4+ digits with decimals.
# The last group has three digits, so a list such as "weeks 48,49,50" is not read as one number.
_BARE_RE = re.compile(r"(?<![\w.,])(\d{1,3}(?:,\d{2,3})*,\d{3}(?:\.\d+)?|\d{4,}\.\d{2,})(?!\w|,\d|\.\d)")
_PCT_RE = re.compile(r"(?<![\w.,])(\d{1,3}(?:,\d{2,3})*\.\d+)\s?%")
_APPROX = re.compile(r"\b(approx\w*|about|roughly|around|estimate\w*|nearly|almost)\b", re.I)
_CALC = re.compile(r"\b(total\w*|sum\w*|add\w*|combin\w*|altogether|together|average\w*|avg|calculat\w*|differ\w*|per unit|each|"
                   r"margin\w*|saving\w*|increas\w*|decreas\w*|less|minus|net|remain\w*|outstanding|balance)\b", re.I)
_MIN_PARTNER = 100.0  # the two figures of a sum or difference must be money-sized, not counts
# A division written out in the answer: "<figure> [words] / <figure>" or "... divided by ...".
_DIV_RE = re.compile(r"(\d[\d,]*(?:\.\d+)?)\s*(lakhs?|crores?|cr|million|mn)?[^\d/÷\n]{0,40}?(?:/|÷|\bdivided by\b)\s*"
                     r"(?:₹|\$|€|£|Rs\.?|INR|USD|EUR)?\s*(\d[\d,]*(?:\.\d+)?)", re.I)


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


def _close(sorted_vals: List[float], x: float, tol: float) -> bool:
    tol += 1e-6 + abs(x) * 1e-12
    i = bisect.bisect_left(sorted_vals, x - tol)
    return i < len(sorted_vals) and sorted_vals[i] <= x + tol


def _shown(num_text: str, scale: float = 1.0) -> Tuple[float, float]:
    """(value, rounding tolerance) of a figure as written: half of its last shown decimal, times the scale (12.4 lakh)."""
    raw = num_text.replace(",", "").rstrip(".")
    decimals = len(raw.split(".")[1]) if "." in raw else 0
    return float(raw) * scale, 0.5 * (10 ** -decimals) * scale


def _sum_or_difference(sorted_vals: List[float], x: float, tol: float) -> bool:
    """x equals the sum or difference of two returned money-sized figures."""
    vals = [v for v in sorted_vals if v >= _MIN_PARTNER][:50000]
    t = tol
    for a in vals:
        if a <= x and (x - a) >= _MIN_PARTNER and _close(vals, x - a, t):
            return True
        if a > x and _close(vals, a - x, t) and (a - x) >= _MIN_PARTNER:
            return True
    return False


def _shown_division(sentence: str, sorted_vals: List[float], x: float, tol: float) -> bool:
    """x is the result of a division the sentence writes out, between two returned figures."""
    for m in _DIV_RE.finditer(sentence):
        try:
            (a, ta), (b, tb) = _shown(m.group(1), _SCALE.get((m.group(2) or "").lower(), 1.0)), _shown(m.group(3))
        except ValueError:
            continue
        if b > 0 and _close(sorted_vals, a, ta) and _close(sorted_vals, b, tb) and abs(x - a / b) <= tol + 1e-9:
            return True
    return False


def _sentence_of(text: str, pos: int) -> str:
    start = max(text.rfind(".", 0, pos), text.rfind("\n", 0, pos))
    end_candidates = [e for e in (text.find("\n", pos), text.find(". ", pos)) if e != -1]
    return text[start + 1: min(end_candidates) if end_candidates else len(text)]


def find_unsupported(answer: str, evidence: str, tools_used: bool = True) -> Tuple[List[str], List[str]]:
    """(unbacked record references, unbacked money amounts) in the answer. Bare figures and percentages are checked only
    when a tool was used (without one, ordinary manufacturing text has its own percentages)."""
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
    money_spans: List[Tuple[int, int]] = []

    def backed(val: float, tol: float, pos: int, percent: bool = False) -> bool:
        if _close(ev_nums, val, tol) or (percent and _close(ev_nums, val / 100, tol / 100)):
            return True
        sentence = _sentence_of(answer, pos)
        if _APPROX.search(sentence) and _close(ev_nums, val, max(tol, abs(val) * 0.01)):
            return True
        return not percent and ((bool(_CALC.search(sentence)) and _sum_or_difference(ev_nums, val, tol))
                                or _shown_division(sentence, ev_nums, val, tol))

    for m in _MONEY_RE.finditer(answer):
        money_spans.append(m.span())
        try:
            val, tol = _shown(m.group(1), _SCALE.get((m.group(2) or "").lower(), 1.0))
        except ValueError:
            continue
        if val < 100 or backed(val, tol, m.start()):
            continue
        shown = m.group(0).strip()
        if shown not in amounts:
            amounts.append(shown)
    if tools_used:
        for rx, percent in ((_BARE_RE, False), (_PCT_RE, True)):
            for m in rx.finditer(answer):
                if any(s <= m.start() < e for s, e in money_spans):
                    continue
                try:
                    val, tol = _shown(m.group(1))
                except ValueError:
                    continue
                if (not percent and val < 1000) or backed(val, tol, m.start(), percent):
                    continue
                shown = m.group(0).strip()
                if shown not in amounts:
                    amounts.append(shown)
    return refs, amounts


def checks_apply(intent: str, tool_names: List[str]) -> bool:
    """Whether answers are checked against the tool results: for live-data intents, and for any answer once a tool that
    reads business records has been used, whatever the question looked like (a how-to question can still be answered
    with figures)."""
    return intent in VERIFY_INTENTS or any(n not in _NON_RECORD_TOOLS for n in tool_names)


def check_answer(answer: str, messages: List[Dict[str, Any]], history_len: int, tool_names: List[str], intent: str) -> Tuple[List[str], List[str]]:
    """Run the check when it applies (live-data and ambiguous intents). With no tool used, only the conversation so
    far counts as evidence, so any list of records or money figures that came from nowhere is flagged."""
    if not checks_apply(intent, tool_names) or not (answer or "").strip():
        return [], []
    STATS["checked"] += 1
    refs, amounts = find_unsupported(answer, evidence_from(messages, history_len), tools_used=bool(tool_names))
    if refs or amounts:
        STATS["flagged"] += 1
    return refs, amounts


def _digits(num_text: str) -> str:
    return re.sub(r"\D", "", num_text).strip("0")


def fix_miscopied(answer: str, evidence: str, tools_used: bool = True) -> Tuple[str, List[str]]:
    """(answer with miscopied figures restored, the figures restored). A model copying a long figure sometimes moves the
    decimal point (1674012212.30 written as 16,74,01,221.23). An unbacked figure whose digits, leaving out the point and
    zeros at either end, equal those of exactly one returned number is that number: it is put back as returned, to the
    decimals the answer showed. Six or more digits only, and never a lakh/crore form or a percentage."""
    _, amounts = find_unsupported(answer, evidence, tools_used)
    fixed: List[str] = []
    for shown in amounts:
        if "%" in shown or re.search(r"(lakh|crore|\bcr\b|million|\bmn\b|\d\s*[kK]\b)", shown, re.I):
            continue
        num = _NUM_RE.search(shown)
        key = _digits(num.group(0)) if num else ""
        if len(key) < 6:
            continue
        matches = {float(t.replace(",", "")) for t in _NUM_RE.findall(evidence) if _digits(t.rstrip(".")) == key}
        if len(matches) != 1:
            continue
        decimals = len(num.group(0).split(".")[1]) if "." in num.group(0) else 0
        right = f"{matches.pop():,.{decimals}f}"
        answer = answer.replace(shown, shown.replace(num.group(0), right))
        fixed.append(shown)
    return answer, fixed


_FILE_RE = re.compile(r"[A-Za-z0-9][\w.\-]*\.(?:step|stp|stl|iges|igs|x_t|sldprt|dxf|pdf)\b", re.I)


def fix_file_names(answer: str, evidence: str) -> str:
    """The answer with miscopied part file names put back. A model copying one sometimes adds or drops a zero
    (F24.PES.110.003.02 written as F24.PES.110.003.002): a name the tools did not return, that equals exactly one returned
    name when the zeros leading each number are left out, is that name."""
    def key(name: str) -> str:
        return re.sub(r"\d+", lambda m: m.group(0).lstrip("0"), name.lower())

    returned = set(_FILE_RE.findall(evidence))
    for name in set(_FILE_RE.findall(answer)) - returned:
        same = [r for r in returned if key(r) == key(name)]
        if len(same) == 1:
            answer = answer.replace(name, same[0])
    return answer


def repair_figures(answer: str, messages: List[Dict[str, Any]], history_len: int, tool_names: List[str], intent: str) -> str:
    """The answer with miscopied figures and file names put back, where the check applies."""
    if not checks_apply(intent, tool_names) or not (answer or "").strip():
        return answer
    evidence = evidence_from(messages, history_len)
    return fix_file_names(fix_miscopied(answer, evidence, tools_used=bool(tool_names))[0], evidence)


def repair_notice(refs: List[str], amounts: List[str]) -> str:
    items = ", ".join((refs + amounts)[:8])
    return (f"[Verification] These items in your draft are not in the data the tools returned: {items}. "
            "Do not state anything you did not retrieve. If you can look them up, call the tool; otherwise remove or "
            "replace them and say what could not be found. Then give the corrected final answer in plain business wording, written as the "
            "first and only reply to the user's question: do not mention this check, a correction, a mistake or an earlier draft.")


def closing_note(refs: List[str], amounts: List[str] = ()) -> str:
    """Shown only when a record reference or a figure is still unbacked after the repair round."""
    if not refs and not amounts:
        return ""
    note = ""
    if refs:
        note += "\n\n_Note: I could not confirm " + ", ".join(refs[:5]) + " in the live data, so treat that reference with caution._"
    if amounts:
        note += "\n\n_Note: I could not match " + ", ".join(list(amounts)[:5]) + " to the figures the system returned, so please check it against the page before relying on it._"
    return note
