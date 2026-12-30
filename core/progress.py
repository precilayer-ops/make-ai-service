"""Progress events for the chat stream, in business wording (no tool names, file paths or URLs).

The stream already carries {"text": ...} chunks. Progress adds {"status": "<phrase>", "done": false}; front ends that
do not know the key ignore it. Phrases are also saved with the reply so a user can see how it was produced.
"""

from __future__ import annotations

import json

TOOL_STATUS = {
    "get_customer_order_rankings": "Checking customer orders",
    "get_spend_and_margin_report": "Working out spend and gross profit",
    "get_spend_dashboard_sections": "Working out purchase spend, conversion and timing",
    "get_milestone_summary": "Checking sales order milestones",
    "get_sales_order_status_summary": "Checking order stages and open quotations",
    "get_quotation_values": "Ranking quotations by value",
    "get_quotation_price_breakdown": "Breaking down the quotation's price",
    "get_erp_dashboard_summary": "Reading the ERP dashboard panels",
    "get_customer_invoice_status_summary": "Checking customer invoices",
    "get_zoho_invoice_sync_status": "Checking the Zoho invoice sync",
    "trace_reference": "Tracing the reference across quotes, orders, invoices, jobs and purchase orders",
    "get_purchase_order_summary": "Checking purchase orders",
    "get_supplier_bill_status_summary": "Checking supplier bills",
    "get_supplier_rfq_offer_summary": "Checking supplier RFQs and offers",
    "get_sales_analytics": "Checking sales figures",
    "get_rfq_quote_summary": "Checking quotes and RFQs",
    "get_manufacturing_master_data": "Looking up manufacturing master data",
    "get_knowledge_reference": "Looking up how the system works",
    "query_database_records": "Searching the live records",
    "aggregate_database_records": "Calculating figures from the live records",
    "estimate_cad_part_cost": "Estimating cost from the part geometry",
    "get_mes_production_and_wip_summary": "Checking shop-floor production",
    "get_downtime_report": "Checking machine downtime",
    "get_machine_utilisation_report": "Checking machine utilisation",
    "get_tooling_report": "Checking the tool library",
    "get_inspection_report": "Checking quality inspections",
    "get_raw_material_report": "Checking raw material records",
    "get_maintenance_report": "Checking preventive maintenance",
    "get_quality_period_report": "Checking quality figures for the period",
    "get_shift_roster": "Checking the shift roster",
    "get_mes_dashboard_summary": "Checking the MES dashboard figures",
    "get_dispatch_report": "Checking dispatched jobs",
    "get_on_hold_jobs": "Checking jobs on hold",
    "get_job_blockers": "Checking what is holding the job up",
    "get_order_blockers": "Checking what is holding the order up",
    "get_material_disposition_report": "Checking scrap and disposition records",
    "get_mes_gp_by_account": "Reading the MES GP by account report",
    "get_mes_actual_vs_planned": "Comparing planned and actual hours",
    "get_my_work": "Looking up your shifts and jobs",
    "get_mes_users_summary": "Checking MES users and roles",
    "get_operator_hours": "Checking operator time logs",
    "get_clocked_in_now": "Checking who is clocked in",
    "get_mes_quality_and_ncr_insights": "Checking quality and NCR records",
    "get_mes_resources_and_inventory": "Checking machines and inventory",
    "get_quoted_vs_actual_variance": "Comparing quoted and actual figures",
    "get_supplier_scorecard_and_delay_radar": "Checking supplier performance",
    "get_cam_setup_and_tooling_advice": "Working out setup and tooling",
    "search_codebase": "Reading the application screens and logic",
    "find_in_code": "Reading the application screens and logic",
    "read_code_file": "Reading the application screens and logic",
    "read_pm2_logs": "Checking the service activity",
    "generate_haas_nc_program": "Writing the NC program",
    "lint_nc_program": "Checking the NC program",
    "suggest_quotation_outcome": "Preparing the change for you to check",
    "suggest_comment": "Preparing the comment for you to check",
}
GENERIC_TOOL = "Looking up data"
START = "Understanding your question"
READING = "Reading the application screens and logic"
CORRECTING = "Correcting a figure that did not match the data"
BACKUP_MODEL = "Switching to a backup model"


def tool_status(tool_name: str) -> str:
    return TOOL_STATUS.get(tool_name, GENERIC_TOOL)


def status_sse(text: str) -> str:
    return f"data: {json.dumps({'status': text, 'done': False})}\n\n"


class StatusTracker:
    """Returns the SSE line for a status, or None when it repeats the one just shown."""

    def __init__(self) -> None:
        self._last = None

    def next(self, text: str):
        if text == self._last:
            return None
        self._last = text
        return status_sse(text)
