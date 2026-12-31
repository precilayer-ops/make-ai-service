"""What the person has open in the app behind the chat, so "why is this delayed?" needs no record name.

The shared widget sends only the address of the page it sits on (window.location.pathname). The record is looked up here,
under the same access rule as the tool that reads that kind of record, so an address the browser made up shows nothing the
person could not already ask for. The routes are those of the MAKE admin side and MES; a page not listed adds nothing.
"""

import json
import logging
import re
from datetime import datetime
from typing import Any, Callable, Dict, List, NamedTuple, Optional, Tuple

from bson import ObjectId

from core.access import filter_tools
from services.analytics_tools import (classify_invoices, classify_supplier_bills, get_analytics_db, get_customer_invoice_status_summary,
                                      get_job_blockers, get_order_blockers,
                                      get_purchase_order_summary, get_quotation_price_breakdown, get_sc_analytics_db, get_supplier_bill_status_summary, trace_reference)
from services.mes_tools import get_mes_db, get_mes_production_and_wip_summary, get_mes_quality_and_ncr_insights
from services.shopfloor_reports import disposition_label, get_inspection_report, get_material_disposition_report

logger = logging.getLogger(__name__)


class OpenPage(NamedTuple):
    label: Optional[str] = None  # the open record's number, shown on the chat's chip; None on a list page
    prompts: Tuple[str, ...] = ()  # suggested questions; empty keeps the app's own
    note: str = ""  # added to the end of the latest message


def _day(d: Any) -> Optional[str]:
    return d.date().isoformat() if isinstance(d, datetime) else None


def _cards(cards: Dict[str, List[Any]]) -> List[str]:
    return [name for name, rows in cards.items() if rows and name != "all"]


# Each reader returns (the record's number, the reference its lookup tool finds it by, facts for the note), or None.
_Record = Optional[Tuple[Optional[str], Optional[str], Dict[str, Any]]]


def _customer(user_id: Any) -> Optional[str]:
    make = get_analytics_db()
    u = make["users"].find_one({"_id": user_id}, {"firstName": 1, "lastName": 1, "companySiteId": 1}) or {}
    company = make["companies"].find_one({"_id": u.get("companySiteId")}, {"companyName": 1}) or {}
    name = " ".join(filter(None, (u.get("firstName"), u.get("lastName"))))
    return ", ".join(filter(None, (name, company.get("companyName")))) or None


def _quotation(oid: ObjectId) -> _Record:
    q = get_analytics_db()["quotes"].find_one({"_id": oid}, {"RefId": 1, "version": 1, "projectName": 1, "userId": 1})
    if not q or not q.get("RefId"):
        return None
    number = f"{q['RefId']}-V-{q.get('version') or 0}"
    return number, number, {"project": q.get("projectName"), "customer": _customer(q.get("userId"))}


def _sales_order(oid: ObjectId) -> _Record:
    o = get_analytics_db()["checkouts"].find_one({"_id": oid}, {"RefId": 1, "purchaseOrderNumber": 1, "userId": 1})
    return o and (o.get("RefId"), o.get("RefId"), {"customer": _customer(o.get("userId")), "customer_po": o.get("purchaseOrderNumber")})


def _invoice(oid: ObjectId) -> _Record:
    make = get_analytics_db()
    i = make["invoices"].find_one({"_id": oid}, {
        "invoiceNumber": 1, "status": 1, "isShippingEmailSent": 1, "isSent": 1, "isPaid": 1, "invoiceTotalAmount": 1, "dueDate": 1, "salesOrderId": 1})
    if not i:
        return None
    order = make["checkouts"].find_one({"_id": i.get("salesOrderId")}, {"userId": 1}) or {}
    return i.get("invoiceNumber"), i.get("invoiceNumber"), {
        "customer": _customer(order.get("userId")), "on_page_cards": _cards(classify_invoices([i])), "paid": bool(i.get("isPaid")), "due": _day(i.get("dueDate")),
        "total_incl_tax": i.get("invoiceTotalAmount")}


def _supplier(sc: Any, supplier_id: Any) -> Optional[str]:
    return (sc["suppliercompanies"].find_one({"_id": supplier_id}, {"companyName": 1}) or {}).get("companyName")


def _purchase_order(oid: ObjectId) -> _Record:
    sc = get_sc_analytics_db()
    p = sc["purchaseorders"].find_one({"_id": oid}, {"pORefId": 1, "status": 1, "totalAmount": 1, "supplierId": 1})
    return p and (p.get("pORefId"), p.get("pORefId"), {
        "supplier": _supplier(sc, p.get("supplierId")), "status": p.get("status"), "amount": p.get("totalAmount")})


