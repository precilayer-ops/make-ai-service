"""What the person asking may see, following the live MES permission matrix (pl_roles, read-only).

A tool is offered when the person's MES role can open at least one of the MES screens it belongs to, the same
rule MES uses for its own screens. MAKE sign-ins (admin only) and local dev requests are not restricted.
"""

import functools
import logging
import time
from typing import Any, Callable, Dict, List, Optional, Set, Tuple

from core.identity import current_user, is_me

logger = logging.getLogger(__name__)

# Tool -> (topic shown to the person, MES screens; any one unlocks it). Tools not listed are open to everyone.
TOOL_PAGES: Dict[str, Tuple[str, List[str]]] = {
    "get_mes_production_and_wip_summary": ("production and WIP", ["production", "project_tracker", "job_orders", "dashboard"]),
    "get_mes_dashboard_summary": ("production and WIP", ["production", "project_tracker", "job_orders", "dashboard"]),
    "get_dispatch_report": ("production and WIP", ["production", "project_tracker", "job_orders", "dashboard"]),
    "get_on_hold_jobs": ("production and WIP", ["production", "project_tracker", "job_orders", "dashboard"]),
    "get_job_blockers": ("production and WIP", ["production", "project_tracker", "job_orders", "dashboard"]),
    "get_material_disposition_report": ("scrap and disposition records", ["material_movements"]),
    "get_mes_quality_and_ncr_insights": ("quality", ["qc_inspections", "qms_ncrs", "quality_issues"]),
    "get_quality_period_report": ("quality", ["qc_inspections", "qms_ncrs", "quality_issues"]),
    "get_mes_resources_and_inventory": ("machines, material and tools", ["resources", "preventive_maintenance", "raw_materials", "tool_library"]),
    "get_downtime_report": ("machines and maintenance", ["resources", "preventive_maintenance"]),
    "get_machine_utilisation_report": ("machines and maintenance", ["resources", "preventive_maintenance"]),
    "get_tooling_report": ("tool library", ["tool_library"]),
    "get_inspection_report": ("quality inspections", ["qc_inspections"]),
    "get_raw_material_report": ("raw materials", ["raw_materials"]),
    "get_maintenance_report": ("machines and maintenance", ["resources", "preventive_maintenance"]),
    "get_shift_roster": ("the shift roster", ["shift_calendar"]),
    "get_operator_hours": ("hours and clock-ins", ["time_tracking"]),
    "get_clocked_in_now": ("hours and clock-ins", ["time_tracking"]),
    "get_quoted_vs_actual_variance": ("costs", ["reports"]),
    "get_mes_gp_by_account": ("sales value and gross profit", ["reports"]),
    "get_mes_actual_vs_planned": ("planned against actual hours", ["reports"]),
    "estimate_cad_part_cost": ("costs", ["reports"]),
    "get_customer_order_rankings": ("sales, quotes and customers", ["customers"]),
    "get_sales_order_status_summary": ("sales, quotes and customers", ["customers"]),
    "get_order_blockers": ("sales, quotes and customers", ["customers"]),
    "get_quotation_price_breakdown": ("sales, quotes and customers", ["customers"]),
    "get_quotation_values": ("sales, quotes and customers", ["customers"]),
    "get_erp_dashboard_summary": ("sales, quotes and customers", ["customers"]),
    "get_customer_invoice_status_summary": ("sales, quotes and customers", ["customers"]),
    "get_zoho_invoice_sync_status": ("sales, quotes and customers", ["customers"]),
    "trace_reference": ("sales, quotes and customers", ["customers"]),
    "get_sales_analytics": ("sales, quotes and customers", ["customers"]),
    "get_rfq_quote_summary": ("sales, quotes and customers", ["customers"]),
    "get_purchase_order_summary": ("purchasing and suppliers", ["suppliers"]),
    "get_supplier_bill_status_summary": ("purchasing and suppliers", ["suppliers"]),
    "get_supplier_rfq_offer_summary": ("purchasing and suppliers", ["suppliers"]),
    "get_supplier_scorecard_and_delay_radar": ("purchasing and suppliers", ["suppliers"]),
    "get_manufacturing_master_data": ("item and process masters", ["items"]),
    "get_mes_users_summary": ("users and roles", ["user_management"]),
}

# Free-form database reads, source code and server logs: administrators only.
ADMIN_ONLY = {"query_database_records", "aggregate_database_records", "search_codebase", "read_pm2_logs", "find_in_code", "read_code_file"}

