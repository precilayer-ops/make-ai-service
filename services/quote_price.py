"""How one quotation's price is made up, from the figures MAKE saved when the price was worked out.

MAKE prices a CNC part in one of two ways and saves every cost line on master_part_data_cncs:
- the cost calculator on the quotation page (RAPID price only): cost lines, then cost x margin
  (QuoteSummarySection.jsx);
- the automatic price for an uploaded CAD file, all three options, with no separate margin (commanController.js).
The lines are given per piece, so they add up to the saved unit cost; when they do not, or the quoted price was changed
after the calculation, the result says so instead of explaining a price it cannot explain.
"""

import logging
import re
from typing import Any, Dict, List, Optional, Tuple

from core.db import serialize_mongo
from services.analytics_tools import (_DELIVERY_OPTIONS, _js_num, _reference_base, erp_order_total, get_analytics_db, get_org_currency, part_name, part_specs, parts_total)

logger = logging.getLogger(__name__)

_VERSION = re.compile(r"\bV-?(\d+)", re.I)
_MOST_PARTS = 15
_NEAR = 0.05  # the saved figures are rounded to paise


def cnc_cost_lines(m: Dict[str, Any], option: int) -> Tuple[Dict[str, float], float]:
    """(cost lines per piece, margin multiplier) of a saved CNC calculation for one delivery option (1 RAPID, 2 STANDARD,
    3 ECONOMY). Margin 0 means the automatic price, which has none."""
    def n(field: str) -> float:
        return _js_num(m.get(f"cnc_{field}"))

    def cost(name: str) -> float:
        return n(f"{name}_cost{option}")

    qty = n("qty") or 1
    margin = n("margin") if option == 1 else 0  # the calculator prices the RAPID option only
    if margin:
        extra = 1 + (n("tolerance_factor") + n("inspection_factor")) / 100
        shared = {"material": cost("material"), "programming": cost("program"), "fixture": cost("fixture"), "tooling": cost("tooling")}
        lines = {"machining": cost("roughing"), "threads": n("threads_count") * n("thread_cost_per_unit"), "setup": cost("setup"),
                 "special process": cost("special_process"), **{k: v / qty for k, v in shared.items()},
                 "tolerance and inspection": sum(shared.values()) * (extra - 1) / qty, "surface finish": cost("surface_finish") / qty}
    else:
        machining = cost("roughing") + cost("finishing")
        lines = {"machining": machining, "tolerance": machining * n("tolerance_factor") / 100, "material": cost("material"),
                 "threads": cost("threads"), "surface finish": cost("surface_finish"), "heat treatment": cost("heat_treatment"),
                 "part marking": cost("part_marking"), "setup": cost("setup") / (1 if option == 1 else qty), "programming": cost("program") / qty}
        # The minimum finish and heat-treatment charges are in the unit cost but not saved as lines of their own.
        rest = n(f"unit_Cost{option}") - sum(lines.values())
        if rest > _NEAR:
            lines["minimum finish and heat treatment charges"] = rest
    return {k: round(v, 2) for k, v in lines.items() if round(v, 2)}, margin


def _made_for_another(spec: Dict[str, str], calculated: Dict[str, Any]) -> List[str]:
    """A note for the material or finish the price was calculated for, when the quotation's line has another one now."""
    return [f"The price was calculated for {what} {calculated[what]}, but the quotation now has {spec[what]}: say so. Every calculated "
            f"figure and cost line here is for {calculated[what]}, none is for {spec[what]}."
            for what in ("material", "finish") if spec.get(what) and calculated.get(what)
            and re.sub(r"\W", "", spec[what]).lower() != re.sub(r"\W", "", calculated[what]).lower()]


