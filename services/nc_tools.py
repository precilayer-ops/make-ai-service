"""Haas-style NC tools: a rule-based program linter and a deterministic generator for simple parts.

The generator covers facing plus drilled holes only. Anything more complex is written by the model and
must pass `lint_nc_program` before it is shown. Cutting data below is a conservative PLACEHOLDER table,
to be replaced with the shop's own tooling data.
"""

from __future__ import annotations

import math
import re
from contextvars import ContextVar
from typing import Any, Dict, List, Optional, Tuple

# material keyword -> (cutting speed m/min, feed per tooth mm for the face mill, drill feed mm/rev per mm of dia)
_CUT_DATA: List[Tuple[Tuple[str, ...], Tuple[float, float, float]]] = [
    (("alumin", "6061", "7075", "5083"), (250.0, 0.12, 0.020)),
    (("stainless", "304", "316", "17-4"), (80.0, 0.08, 0.008)),
    (("brass", "copper", "bronze", "c110", "c360"), (150.0, 0.10, 0.015)),
    (("titanium", "ti-6"), (45.0, 0.06, 0.006)),
    (("steel", "1018", "1045", "4140", "mild", "en8"), (120.0, 0.10, 0.012)),
]
_DEFAULT_CUT = (100.0, 0.08, 0.010)
_FACE_DIA = 50.0
_FACE_TEETH = 5
_SAFE_Z = 50.0
_RETRACT_Z = 2.0
_MAX_SPINDLE = 12000

_AXIS_RE = re.compile(r"([XYZIJKRQ])\s*(-?\d*\.?\d*)", re.I)
_WORD_RE = re.compile(r"([A-Z])\s*(-?\d+\.?\d*|-?\.\d+)", re.I)
_CYCLES = {"81", "82", "83", "73", "84", "85", "86", "76"}
_FEED_MOTION = {"1", "2", "3"}
_NUMBER_RE = re.compile(r"\d+(?:\.\d+)?")

# What the generator may build from in this chat request: the user's messages plus every tool result so far.
# Unset outside a chat request (direct calls), where there is nothing to check against.
_sources: ContextVar[Optional[List[str]]] = ContextVar("nc_sources", default=None)


def start_sources(user_texts: List[str]) -> None:
    """Begin a chat request: the generator may use only figures from these user messages and later tool results."""
    _sources.set([t for t in user_texts if t])


def add_source(text: str) -> None:
    """Record a tool result of this request as a place figures may come from."""
    sources = _sources.get()
    if sources is not None:
        sources.append(text)


def _not_given(figures: List[float], material: str) -> List[str]:
    """Figures and material that appear in no user message and no tool result of this request."""
    sources = _sources.get()
    if sources is None:
        return []
    text = " ".join(sources).lower()
    given = {float(n) for n in _NUMBER_RE.findall(text)}
    missing = list(dict.fromkeys(f"{abs(v):g}" for v in figures if abs(v) not in given))
    words = re.findall(r"[a-z0-9]{3,}", (material or "").lower())
    keys = next((k for k, _ in _CUT_DATA if any(x in material.lower() for x in k)), ())
    if not any(w in text for w in words) and not any(k in text for k in keys):
        missing.append(f"material '{material}'")
    return missing


def _cut_data(material: str) -> Tuple[float, float, float]:
    m = (material or "").lower()
    for keys, data in _CUT_DATA:
        if any(k in m for k in keys):
            return data
    return _DEFAULT_CUT


def _rpm(vc: float, dia: float) -> int:
    return int(min(_MAX_SPINDLE, round(vc * 1000.0 / (math.pi * dia), -1)))


def _f(v: float) -> str:
    s = f"{v:.3f}".rstrip("0")
    return s + "0" if s.endswith(".") else s


def _parse_holes(holes: str) -> List[Tuple[float, float, float, float]]:
    out = []
    for chunk in re.split(r"[;\n]+", holes or ""):
        nums = re.findall(r"-?\d+\.?\d*", chunk)
        if len(nums) >= 4:
            x, y, d, depth = (float(n) for n in nums[:4])
            if d > 0 and depth > 0:
                out.append((x, y, d, depth))
    return out