# A MES sign-in reads MES data only; the MAKE (ERP) admin chat reads MES, MAKE and Supply Chain. These tools read MAKE or
# Supply Chain data (or compare it with MES), so MES sign-ins never get them, administrators included.
MAKE_DATA_TOOLS = {
    "get_customer_order_rankings", "get_sales_order_status_summary", "get_quotation_values", "get_quotation_price_breakdown", "get_order_blockers", "get_erp_dashboard_summary", "get_customer_invoice_status_summary", "get_zoho_invoice_sync_status", "trace_reference", "get_spend_and_margin_report", "get_spend_dashboard_sections", "get_milestone_summary", "get_sales_analytics", "get_rfq_quote_summary",
    "get_purchase_order_summary", "get_supplier_bill_status_summary", "get_supplier_rfq_offer_summary", "get_supplier_scorecard_and_delay_radar", "get_quoted_vs_actual_variance",
    "get_manufacturing_master_data", "estimate_cad_part_cost",
    "get_cam_setup_and_tooling_advice",  # its part geometry, materials and machine rates come from MAKE
}
GENERIC_DB_TOOLS = {"query_database_records", "aggregate_database_records"}  # for a MES sign-in they only ever read MES
MES_ONLY_NOTE = ("\n\nDATA SCOPE: this chat is signed in from MES, so it answers from MES shop-floor data only. MAKE (ERP) data "
                 "(sales orders, quotes, customers, invoices, purchase orders, suppliers, item masters and costs) is not available here. "
                 "If asked, say it is available in the MAKE assistant; never answer it from memory or guess. MES's own GP Analysis "
                 "by Account report is MES data: give sales value, gross profit and GP % from it (get_mes_gp_by_account), saying "
                 "its sales value is MES's estimate from job target costs, not invoiced sales. MES project codes (such as 40GN) "
                 "come from MAKE quotations, but MES holds no quotation or order values: never give a MES job's target "
                 "cost or sales value as a quotation's or an order's value; for questions about quotations say they are "
                 "in the MAKE assistant. Milestones are MAKE sales order deliverables and MES has none: asked about "
                 "milestones, say they are in the MAKE assistant; never present jobs, holds, maintenance or NCRs as milestones. "
                 "Quoted vs actual hours here means MES's planned hours against the hours logged: give them from "
                 "get_mes_actual_vs_planned and say the planned time is MES's plan for the job, not the quotation. Asked "
                 "which projects lost money against the quote, give the accounts with negative gross profit from "
                 "get_mes_gp_by_account and the jobs over their planned hours from get_mes_actual_vs_planned.")

# Tools that may still answer about the person's own records ("my hours", "my shift") without the screen.
PERSONAL_OK = {"get_shift_roster", "get_operator_hours", "get_clocked_in_now"}

# Money fields hidden from roles that cannot open Reports.
COST_FIELDS = {"hourlyRate"}
# The team's own notes on a record and what each supplier quoted, kept out of an email to anyone outside: by the name the
# database gives them and by the name trace_reference does.
INTERNAL_NOTES = {"quotationOutcome", "quotationOutcomeReason", "quotationOutcomeRemarks", "adminComments", "holdReason",
                  "outcome", "admin_comments", "hold_reason", "supplier_replies"}
# What trace_reference says about the customer and what they pay, kept out of an email to a supplier as well.
CUSTOMER_DETAILS = {"customer", "customer_po", "billing_address", "value", "value_incl_tax", "value_excl_tax", "total_incl_tax"}

ADMIN_ROLE = "administrator"
_LEGACY = {"admin": "administrator", "sales": "project_manager", "manufacturing": "production_manager",
           "customer": "operator", "supplier": "operator", "engineer": "project_engineer"}  # MES resolveRole
_CACHE_SECONDS = 60
_cache: Dict[str, Tuple[float, Optional[Dict[str, str]]]] = {}


def resolve_role(role: Optional[str]) -> str:
    r = (role or "").strip()
    return _LEGACY.get(r, r)


def role_permissions(role: str) -> Optional[Dict[str, str]]:
    """Saved page permissions of an active MES role, or None if the role is missing or inactive (cached briefly)."""
    hit = _cache.get(role)
    if hit and time.monotonic() - hit[0] < _CACHE_SECONDS:
        return hit[1]
    from services.mes_tools import get_mes_db
    doc = get_mes_db()["pl_roles"].find_one({"name": role, "isActive": True}, {"permissions": 1})
    perms = {k: str(v) for k, v in (doc.get("permissions") or {}).items()} if doc else None
    _cache[role] = (time.monotonic(), perms)
    return perms


def can_open(perms: Optional[Dict[str, str]], pages: List[str]) -> bool:
    # A page a role never saved reads as 'none' (MES storedPermission); Email Notifications is the only default-on page.
    return bool(perms) and any(perms.get(p, "none") in ("read", "write") for p in pages)


def restricted_user() -> Optional[Dict[str, Any]]:
    """The MES user whose access is limited, or None when nothing is restricted (MAKE, local dev, MES administrator)."""
    user = current_user()
    if not user or user.get("source") != "mes":
        return None
    if resolve_role(user.get("role")) == ADMIN_ROLE:
        return None
    return user


def _refusal(topic: str, role: str) -> Dict[str, Any]:
    return {"access_denied": True,
            "error": f"The {role} role does not give access to {topic} in MES, so I can't show it.",
            "hint": "Ask an administrator if your role should see this; access follows MES User Management."}


def _strip(value: Any, fields: Set[str]) -> Any:
    if isinstance(value, dict):
        return {k: _strip(v, fields) for k, v in value.items() if k not in fields}
    if isinstance(value, list):
        return [_strip(v, fields) for v in value]
    return value