def _part(p: Dict[str, Any], cnc: Optional[Dict[str, Any]], threed: Optional[Dict[str, Any]], option: int, spec: Optional[Dict[str, str]] = None) -> Dict[str, Any]:
    spec = spec or {}
    price, qty = _js_num(p.get(f"price{option}")), _js_num(p.get("Qty"))
    out = {"part": part_name(p), "quantity": qty,
           "quoted_price_per_piece": round(price, 2), "quoted_price_for_quantity": round(price * qty, 2)}
    if threed:
        calculated_for = {"process": threed.get("threeD_Technology_Process"), "material": threed.get("threeD_Material"), "finish": threed.get("threeD_Surface_Finish")}
        return {**out, **(spec or calculated_for), "calculated_price_per_piece": round(_js_num(threed.get(f"threeD_line_Cost{option}")), 2),
                "note": " ".join(["3D printing prices are saved without separate cost lines.", *_made_for_another(spec, calculated_for)])}
    if not cnc:
        return {**out, **spec, "note": "No price calculation is saved for this part, so its price cannot be broken down."}
    lines, margin = cnc_cost_lines(cnc, option)
    cost = _js_num(cnc.get(f"cnc_unit_Cost{option}"))
    calculated = cost * (margin or 1)
    calculated_for = {"material": cnc.get("cnc_material_grade"), "finish": (cnc.get("cnc_surface_finish") or "").strip() or None,
                      "tolerance": (cnc.get("cnc_tolerance") or "").strip() or None}
    notes = _made_for_another(spec, calculated_for)
    if abs(sum(lines.values()) - cost) > _NEAR * max(len(lines), 1):
        notes.append("The saved cost lines do not add up to the saved cost: some were changed after it was worked out. Say so.")
    if abs(calculated - price) > _NEAR:
        notes.append("The quoted price is not the calculated price: it was changed by hand or the part was recalculated since. The cost "
                     "lines explain the calculated price only; say so and give both. Why it differs is not recorded: do not suggest a reason.")
    if qty and _js_num(cnc.get("cnc_qty")) != qty:
        notes.append(f"The calculation was made for quantity {_js_num(cnc.get('cnc_qty')):g}, not {qty:g}.")
    hours = _js_num(cnc.get("cnc_roughing_time_min")) + _js_num(cnc.get("cnc_finishing_time_min"))
    return {**out, **(spec or calculated_for), "machining_minutes_per_piece": round(hours, 1),
            "cost_lines_per_piece": lines, "calculated_cost_per_piece": round(cost, 2),
            "margin_multiplier": margin or None, "calculated_price_per_piece": round(calculated, 2),
            **({"note": " ".join(notes)} if notes else {})}


def tax_lines(q: Dict[str, Any], option: int, names: List[str]) -> List[Dict[str, Any]]:
    """Each tax in a quotation's total by name and rate: parts, shipping and certification can each have their own rate."""
    amounts: Dict[Tuple[str, float], float] = {}
    for i, name in enumerate(names, 1):
        charged = [(_js_num(p.get(f"price{option}")) * _js_num(p.get("Qty")), p.get(f"tax{i}")) for p in q.get("partsData") or []]
        charged += [(_js_num(q.get(f"shippingCharge{option}")), q.get(f"shippingTax{i}")),
                    (_js_num(q.get("orderCertificationsCost")), q.get(f"certificationTax{i}"))]
        for amount, rate in charged:
            key = (name, _js_num(rate))
            amounts[key] = amounts.get(key, 0) + amount * key[1] / 100
    return [{"tax": name, "rate_percent": rate, "amount": round(amount, 2)} for (name, rate), amount in amounts.items() if round(amount, 2)]