def generate_haas_nc_program(
    part_name: str,
    stock_x_mm: float,
    stock_y_mm: float,
    stock_z_mm: float,
    holes: str,
    material: str,
    facing_depth_mm: float = 0.5,
    program_number: int = 1000,
) -> Dict[str, Any]:
    """Generate a Haas-format NC program (metric, G54) for facing a block and drilling holes, already linted.

    Only for simple parts: one face-milling pass set plus drilled holes. For profiles, pockets or
    anything else, write the program and check it with lint_nc_program. Cutting data is a PLACEHOLDER.
    Every stock size, hole and material must come from the user or a data tool result: this tool cannot read
    a part's geometry. If any is missing, ask the user for it; never fill one in.

    Args:
        part_name: Name shown in the program header comment.
        stock_x_mm: Stock length along X in mm (work zero is the X0 Y0 corner, Z0 on the top face).
        stock_y_mm: Stock width along Y in mm.
        stock_z_mm: Stock thickness in mm, or 0 if the user did not give it: facing alone does not need it, drilled holes do. "Face 2 mm deep" is facing_depth_mm, not the thickness.
        holes: REQUIRED. Every drilled hole the user gave, each as 'x,y,diameter,depth', separated by semicolons. Use an empty string only if there are no holes.
        material: The material the user gave.
        facing_depth_mm: Material removed from the top face, as the user gave it (default 0.5).
        program_number: Haas O-number (default 1000).
    """
    if min(stock_x_mm, stock_y_mm) <= 0 or stock_z_mm < 0:
        return {"status": "error", "error": "Stock dimensions must be positive."}
    if facing_depth_mm <= 0 or (stock_z_mm and facing_depth_mm >= stock_z_mm):
        return {"status": "error", "error": "facing_depth_mm must be more than 0 and less than the stock thickness."}
    hole_list = _parse_holes(holes)
    if hole_list and not stock_z_mm:
        return {"status": "error", "error": "Drilled holes need the stock thickness, to check each depth against it. Ask the user for it."}
    given_stock = [stock_x_mm, stock_y_mm] + ([stock_z_mm] if stock_z_mm else [])
    missing = _not_given(given_stock + [v for h in hole_list for v in h], material)
    if missing:
        return {
            "status": "error",
            "error": "Not given by the user or any tool result: " + ", ".join(missing) + ". This tool cannot read a "
                     "part's geometry. Ask the user for the stock size (X, Y, Z in mm), each hole's X, Y, diameter "
                     "and depth, and the material. Do not fill them in or show a program.",
        }
    for x, y, d, depth in hole_list:
        if not (0 <= x <= stock_x_mm and 0 <= y <= stock_y_mm):
            return {"status": "error", "error": f"Hole at X{x} Y{y} is outside the stock."}
        if depth > stock_z_mm:
            return {"status": "error", "error": f"Hole depth {depth} exceeds stock thickness {stock_z_mm}."}

    vc, fz, drill_fn = _cut_data(material)
    face_s = _rpm(vc, _FACE_DIA)
    face_f = int(round(face_s * fz * _FACE_TEETH, -1))
    step = _FACE_DIA * 0.8

    L: List[str] = [
        "%",
        f"O{int(program_number):05d} ({str(part_name).upper()[:30]})",
        f"(STOCK {' X '.join(_f(v) for v in given_stock)} MM - {str(material).upper()[:30]})",
        "(PLACEHOLDER CUTTING DATA - VERIFY AND SIMULATE BEFORE RUNNING)",
        "(WORK ZERO X0 Y0 AT STOCK CORNER, Z0 TOP FACE, G54)",
        "G21 G17 G40 G49 G80 G90",
        "",
        f"(T1 - {int(_FACE_DIA)} MM FACE MILL)",
        "T1 M6",
        f"G00 G90 G54 X{_f(-_FACE_DIA / 2 - 5)} Y{_f(0.3 * _FACE_DIA)} S{face_s} M03",
        f"G43 H1 Z{_f(_SAFE_Z)} M08",
        f"G00 Z{_f(_RETRACT_Z)}",
        f"G01 Z{_f(-facing_depth_mm)} F{face_f // 2}",
    ]
    y = 0.3 * _FACE_DIA
    rows = []
    while True:
        rows.append(y)
        if y + _FACE_DIA / 2 >= stock_y_mm:
            break
        y += step
    for i, yy in enumerate(rows):
        x_end = stock_x_mm + _FACE_DIA / 2 + 5 if i % 2 == 0 else -_FACE_DIA / 2 - 5
        L.append(f"G01 Y{_f(yy)} F{face_f}") if i else None
        L.append(f"G01 X{_f(x_end)} F{face_f}")
    L += [f"G00 Z{_f(_SAFE_Z)}", "M05 M09", "G91 G28 Z0", "G90", ""]

    tool_no = 1
    by_dia: Dict[float, List[Tuple[float, float, float]]] = {}
    for x, y2, d, depth in hole_list:
        by_dia.setdefault(d, []).append((x, y2, depth))
    for d in sorted(by_dia):
        tool_no += 1
        s = _rpm(vc * 0.5 if vc > 100 else vc, d)
        feed = max(10, int(round(s * drill_fn * d, -1)))
        deepest = max(dp for _, _, dp in by_dia[d])
        z_end = -(deepest + 0.3 * d) if deepest >= stock_z_mm - 0.01 else -deepest
        cycle = "G83" if deepest > 3 * d else "G81"
        L += [
            f"(T{tool_no} - {_f(d)} MM DRILL)",
            f"T{tool_no} M6",
            f"G00 G90 G54 X{_f(by_dia[d][0][0])} Y{_f(by_dia[d][0][1])} S{s} M03",
            f"G43 H{tool_no} Z{_f(_SAFE_Z)} M08",
        ]
        for i, (x, y2, _dp) in enumerate(by_dia[d]):
            if i == 0:
                q = f" Q{_f(max(1.0, d))}" if cycle == "G83" else ""
                L.append(f"{cycle} X{_f(x)} Y{_f(y2)} Z{_f(z_end)} R{_f(_RETRACT_Z)}{q} F{feed}")
            else:
                L.append(f"X{_f(x)} Y{_f(y2)}")
        L += ["G80", f"G00 Z{_f(_SAFE_Z)}", "M05 M09", "G91 G28 Z0", "G90", ""]

    L += ["G91 G28 Y0", "G90", "M30", "%"]
    program = "\n".join(l for l in L if l is not None)
    lint = lint_nc_program(program, stock_thickness_mm=stock_z_mm)
    return {
        "status": "ok",
        "program": program,
        "lint": lint,
        "tools_used": tool_no,
        "note": "Cutting data is a placeholder table. Verify tooling, speeds and feeds, and simulate before running.",
    }


