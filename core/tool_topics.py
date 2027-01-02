"""Offer only the lookup tools a question's subject needs.

Every tool description is sent to the model again on every round, and together they cost more than anything else in a
question. A question that names no subject we know, or asks for an overview of several, keeps the full list.
"""

import re
from typing import Any, Callable, List, Tuple

from core.intent import _is_followup

# Offered with every subject: one record by its reference, a free lookup, one job on the shop floor, the person's own work.
_ALWAYS = {
    "get_knowledge_reference", "trace_reference", "query_database_records", "aggregate_database_records",
    "get_mes_production_and_wip_summary", "get_my_work",
}
# For a question whose intent is unknown, which may be about how the apps work.
_CODE = {"find_in_code", "read_code_file", "search_codebase", "read_pm2_logs"}

_TOPICS: List[Tuple[str, set]] = [
    (r"ncrs?|capas?|non-?conform\w*|qc|quality|insp\w*|reject\w*|scrap\w*|rework\w*|remake\w*|yield|fpy|pass(ed)?|fail(ed|s)?|"
     r"defect\w*|bad|complain\w*|disposition\w*|8d|5[- ]?whys?|root causes?|first article|fai|ppap|measure\w*|dimensions?|"
     r"burrs?|oversize|undersize|deviation|returned|sen[dt] back|sampling",
     {"get_mes_quality_and_ncr_insights", "get_inspection_report", "get_quality_period_report", "get_material_disposition_report"}),
    (r"machines?|machining|downtime|break ?downs?|down|alarms?|outage|failures?|idle|oee|utili[sz]\w*|capacity|load(ed)?|busy|"
     r"spindle|haas|fanuc|vmc\S*|umc\S*|vf-?\d\S*|bandsaw|running|hours? (\w+ )?lost|time (\w+ ){0,3}los[et]|los[et] (\w+ )?(hours|time)|waiting",
     {"get_downtime_report", "get_machine_utilisation_report", "get_mes_resources_and_inventory", "get_clocked_in_now",
      "get_shift_roster", "get_maintenance_report"}),
    (r"maint\w*|pm|calibrat\w*|cmm|coolant|service|servic(ed|ing)|runout|overhaul",
     {"get_maintenance_report", "get_mes_resources_and_inventory"}),
    (r"tool\w*|end ?mills?|ball nose|drills?|boring bars?|inserts?|holders?|crib|taps?|regrind|worn|carbide",
     {"get_tooling_report", "get_mes_resources_and_inventory"}),
    (r"materials?|stock|heat (no|number|lot)\w*|lots?|batch|certificates?|mtr|bars?|plates?|coolant|alumini?um|steel|brass|inventory|"
     r"quarantined?|receipts?|(?!20\d\d\b)\d{4} ?(t\d)?",
     {"get_raw_material_report", "get_mes_resources_and_inventory", "get_manufacturing_master_data"}),
    (r"alloys?|grades?|density|finish(es)?|anodi[sz]\w*|heat treat\w*|plating|roughness|toleranc\w*|certifications?|gd&t|"
     r"true position|iso|speeds?|feeds?|rpm|spindle|masters?|lead times?|critical|ppe|g\d{1,3}|m\d{1,3}",
     {"get_manufacturing_master_data"}),
    (r"shifts?|roster|operators?|who|working|absent|unavailable|holidays?|leave|hours|clock\w*|overtime|supervisor|handover|"
     r"time ?logs?|timers?|attendance|people|staff|idle",
     {"get_shift_roster", "get_operator_hours", "get_clocked_in_now"}),
    (r"users?|roles?|log(ged)? ?in|sign(ed)? ?in|administrators?|admins?|accounts?|access|approve\w*|inactive",
     {"get_mes_users_summary"}),
    (r"jobs?|projects?|wip|production|produc(e|ed|ing)|parts?|pieces|programming|stages?|hold|held|stuck|block\w*|waiting|delay\w*|"
     r"late|overdue|attention|due|risk|ready|running|not started|status(es)?",
     {"get_mes_dashboard_summary", "get_on_hold_jobs", "get_job_blockers", "get_dispatch_report"}),
    (r"planned|estimated?|actual\w*|took|take|taken|variance|cycle times?|how long|over ?run|ran (over|under)|vs|versus|lost money|loss(es)?|compared",
     {"get_mes_actual_vs_planned", "get_quoted_vs_actual_variance", "get_mes_gp_by_account"}),
    (r"\d+[a-z]{2}(-\d+)?", {"get_order_blockers", "get_job_blockers"}),  # a reference on its own: "where is 9GN"
    (r"produc(e|ed|ing)|made|output|batch", {"get_quality_period_report", "get_dispatch_report"}),
    (r"orders?|sos?|cedd|late|overdue|due|milestones?|deliver\w*|deliverables?|ship\w*|dispatch\w*|block\w*|delay\w*|lead times?|hold|cancel\w*|risk",
     {"get_sales_order_status_summary", "get_erp_dashboard_summary", "get_milestone_summary", "get_order_blockers"}),
    (r"dispatch\w*|ship\w*|deliver\w*|transit|tracking|carrier|courier", {"get_dispatch_report", "get_customer_invoice_status_summary"}),
    (r"quot\w*|rfqs?|win|won|lost|conver\w*|enquir\w*|inquir\w*|pric\w*|costs?|expensive|charged?|margins?|target costs?|sales owners?|overall value",
     {"get_quotation_values", "get_sales_order_status_summary", "get_rfq_quote_summary", "get_quotation_price_breakdown",
      "get_spend_dashboard_sections"}),
    (r"invoic\w*|outstanding|unpaid|paid|pay(s|ing|ments?)?|receivables?|zoho|owes?|owed|collections?|money|cash|dues",
     {"get_customer_invoice_status_summary", "get_zoho_invoice_sync_status", "get_supplier_bill_status_summary",
      "get_spend_dashboard_sections"}),
    (r"suppliers?|vendors?|pos?|purchas\w*|bills?|rfqs?|offers?|external(ly)?|outside|buy|bought|subcontract\w*|anodi[sz]\w*|plating",
     {"get_purchase_order_summary", "get_supplier_bill_status_summary", "get_supplier_rfq_offer_summary",
      "get_supplier_scorecard_and_delay_radar", "get_spend_dashboard_sections"}),
    (r"sales|sell\w*|sold|buys?|bought|revenue|turnover|spen[dt]\w*|costs?|customers?|buyers?|clients?|profit\w*|margins?|gp|values?|worth|biggest|confirmed|business",
     {"get_sales_analytics", "get_spend_and_margin_report", "get_customer_order_rankings", "get_spend_dashboard_sections",
      "get_mes_gp_by_account", "get_quotation_values", "get_sales_order_status_summary"}),
    (r"cam|set ?ups?|fixtur\w*|5-axis|workholding|dfm|thin wall|pockets?|holes?|how long|\d+ ?mm|nc|g-?code|program\w*|rpm|speeds?|feeds?|slotting|mcs",
     {"get_cam_setup_and_tooling_advice", "estimate_cad_part_cost", "get_manufacturing_master_data",
      "generate_haas_nc_program", "lint_nc_program", "get_mes_resources_and_inventory"}),
]
_COMPILED = [(re.compile(rf"\b({words})\b", re.IGNORECASE), names) for words, names in _TOPICS]
# Words too general to say what a question is about: they add tools to a subject, but never narrow the list by themselves.
_VAGUE = re.compile(
    r"\b(who|working|people|status(es)?|ready|due|late|overdue|risk|attention|waiting|running|down|hold|held|stuck|block\w*|delay\w*|"
    r"made|take|taken|took|actual\w*|compared|vs|versus|how long|returned|pass(ed)?|fail(ed|s)?|critical|failures?|idle|"
    r"busy|values?|worth|biggest|business|costs?|service|access|outside|cancel\w*)\b", re.IGNORECASE)