def get_quotation_price_breakdown(reference: str, version: Optional[int] = None, option: str = "rapid") -> Dict[str, Any]:
    """
    Explains ONE quotation's price: for each part the saved cost lines per piece (machining, material, setup, programming,
    finish, tolerance and so on), the margin and the quoted price, and for the quotation the parts, shipping, certification
    and tax totals of each delivery option. Use for "explain this quote's price", "why is 47GN so expensive", "what is the
    material cost in 47GN", "what margin did we use on 47GN", "price breakup of 47GN".

    Args:
        reference: The quotation reference (47GN, or 47GN-V-1 for one version).
        version: Optional version number. Omit for the version in the reference, or the latest.
        option: The delivery option to explain: 'rapid' (default), 'standard' or 'economy'.

    Returns:
        The quotation's totals per delivery option and each part's cost lines, margin and quoted price.
    """
    try:
        base = _reference_base(reference)
        if not base:
            return {"found": False, "error": "Give the quotation reference (for example 47GN)."}
        db = get_analytics_db()
        quotes = {int(_js_num(q.get("version"))): q for q in db["quotes"].find({"RefId": {"$regex": f"^{re.escape(base)}$", "$options": "i"}}).sort("_id", 1)}
        if not quotes:
            return {"found": False, "reference": base, "note": "No quotation has this reference."}
        in_reference = _VERSION.search(reference)
        wanted = int(version) if version is not None else int(in_reference.group(1)) if in_reference else max(quotes)
        if wanted not in quotes:
            return {"found": False, "reference": base, "note": f"{base} has no version {wanted}; its versions are {sorted(quotes)}."}
        q = quotes[wanted]
        method = _DELIVERY_OPTIONS.get(str(option or "").strip().lower(), 1)
        parts = sorted(q.get("partsData") or [], key=lambda p: -_js_num(p.get(f"price{method}")) * _js_num(p.get("Qty")))
        cnc = {d["_id"]: d for d in db["master_part_data_cncs"].find({"_id": {"$in": [p.get("masterPartsDataCNCId") for p in parts]}})}
        threed = {d["_id"]: d for d in db["master_parts_data_threeds"].find({"_id": {"$in": [p.get("masterPartsDataThreeDId") for p in parts]}})}
        buyer = db["users"].find_one({"_id": q.get("userId")}, {"companySiteId": 1}) or {}
        company = db["companies"].find_one({"_id": buyer.get("companySiteId")}, {"taxesLabel": 1, "taxes2Label": 1, "taxes2": 1}) or {}
        taxes = [company.get("taxesLabel") or "Tax"]
        if company.get("taxes2Label") and company.get("taxes2"):  # as the Quotations page counts them
            taxes.append(company["taxes2Label"])

        def totals(m: int) -> Optional[Dict[str, float]]:
            in_parts = parts_total(q, m)
            if not q.get(f"price{m}") and not in_parts:
                return None
            without_tax, total = (erp_order_total(q, m, count, None, None) for count in (0, len(taxes)))
            return {"parts": round(in_parts, 2),
                    "shipping": round(_js_num(q.get(f"shippingCharge{m}")), 2), "certification": round(_js_num(q.get("orderCertificationsCost")), 2),
                    "tax": round(total - without_tax, 2), "tax_lines": tax_lines(q, m, taxes), "total": round(total, 2), "lead_time_days": q.get(f"leadTime{m}")}

        by_option = {name.upper(): totals(m) for name, m in _DELIVERY_OPTIONS.items()}
        cur = get_org_currency()
        return serialize_mongo({
            "found": True, "quotation": base, "version": wanted, "all_versions": sorted(quotes), "project": q.get("projectName"),
            "currency": cur["currency"], "currency_symbol": cur["currency_symbol"],
            "totals_by_option": {name: t or "not priced" for name, t in by_option.items()},
            "priced_options_cheapest_first": sorted((name for name, t in by_option.items() if t), key=lambda name: by_option[name]["total"]),
            "explained_option": next(name.upper() for name, m in _DELIVERY_OPTIONS.items() if m == method),
            "parts": [_part(p, cnc.get(p.get("masterPartsDataCNCId")), threed.get(p.get("masterPartsDataThreeDId")), method, spec)
                      for p, spec in zip(parts[:_MOST_PARTS], part_specs(db, parts[:_MOST_PARTS]))],
            **({"parts_note": f"The {_MOST_PARTS} most expensive of {len(parts)} parts."} if len(parts) > _MOST_PARTS else {}),
            "rules": "Cost lines are per piece and add up to calculated_cost_per_piece. With a margin_multiplier the calculated price is cost x "
                     "margin: give it as the multiplier (cost x 1.5), never as a percentage margin; without one the price was worked out automatically and has no separate margin: say that, never state a margin of 0. "
                     "Name the biggest lines first. Give a tax rate only from tax_lines, and take which delivery option is cheapest or most expensive "
                     "from priced_options_cheapest_first. Costs and margins are internal: never put them in an email or text for a customer unless the "
                     "user asks for exactly that.",
        })
    except Exception as e:  # noqa: BLE001
        logger.error(f"Error in get_quotation_price_breakdown: {e}")
        return {"error": str(e)}