def lint_nc_program(program: str, stock_thickness_mm: float = 0.0) -> Dict[str, Any]:
    """Check a Haas-style NC program for common mistakes before it is shown or run (read-only).

    Always call this on any NC/G-code you write by hand, fix every 'error', and then present it.

    Args:
        program: The full NC program text.
        stock_thickness_mm: Stock thickness in mm if known (enables depth checks); 0 to skip.
    """
    issues: List[Dict[str, Any]] = []

    def add(line: int, sev: str, code: str, msg: str) -> None:
        issues.append({"line": line, "severity": sev, "code": code, "message": msg})

    raw_lines = (program or "").splitlines()
    lines = [(i + 1, re.sub(r"\(.*?\)", "", ln).strip().upper()) for i, ln in enumerate(raw_lines)]
    code_lines = [(n, ln) for n, ln in lines if ln]
    if not code_lines:
        return {"status": "error", "error": "Empty program."}

    if code_lines[0][1] != "%":
        add(code_lines[0][0], "warning", "NO_START_PERCENT", "Haas programs normally start with a % line.")
    if code_lines[-1][1] != "%":
        add(code_lines[-1][0], "warning", "NO_END_PERCENT", "Haas programs normally end with a % line.")
    if not any(re.match(r"^O\d+", ln) for _, ln in code_lines):
        add(code_lines[0][0], "error", "NO_PROGRAM_NUMBER", "Missing O-number (e.g. O01000).")
    if not any(re.search(r"\bM0?30\b|\bM0?99\b", ln) for _, ln in code_lines):
        add(code_lines[-1][0], "error", "NO_PROGRAM_END", "Missing M30 (program end).")

    all_text = " ".join(ln for _, ln in code_lines)
    g20, g21 = bool(re.search(r"\bG0?20\b", all_text)), bool(re.search(r"\bG0?21\b", all_text))
    if g20 and g21:
        add(code_lines[0][0], "error", "MIXED_UNITS", "Both G20 (inch) and G21 (mm) appear; use one unit system.")
    elif not g20 and not g21:
        add(code_lines[0][0], "error", "NO_UNITS", "No G20/G21 unit code; set units explicitly.")
    if not re.search(r"\bG0?90\b", all_text):
        add(code_lines[0][0], "warning", "NO_G90", "No G90 (absolute mode) declared.")

    modal_motion: Optional[str] = None
    tool_pending = False  # a T..M6 happened and no G43 yet
    tool_loaded = offset_set = coolant_on = spindle_on = False
    feed_set = work_offset = False
    cycle_open_line: Optional[int] = None
    inch = g20 and not g21

    for n, ln in code_lines:
        if ln == "%" or re.match(r"^O\d+", ln):
            continue
        ln = re.sub(r"^N\d+\s*", "", ln)
        words = [(w.upper(), v) for w, v in _WORD_RE.findall(ln)]
        gs = {str(int(float(v))) for w, v in words if w == "G"}
        ms = {str(int(float(v))) for w, v in words if w == "M"}
        letters = {w for w, _ in words}
        z_vals = [float(v) for w, v in words if w == "Z"]

        # Haas reads an axis value without a decimal point as thousandths: X50 means 0.050
        for w, v in words:
            if w in "XYZIJKRQ" and v not in ("0", "-0") and "." not in v:
                add(n, "error", "NO_DECIMAL", f"{w}{v} has no decimal point; Haas reads it as thousandths ({w}{v}. is meant?).")
        if re.search(r"\bT\d+", ln) and ("6" in ms):
            tool_pending, tool_loaded, spindle_on, feed_set, offset_set = True, True, False, False, False
        if {"54", "55", "56", "57", "58", "59"} & gs:
            work_offset = True
        if "43" in gs:
            offset_set, tool_pending = True, False
        if "49" in gs:
            offset_set = False
        if "S" in letters and ({"3", "4"} & ms):
            spindle_on = True
        elif {"3", "4"} & ms:
            spindle_on = True
            add(n, "warning", "NO_SPINDLE_SPEED", "M03/M04 without an S word on this line; confirm speed was set.")
        if "5" in ms:
            spindle_on = False
        if "8" in ms:
            coolant_on = True
        if "9" in ms:
            coolant_on = False
        if "F" in letters:
            feed_set = True

        motion = next((g for g in ("0", "1", "2", "3") if g in gs), None)
        cycle = next((g for g in _CYCLES if g in gs), None)
        if "80" in gs:
            cycle_open_line, modal_motion = None, None
        if cycle:
            modal_motion, cycle_open_line = "cycle", n
        elif motion:
            modal_motion = motion
            if cycle_open_line is not None and motion in ("0", "1"):
                cycle_open_line = None
        has_axis = bool(letters & set("XYZ"))
        is_feed_move = (motion in _FEED_MOTION) or (cycle is not None) or (
            modal_motion in _FEED_MOTION and has_axis and motion is None
        )
        is_cut = is_feed_move or (modal_motion == "cycle" and has_axis)

        if has_axis and not work_offset and "28" not in gs:
            add(n, "error", "NO_WORK_OFFSET", "Axis move before any work offset (G54-G59).")
            work_offset = True
        if is_cut:
            if tool_pending or not offset_set:
                add(n, "error", "NO_TOOL_LENGTH_OFFSET", "Cutting move before G43 H.. tool length offset for the current tool.")
                offset_set = True
                tool_pending = False
            if not spindle_on:
                add(n, "error", "SPINDLE_OFF", "Cutting move while the spindle is off or not started (M03 S..).")
                spindle_on = True
            if not feed_set:
                add(n, "error", "NO_FEED", "Cutting move before any feed rate (F..).")
                feed_set = True
            if not coolant_on:
                add(n, "warning", "NO_COOLANT", "Cutting with coolant off (M08 not seen); fine only for dry cutting.")
                coolant_on = True
        if (motion == "0" or (motion is None and modal_motion == "0")) and z_vals and any(z < 0 for z in z_vals) and not ({"28"} & gs):
            add(n, "error", "RAPID_BELOW_ZERO", "Rapid (G00) move to a negative Z, which is into the stock; use a feed move.")
        if stock_thickness_mm and z_vals and is_cut:
            limit = -(stock_thickness_mm + (5.0 if cycle else 0.5)) if not inch else -((stock_thickness_mm / 25.4) + (0.2 if cycle else 0.02))
            if min(z_vals) < limit:
                add(n, "error", "TOO_DEEP", f"Z{min(z_vals)} is deeper than the stock allows (thickness {stock_thickness_mm} mm).")
        if inch and any(abs(float(v)) > 40 for w, v in words if w in "XY"):
            add(n, "warning", "INCH_LOOKS_METRIC", "G20 is set but an X/Y value is above 40; values may be in mm.")

    if cycle_open_line is not None:
        add(cycle_open_line, "warning", "CYCLE_NOT_CANCELLED", "A canned cycle was not cancelled with G80 before the program ended.")
    if not tool_loaded:
        add(code_lines[0][0], "error", "NO_TOOL", "No tool call (T.. M6) found.")
    if not re.search(r"\bG0?28\b", all_text):
        add(code_lines[-1][0], "warning", "NO_HOME", "No G28 safe return before M30.")

    errors = sum(1 for i in issues if i["severity"] == "error")
    return {
        "status": "ok",
        "passed": errors == 0,
        "errors": errors,
        "warnings": len(issues) - errors,
        "issues": issues[:40],
        "note": "Rule-based check only; it does not simulate toolpaths. Simulate before running on a machine.",
    }


NC_TOOLS = [generate_haas_nc_program, lint_nc_program]