def _supplier_bill(oid: ObjectId) -> _Record:
    sc = get_sc_analytics_db()
    b = sc["bills"].find_one({"_id": oid}, {"supplierBillNumber": 1, "billNumber": 1, "status": 1, "billTotalAmount": 1, "dueDate": 1,
                                           "supplierId": 1, "purchaseOrderId": 1})
    if not b:
        return None
    po = (sc["purchaseorders"].find_one({"_id": b.get("purchaseOrderId")}, {"pORefId": 1}) or {}).get("pORefId")
    return b.get("supplierBillNumber") or b.get("billNumber"), po, {
        "supplier": _supplier(sc, b.get("supplierId")), "purchase_order": po, "on_page_cards": _cards(classify_supplier_bills([b])),
        "due": _day(b.get("dueDate")), "total": b.get("billTotalAmount")}


def _rfq(oid: ObjectId) -> _Record:
    r = get_sc_analytics_db()["rfqoffers"].find_one({"_id": oid}, {"quotationRefId": 1, "rfqOfferStatus": 1, "projectName": 1})
    return r and (r.get("quotationRefId"), r.get("quotationRefId"), {"status": r.get("rfqOfferStatus"), "project": r.get("projectName")})


def _job(oid: ObjectId) -> _Record:
    j = get_mes_db()["pl_projects"].find_one({"_id": oid}, {"projectId": 1, "partName": 1, "status": 1, "totalQty": 1, "dueDate": 1})
    return j and (j.get("projectId"), j.get("projectId"), {
        "part": j.get("partName"), "status": j.get("status"), "quantity": j.get("totalQty"), "due": _day(j.get("dueDate"))})


def _ncr(oid: ObjectId) -> _Record:
    n = get_mes_db()["pl_ncrs"].find_one({"_id": oid}, {
        "ncrNumber": 1, "status": 1, "severity": 1, "defect": 1, "externalJobRef": 1, "extPartName": 1, "quantityAffected": 1, "reportedDate": 1})
    return n and (n.get("ncrNumber"), n.get("ncrNumber"), {
        "status": n.get("status"), "severity": n.get("severity"), "defect": n.get("defect"), "job": n.get("externalJobRef"),
        "part": n.get("extPartName"), "quantity_affected": n.get("quantityAffected"), "reported": _day(n.get("reportedDate"))})


def _capa(oid: ObjectId) -> _Record:
    db = get_mes_db()
    c = db["pl_capas"].find_one({"_id": oid}, {"auditTrail": 0})
    if not c:
        return None
    approvers = c.get("approvers") or []
    return c.get("capaNumber"), c.get("capaNumber"), {
        "title": c.get("title"), "status": c.get("status"), "severity": c.get("severity"), "target_date": _day(c.get("targetDate")),
        "ncrs": [n.get("ncrNumber") for n in db["pl_ncrs"].find({"_id": {"$in": c.get("ncrIds") or []}}, {"ncrNumber": 1})],
        "not_filled_in": [name for name, field in (("root cause", "rootCause"), ("corrective action", "correctiveAction"), ("preventive action", "preventiveAction"))
                          if not (c.get(field) or "").strip()],
        "sign_offs": f"{sum(bool(a.get('signedOffAt')) for a in approvers)} of {len(approvers)} approvers" if approvers else "no approvers added",
        "effectiveness_verified": bool(c.get("effectivenessVerified"))}


def _inspection(oid: ObjectId) -> _Record:
    i = get_mes_db()["qualityinspections"].find_one({"_id": oid, "deletedAt": None}, {"auditTrail": 0, "reportFiles": 0})
    if not i or not i.get("inspectionNumber"):
        return None
    number = "-".join(i["inspectionNumber"].split("-")[:2])  # INS-00288-<32 letters>: the tools give the short form
    checks = i.get("characteristics") or []
    return f"{number} ({i['jobKey']})" if i.get("jobKey") else number, i.get("jobKey"), {
        "type": i.get("inspectionType"), "status": i.get("status"), "result": i.get("overallResult"), "qc_board": i.get("qcBoardStage"),
        "hold_reason": (i.get("qcHold") or {}).get("reason"), "date": _day(i.get("inspectionDate")), "supplier": i.get("supplierName"),
        "inspected": i.get("quantityInspected"), "passed": i.get("quantityPassed"), "failed": i.get("quantityFailed"),
        "failed_checks": [{k: c[k] for k in ("name", "specification", "measuredValue", "notes") if c.get(k)} for c in checks if c.get("result") == "fail"][:10],
        "checks_recorded": f"{sum(bool(c.get('result')) for c in checks)} of {len(checks)}" if checks else None, "notes": (i.get("notes") or "")[:300]}