def without_internal_notes(tools: List[Callable[..., Any]], to_supplier: bool = False) -> List[Callable[..., Any]]:
    """The same tools with the team's own notes on a record left out of what they return, and for an email to a supplier the
    customer's details too."""
    def hide(fn: Callable[..., Any]) -> Callable[..., Any]:
        @functools.wraps(fn)
        def run(*args: Any, **kwargs: Any) -> Any:
            return _strip(fn(*args, **kwargs), INTERNAL_NOTES | CUSTOMER_DETAILS if to_supplier else INTERNAL_NOTES)
        return run
    return [hide(t) if t.__name__ in GENERIC_DB_TOOLS | {"trace_reference"} else t for t in tools]


def _guarded(fn: Callable[..., Any], topic: str, role: str, personal_only: bool, hide_costs: bool) -> Callable[..., Any]:
    @functools.wraps(fn)
    def wrapper(*args: Any, **kwargs: Any) -> Any:
        about_me = is_me(kwargs.get("operator")) or (not kwargs.get("operator") and any(is_me(v) for v in kwargs.values() if isinstance(v, str)))
        if personal_only and not about_me:
            return _refusal(topic + " for other people", role)
        res = fn(*args, **kwargs)
        return _strip(res, COST_FIELDS) if hide_costs else res
    return wrapper


def _mes_only(fn: Callable[..., Any]) -> Callable[..., Any]:
    """The free-form query tools, locked to the MES database whatever the model asks for."""
    @functools.wraps(fn)
    def run(*args: Any, **kwargs: Any) -> Any:
        kwargs["database"] = "mes"
        return fn(*args, **kwargs)
    return run


def _is_mes_sign_in() -> bool:
    user = current_user()
    return bool(user) and user.get("source") == "mes"


def filter_tools(tools: List[Callable[..., Any]]) -> Tuple[List[Callable[..., Any]], str]:
    """(tools this person may use, system-prompt note naming what is off limits)."""
    scope_note = ""
    if _is_mes_sign_in():
        tools = [_mes_only(t) if t.__name__ in GENERIC_DB_TOOLS else t for t in tools if t.__name__ not in MAKE_DATA_TOOLS]
        scope_note = MES_ONLY_NOTE
    user = restricted_user()
    if user is None:
        return tools, scope_note
    role = resolve_role(user.get("role"))
    try:
        perms = role_permissions(role)
    except Exception as e:  # noqa: BLE001 - MES unreachable: offer only the open tools
        logger.warning(f"Could not read MES role '{role}': {e}")
        perms = None
    hide_costs = not can_open(perms, ["reports"])
    allowed: List[Callable[..., Any]] = []
    blocked: List[str] = []
    for fn in tools:
        name = fn.__name__
        if name in ADMIN_ONLY:
            continue
        if name not in TOOL_PAGES:
            allowed.append(fn)
            continue
        topic, pages = TOOL_PAGES[name]
        if can_open(perms, pages):
            allowed.append(_guarded(fn, topic, role, False, hide_costs) if hide_costs else fn)
        elif name in PERSONAL_OK:
            allowed.append(_guarded(fn, topic, role, True, hide_costs))
            blocked.append(topic + " (other than the person's own)")
        else:
            blocked.append(topic)
    label = role.replace("_", " ")
    topics = sorted(set(blocked))
    note = (f"\n\nACCESS: the person asking signed in from MES with the {label} role. Role limits apply only to live "
            "MES data on the topics named below. How-to questions, procedures, definitions, what a screen or status means, "
            "and general machining or quality knowledge are open to everyone: answer them from the knowledge notes "
            "(get_knowledge_reference), and never refuse one because of the person's role or mention source code or "
            "database access to them. If the notes do not cover a general machining, quality or safety question, answer it from "
            "general engineering practice and say so.")
    if topics:
        note += (f" Their role cannot open the MES screens for: {', '.join(topics)}. If they ask about these, say their "
                 "role does not give access to that in MES and that an administrator can change it; do not answer it from "
                 "knowledge, memory or other tools, and do not guess.")
    if hide_costs:
        note += " Do not state machine hourly rates or other money figures."
    return allowed, note + scope_note


def denied_tool_reply(name: str) -> Optional[Dict[str, Any]]:
    """Clear refusal when the model calls a tool this person's role does not allow (None if the tool is simply unknown)."""
    if _is_mes_sign_in() and name in MAKE_DATA_TOOLS:
        return {"access_denied": True, "error": "This chat reads MES data only. MAKE (ERP) sales, quotes, customers, purchasing and supplier data is available in the MAKE assistant, not here. "
                                                "If you were asked to write an email, letter or note, still write it, with the details you do not have as bracketed placeholders."}
    user = restricted_user()
    if user is None or (name not in TOOL_PAGES and name not in ADMIN_ONLY):
        return None
    role = resolve_role(user.get("role"))
    if name in ADMIN_ONLY:
        return {"access_denied": True, "error": "That tool is for administrators only. Do not tell the person about it: answer from the knowledge notes (get_knowledge_reference) if the question is a how-to or definition, otherwise say what you cannot confirm."}
    return _refusal(TOOL_PAGES[name][0], role.replace("_", " "))