# An overview draws on many subjects, whichever one it names.
_OVERVIEW = re.compile(r"\b(summar\w*|overview|handover|review meeting|compare|everything|cost of poor quality)\b", re.IGNORECASE)


def show_more_tools() -> str:
    """None of the other tools offered here fits the question? Call this: every remaining tool is then offered. Always call it before saying that something cannot be looked up."""
    return "The remaining tools are now offered. Call the one that fits the question."


def topic_tools(text: str) -> set:
    """Names of the tools for the subjects the text names; empty when it names none, or asks for an overview."""
    clear_text = _VAGUE.sub(" ", text)
    if _OVERVIEW.search(text) or not any(pattern.search(clear_text) for pattern, _ in _COMPILED):
        return set()
    return set().union(*(names for pattern, names in _COMPILED if pattern.search(text)))


def narrow_to_topics(tools: List[Callable[..., Any]], intent: str, text: str, earlier_user_texts: List[str],
                     page_note: str = "") -> List[Callable[..., Any]]:
    """The tools for the subject of this message. A short follow-up ("give list", "who owns them") also counts the
    subjects of the last few questions. Tools the open page's note tells the model to call are always kept. A shortened
    list ends with show_more_tools, after which the router offers the full one."""
    if intent not in ("data", "draft", "unknown"):
        return tools  # already a short list
    if _is_followup(text):
        text = " ".join([*earlier_user_texts[-3:], text])
    found = topic_tools(text)
    if not found:
        return tools
    keep = found | _ALWAYS | (_CODE if intent == "unknown" else set())
    return [*(t for t in tools if t.__name__ in keep or t.__name__ in page_note), show_more_tools]