def _disposition(oid: ObjectId) -> _Record:
    d = get_mes_db()["pl_material_dispositions"].find_one({"_id": oid}, {"history": 0})
    if not d:
        return None
    of, what = d.get("snapshot") or {}, disposition_label(d.get("disposition"))
    job = of.get("jobId") or of.get("projectCode")
    return f"{job or d.get('recordNumber')} ({what})", job or d.get("recordNumber"), {
        "disposition": what, "status": d.get("status"), "part": of.get("partName"), "quantity": d.get("quantity"), "unit": d.get("unit"),
        "reason": (d.get("reason") or "")[:300], "qc_remarks": d.get("qcRemarks")}


class _Also(NamedTuple):
    """A question about the record that has a tool of its own, offered only to a person allowed that tool."""
    tool: Callable[..., Any]
    question: str
    about: str


class _Kind(NamedTuple):
    name: str
    read: Callable[[ObjectId], _Record]
    gate: Callable[..., Any]  # the person must be allowed this tool to be told about the record
    lookup: str  # the call that gives the rest of the record, with its reference filled in
    prompts: Tuple[str, ...]
    also: Optional[_Also] = None


_TRACE = 'trace_reference(reference="{0}")'
_JOB = _Also(get_job_blockers, "What is blocking this job?", "what is blocking or delaying it")
_RECORD_PAGES: Dict[str, _Kind] = {
    "/admin/admin-quote/": _Kind("quotation", _quotation, trace_reference, _TRACE, (
        "Where does this quotation stand?", "Draft a follow-up email to the customer about this quotation"),
        _Also(get_quotation_price_breakdown, "Explain this quotation's price", "its price, cost lines or margin")),
    "/admin/orders/": _Kind("sales order", _sales_order, trace_reference, _TRACE, (
        "Which parts of this order have shipped?", "Draft a delay email to the customer for this order"),
        _Also(get_order_blockers, "What is blocking this order?", "what is blocking or delaying it")),
    "/admin/invoice-details/": _Kind("customer invoice", _invoice, get_customer_invoice_status_summary, _TRACE, (
        "Is this invoice overdue?", "Which parts are on this invoice?", "Draft a payment reminder email for this invoice")),
    "/admin/purchase-order-details/": _Kind("purchase order", _purchase_order, get_purchase_order_summary, _TRACE, (
        "Is this purchase order on time?", "Which bills are on this purchase order?",
        "Draft a follow-up email to the supplier about this purchase order")),
    "/admin/bill-details/": _Kind("supplier bill", _supplier_bill, get_supplier_bill_status_summary, _TRACE, (
        "What is this bill for?", "When is this bill due?")),
    "/admin/rfq-details/": _Kind("supplier RFQ", _rfq, trace_reference, _TRACE, (
        "Where does this RFQ stand?", "Which customer order is this RFQ for?")),
    "/admin/offers-details/": _Kind("supplier offer", _rfq, trace_reference, _TRACE, (
        "Where does this offer stand?", "Which customer order is this offer for?")),
    "/preci/job-orders/": _Kind("MES job", _job, get_mes_production_and_wip_summary, 'get_mes_production_and_wip_summary(project_query="{0}")', (
        "Which machines is this job planned on?", "Draft a delay email to the customer for this job"), _JOB),
    "/preci/ncrs/": _Kind("non-conformance report", _ncr, get_mes_quality_and_ncr_insights, 'get_mes_quality_and_ncr_insights(search_query="{0}")', (
        "Write an 8D report for this NCR", "What is the root cause of this NCR?", "Which other NCRs are on this job?")),
    "/preci/qms/capas/": _Kind("CAPA", _capa, get_mes_quality_and_ncr_insights, 'get_mes_quality_and_ncr_insights(search_query="{0}")', (
        "What is left before this CAPA can be closed?", "Summarise this CAPA", "Is this CAPA overdue?")),
    "/preci/qc-inspections/": _Kind("QC inspection", _inspection, get_inspection_report, 'get_inspection_report(job="{0}")', (
        "What failed in this inspection?", "Which other inspections were done on this job?"), _JOB),
    "/preci/material-dispositions/": _Kind(
        "scrap / disposition record", _disposition, get_material_disposition_report, 'get_material_disposition_report(search="{0}")', (
            "Why was this set aside?", "What is this record waiting for?", "Which other dispositions are waiting for QC review?")),
}

# List pages: the page's name, and MES's suggested questions (MAKE picks its own per page).
_LIST_PAGES: Dict[str, Tuple[str, Tuple[str, ...]]] = {
    "/admin/quotes": ("Quotations", ()),
    "/admin/orders": ("Sales Orders", ()),
    "/admin/customer-invoices": ("Customer Invoices", ()),
    "/admin/supplier-bills": ("Supplier Bills", ()),
    "/admin/rfqs": ("RFQs", ()),
    "/admin/purchase-orders": ("Purchase Orders", ()),
    "/preci/job-orders": ("Job Orders", ("Which jobs are overdue?", "Which jobs are on hold?", "Which customer has the most jobs on hold?")),
    "/preci/production": ("Production", ("Which jobs are in production?", "Which jobs are overdue?", "Downtime this week by machine")),
    "/preci/ncrs": ("NCRs", ("How many NCRs are open?", "Which customer has the most NCRs?", "What are the most common causes of NCRs?")),
    "/preci/qms/capas": ("CAPAs", ("Which CAPAs are open?", "Which CAPAs are overdue?")),
    "/preci/material-dispositions": ("Scrap / disposition", ("Which dispositions are waiting for QC review?", "What was scrapped most recently?")),
    "/preci/qc-inspections": ("QC Inspections", ("Which jobs are in QC?", "What is the first-pass yield this month?")),
    "/preci/resources": ("Resources", ("Downtime this week by machine", "Which machines are under maintenance?")),
    "/preci/preventive-maintenance": ("Preventive Maintenance", ("Which maintenance is overdue?", "Which maintenance is due this week?")),
    "/preci/shift-planning": ("Shift Planning", ("Who is on night shift tomorrow?", "What is my shift this week?")),
}

# /preci/job-orders/<id>/mcs is a screen of the same job.
_RECORD_PATH = re.compile(r"(/(?:admin|preci)/(?:qms/)?[a-z-]+/)([0-9a-f]{24})(?:/mcs)?")


def open_page(path: Optional[str], asked_before_here: bool = False) -> OpenPage:
    """The page or record at this address of the app; empty for any other page, a record that does not exist and one the
    person's role may not read (the two look the same from outside). asked_before_here: the previous question in this chat
    was asked on the same page, so "it" may still mean what that answer was about; otherwise the person has just opened it."""
    path = (path or "").rstrip("/")
    listed = _LIST_PAGES.get(path)
    if listed:
        name, prompts = listed
        return OpenPage(prompts=prompts, note=(
            f"OPEN PAGE: the user is on the {name} page of the app. A question that names no kind of record ('which of these "
            f"are overdue?') is about that page, unless it continues your previous answer."))
    m = _RECORD_PATH.fullmatch(path)
    kind = _RECORD_PAGES.get(m.group(1)) if m else None
    if not kind or not filter_tools([kind.gate])[0]:
        return OpenPage()
    try:
        record = kind.read(ObjectId(m.group(2)))
    except Exception as e:  # noqa: BLE001 - the question is still answered, without the page
        logger.warning(f"Could not read the open {kind.name}: {e}")
        return OpenPage()
    if not record or not record[0]:
        return OpenPage()
    number, reference, facts = record
    earlier = ("unless it clearly continues your previous answer about another record" if asked_before_here
               else "even if earlier messages were about another record")
    shown = {k: v for k, v in facts.items() if v not in (None, "", [])}
    lookup = f" For anything else about {number}, call {kind.lookup.format(reference)} first." if reference else ""
    prompts = kind.prompts
    if reference and kind.also and filter_tools([kind.also.tool])[0]:
        tool, question, about = kind.also
        prompts = (question, *prompts)
        lookup = f' For a question about {number}, look it up first: for {about} {tool.__name__}(reference="{reference}"); for anything else {kind.lookup.format(reference)}.'
    return OpenPage(str(number), prompts, (
        f"OPEN RECORD: the user has {kind.name} {number} open on their screen: {json.dumps(shown, default=str, ensure_ascii=False)}. "
        f"'This', 'it' or a question about one record that it does not name means {number}, {earlier}. "
        f"Say its number in the answer.{lookup} A question that names another record, or that asks for a report, a register or records in "
        f"general without saying 'this' or 'it' ('show the scrap report', 'which orders are late?'), is not about {number}: answer it for all records, with the tool "
        f"for that question, and leave {number} out."))
