from collections import Counter, defaultdict
from datetime import datetime, timedelta
import json
import logging
import re
import time
from typing import Any, Callable, Dict, List, Optional, Tuple
from bson import ObjectId
from config import settings
from core.db import db_manager, serialize_mongo

logger = logging.getLogger("make_ai_service.analytics")

_currency_cache: Dict[str, Any] = {"value": None, "expires_at": 0.0}


def get_analytics_db():
    """Return read-only MAKE (ERP) database proxy via centralized DatabaseManager."""
    return db_manager.get_sync_erp_db()


def get_sc_analytics_db():
    """Return read-only Supply Chain (SC) database proxy via centralized DatabaseManager."""
    return db_manager.get_sync_sc_db()


def get_mes_analytics_db():
    """Return read-only MES database proxy via centralized DatabaseManager."""
    return db_manager.get_sync_mes_db()


def get_org_currency() -> Dict[str, str]:
    """Retrieve the authoritative currency and symbol configured in organization setup (cached 60s)."""
    now = time.monotonic()
    if _currency_cache["value"] is not None and now < _currency_cache["expires_at"]:
        return dict(_currency_cache["value"])

    try:
        db = get_analytics_db()
        org = db["organizationsetups"].find_one({}, {"organizationCurrency": 1, "organizationCurrencySymbol": 1})
        if org:
            code = org.get("organizationCurrency") or ("INR" if "pipl" in settings.INSTANCE_NAME.lower() else "USD")
            symbol = org.get("organizationCurrencySymbol") or ("₹" if code == "INR" else "$")
            res = {"currency": code, "currency_symbol": symbol}
            _currency_cache["value"] = res
            _currency_cache["expires_at"] = now + 60.0
            return dict(res)
    except Exception as e:
        logger.warning(f"Error querying organizationsetups currency: {e}")
    default_code = "INR" if "pipl" in settings.INSTANCE_NAME.lower() else "USD"
    default_symbol = "₹" if default_code == "INR" else "$"
    return {"currency": default_code, "currency_symbol": default_symbol}


# Collections whose free-form answers were wrong (owners are stored as ids the generic tools cannot name), so the
# model is sent to the dedicated tool, which resolves names and counts the whole register.
_DEDICATED_TOOL_COLLECTIONS = {
    "pl_ncrs": "NCRs are not read with this tool: call get_mes_quality_and_ncr_insights (counts by status, owner and raised_by names, "
               "average days to close). Owners cannot be named from here.",
}


def _year_date_match(year: Optional[int]) -> Dict[str, Any]:
    """Build a MongoDB match filter restricting `createdAt` to valid dates and optional year."""
    if year is None:
        return {"createdAt": {"$type": "date"}}
    return {
        "createdAt": {
            "$gte": datetime(year, 1, 1),
            "$lt": datetime(year + 1, 1, 1),
        }
    }


def get_sales_analytics(year: Optional[int] = None) -> Dict[str, Any]:
    """
    Retrieve monthly sales revenue and confirmed customer order analytics from the ERP database.
    Use this tool whenever the user asks about sales performance, revenue, best or worst months,
    turnover, annual or monthly sales numbers, or confirmed order volume.

    Args:
        year: The calendar year to filter sales by (e.g. 2026 or 2025). If omitted, returns all available months.

    Returns:
        A dictionary containing:
        - invoice_monthly_revenue: Invoiced billing grouped by year-month
        - confirmed_order_monthly_value: Confirmed customer orders (myorders=True) grouped by year-month
        - peak_confirmed_order_month: The month with the highest confirmed order value and its total
        - peak_invoiced_month: The month with the highest invoiced amount and its total
        - total_invoiced_revenue: Total invoiced amount across months
        - total_confirmed_orders: Total confirmed order amount across months
    """
    try:
        db = get_analytics_db()
        date_match = _year_date_match(year)

        inv_pipeline = [
            {"$match": date_match},
            {
                "$group": {
                    "_id": {"$dateToString": {"format": "%Y-%m", "date": "$createdAt"}},
                    "total": {"$sum": {"$toDouble": {"$ifNull": ["$invoiceTotalAmount", 0]}}},
                }
            },
            {"$sort": {"_id": 1}},
        ]
        order_pipeline = [
            {"$match": {**date_match, "myorders": True}},
            {
                "$group": {
                    "_id": {"$dateToString": {"format": "%Y-%m", "date": "$createdAt"}},
                    "total": {"$sum": {"$toDouble": {"$ifNull": ["$price1", 0]}}},
                }
            },
            {"$sort": {"_id": 1}},
        ]

        inv_monthly = {
            row["_id"]: round(float(row["total"]), 2)
            for row in db["invoices"].aggregate(inv_pipeline)
            if row.get("_id")
        }
        order_monthly = {
            row["_id"]: round(float(row["total"]), 2)
            for row in db["quotes"].aggregate(order_pipeline)
            if row.get("_id")
        }

        peak_order_month = max(order_monthly.items(), key=lambda x: x[1]) if order_monthly else ("None", 0.0)
        peak_inv_month = max(inv_monthly.items(), key=lambda x: x[1]) if inv_monthly else ("None", 0.0)

        curr = get_org_currency()
        return {
            "instance": settings.INSTANCE_NAME,
            "currency": curr["currency"],
            "currency_symbol": curr["currency_symbol"],
            "invoice_monthly_revenue": inv_monthly,
            "confirmed_order_monthly_value": order_monthly,
            "peak_confirmed_order_month": {"month": peak_order_month[0], "total_amount": peak_order_month[1]},
            "peak_invoiced_month": {"month": peak_inv_month[0], "total_amount": peak_inv_month[1]},
            "total_invoiced_revenue": round(sum(inv_monthly.values()), 2),
            "total_confirmed_orders": round(sum(order_monthly.values()), 2)
        }
    except Exception as e:
        logger.error(f"Error in get_sales_analytics: {e}")
        return {"error": str(e), "instance": settings.INSTANCE_NAME}


def _open_issue(order: Dict[str, Any]) -> bool:
    return any(not i.get("isIssueClosed") for i in order.get("iss") or [])


def _qty_left_unshipped(order: Dict[str, Any]) -> Dict[str, Any]:
    """Quantity of each part on the quotation minus what the invoices shipped (the Sales Orders page's rule)."""
    left: Dict[str, Any] = {}
    quote = (order.get("quote") or [{}])[0]
    for part in quote.get("partsData") or []:
        qty = part.get("Qty") if "Qty" in part else None
        if "Qty" in part and qty is None:
            left[str(part.get("_id"))] = 0.0  # the page compares in JavaScript, where null <= 0 is true
            continue
        try:
            left[str(part.get("_id"))] = float(qty)
        except (TypeError, ValueError):
            left[str(part.get("_id"))] = None  # a missing quantity is never "<= 0" on the page
    for inv in order.get("inv") or []:
        for part in inv.get("partsData") or []:
            key = str(part.get("partItemId"))
            left[key] = (left.get(key) or 0) - (part.get("shippedQty") or 0)
    return left


def classify_sales_orders(orders: List[Dict[str, Any]]) -> Dict[str, List[Dict[str, Any]]]:
    """The cards of the admin Sales Orders page, with the page's own rules. Each order carries its invoices ("inv"),
    issues ("iss") and quotation ("quote"); orders without a buyer or quotation are not on the page, so not here."""
    def status(o): return o.get("status")
    def live(o): return status(o) not in ("refunded", "cancelled", "hold")
    def inv(o): return o.get("inv") or []
    def sent(o): return any(i.get("isSent") for i in inv(o))

    cards: Dict[str, List[Dict[str, Any]]] = {k: [] for k in (
        "all", "in_progress", "hold", "shipped", "delivered", "invoiced", "completed", "issues", "cancelled")}
    for o in orders:
        cards["all"].append(o)
        issue = _open_issue(o)
        if status(o) == "hold":
            cards["hold"].append(o)
        if status(o) != "hold" and issue:
            cards["issues"].append(o)
        if live(o) and o.get("isCompleted") and not issue:
            cards["completed"].append(o)
        if status(o) == "refunded" or (status(o) == "cancelled" and not issue):
            cards["cancelled"].append(o)
        if status(o) != "hold" and inv(o) and sent(o) and status(o) not in ("refunded", "cancelled") and not o.get("isCompleted"):
            cards["invoiced"].append(o)
        if not (live(o) and not o.get("isCompleted") and not issue):
            continue
        # open, not completed, no open issue
        if inv(o) and not sent(o):
            if any(i.get("shippedDate") and i.get("deliveryDate") for i in inv(o)):
                cards["delivered"].append(o)
            if any(i.get("shippedDate") for i in inv(o)) and not all(i.get("deliveryDate") for i in inv(o)):
                cards["shipped"].append(o)
        if not o.get("shippedDate"):
            left = _qty_left_unshipped(o)
            all_invoiced = all(v is not None and v <= 0 for v in left.values())
            if not all_invoiced or any(not i.get("shippedDate") and not i.get("deliveryDate") for i in inv(o)):
                cards["in_progress"].append(o)
    return cards


def count_by_name(items: List[Dict[str, Any]], name_of: Callable[[Dict[str, Any]], Optional[str]], top: int = 20,
                  person_of: Optional[Callable[[Dict[str, Any]], Optional[str]]] = None) -> Dict[str, Any]:
    """How many of the items each customer or supplier has, most first: the per-customer counts a page's card list would
    give if grouped. The model's own queries could not do this: a card is a rule (Cancelled is also 45 days without an
    update), not a field, and the customer is two lookups away. With person_of, each count also names the people (the
    buyers of a customer company), so an answer does not mix up the company and a person."""
    counts = Counter(name_of(i) or "Not recorded" for i in items)
    people: Dict[str, set] = defaultdict(set)
    if person_of:
        for i in items:
            if person_of(i):
                people[name_of(i) or "Not recorded"].add(person_of(i))
    return {"total": len(items), "names": len(counts),
            "counts": [{"name": n, "count": c, **({"people": sorted(people[n])} if person_of else {})} for n, c in counts.most_common(top)]}


def customer_names(db, user_ids: List[Any]) -> Dict[Any, Tuple[Optional[str], Optional[str]]]:
    """Each MAKE buyer's (customer, person) for counting by customer: the customer is the company name, or the person's
    name when there is no company."""
    users = list(db["users"].find({"_id": {"$in": list({u for u in user_ids if u})}},
                                  {"firstName": 1, "lastName": 1, "email": 1, "companySiteId": 1}))
    companies = {c["_id"]: c.get("companyName") for c in db["companies"].find(
        {"_id": {"$in": [u.get("companySiteId") for u in users if u.get("companySiteId")]}}, {"companyName": 1})}
    out: Dict[Any, Tuple[Optional[str], Optional[str]]] = {}
    for u in users:
        person = " ".join(filter(None, (u.get("firstName"), u.get("lastName")))) or u.get("email")
        out[u["_id"]] = (companies.get(u.get("companySiteId")) or person, person)
    return out


def count_by_customer(db, items: List[Dict[str, Any]], card: str) -> Dict[str, Any]:
    """The by_customer block of a MAKE page tool: the items on one card counted per customer company, with its buyers."""
    names = customer_names(db, [i.get("userId") for i in items])
    return {"card": card, **count_by_name(items, lambda i: names.get(i.get("userId"), (None, None))[0],
                                          person_of=lambda i: names.get(i.get("userId"), (None, None))[1])}


def pick_card(asked: Optional[str], cards: Dict[str, Any], aliases: Optional[Dict[str, str]] = None) -> Tuple[Optional[str], Optional[str]]:
    """The card key for a card name the model gave ('Cancelled', 'in progress', 'open'), or an error naming the cards."""
    if not asked or not str(asked).strip():
        return None, None
    key = re.sub(r"[\s-]+", "_", str(asked).strip().lower())
    key = (aliases or {}).get(key, key)
    if key in cards:
        return key, None
    return None, f"Unknown card '{asked}'. Cards: {', '.join(k for k in cards)}."


def _latest_per_ref(quotes: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Only the highest version of each quotation reference, as the Quotations page counts."""
    by_ref: Dict[Any, List[Dict[str, Any]]] = {}
    for q in quotes:
        by_ref.setdefault(q.get("RefId"), []).append(q)
    kept: List[Dict[str, Any]] = []
    for group in by_ref.values():
        versions = [g.get("version") for g in group]
        if any(v is None for v in versions):
            continue  # the page takes the maximum of the versions; a missing one leaves nothing
        top = max(versions)
        kept.extend(g for g in group if g.get("version") == top)
    return kept


def _quotation_cards(quotes: List[Dict[str, Any]], now: datetime) -> Dict[str, List[Dict[str, Any]]]:
    """The Quotations page's card lists, with its rules, including that a quotation with no order and no update
    for 45 days counts as cancelled."""
    def age(q):
        u = q.get("updatedAt")
        return (now - u).total_seconds() / 86400 if isinstance(u, datetime) else None
    def fresh(q):
        a = age(q)
        return a is not None and a <= 45
    def stale(q):
        a = age(q)
        return a is not None and a > 45
    def has_price(q): return bool(q.get("price1") or q.get("price2") or q.get("price3"))
    def sent_flag(q): return bool(q.get("isSent") or q.get("isEmailSent"))
    def process3(q):
        try:
            return float(q.get("selectedProcess")) >= 3
        except (TypeError, ValueError):
            return False

    logged = [q for q in quotes if q.get("isLogged")]
    completed = [q for q in logged if q.get("myorders") and not q.get("isCancelled")]
    cancelled = [q for q in logged if (stale(q) and not q.get("myorders")) or q.get("isCancelled")]
    unlogged = [q for q in quotes if not q.get("isLogged")]
    in_progress = [q for q in logged if not q.get("myorders") and fresh(q) and not q.get("isCancelled")]

    def draft(q):
        if process3(q):
            return not sent_flag(q) and not q.get("userTargetCost") and not q.get("isTargetCostActivated")
        return ((not has_price(q)) or (q.get("isManualReviewRequiredAutomatedProcess") and not sent_flag(q))) \
            and not q.get("userTargetCost") and not q.get("isTargetCostActivated")

    def ready(q):
        if process3(q):
            return sent_flag(q) and not q.get("myorders") and fresh(q) and not q.get("isCancelled") and not q.get("isTargetCostActivated")
        manual = q.get("isManualReviewRequiredAutomatedProcess")
        return (has_price(q) or q.get("stManualPrice")) and ((not manual) or sent_flag(q)) and not q.get("myorders") \
            and fresh(q) and not q.get("isCancelled") and not q.get("isTargetCostActivated")

    def tc_requested(q):
        return q.get("isTargetCostActivated") and not q.get("userTargetCost") and not q.get("myorders") \
            and not q.get("isTargetCostUpdatedByAdmin") and not q.get("isCancelled") and has_price(q)

    def tc_received(q):
        return q.get("isTargetCostActivated") and q.get("userTargetCost") and not q.get("isTargetCostUpdatedByAdmin") \
            and not q.get("myorders") and has_price(q) and not q.get("isCancelled")

    drafts = [q for q in in_progress if draft(q)]
    readys = [q for q in in_progress if ready(q)]
    requested = [q for q in in_progress if tc_requested(q)]
    received = [q for q in in_progress if tc_received(q)]
    return {"completed": completed, "cancelled": cancelled, "unlogged": unlogged, "draft": drafts, "ready": readys,
            "requested": requested, "received": received,
            "every": completed + cancelled + drafts + readys + requested + received}


def classify_quotations(quotes: List[Dict[str, Any]], now: datetime) -> Dict[str, int]:
    """The cards of the admin Quotations page: the latest version of each quotation reference per card."""
    c = _quotation_cards(quotes, now)
    return {
        "all": len(_latest_per_ref(c["every"])),
        "unlogged_draft": len(_latest_per_ref(c["unlogged"])),
        "draft": len(_latest_per_ref(c["draft"])),
        "ready_to_order": len(_latest_per_ref(c["ready"])),
        "target_cost_requested": len(_latest_per_ref(c["requested"])),
        "target_cost_received": len(_latest_per_ref(c["received"])),
        "completed": len(_latest_per_ref(c["completed"])),
        "cancelled": len(_latest_per_ref(c["cancelled"])),
    }


def quotations_on_no_card(quotes: List[Dict[str, Any]], now: datetime, sample: int = 5) -> Dict[str, Any]:
    """Quotation references that are in the database but not on the page's All card (not counted by any card, or
    unlogged), with the flags that put them there, so the difference to a plain count of references can be explained."""
    on_a_card = {q.get("RefId") for q in _latest_per_ref(_quotation_cards(quotes, now)["every"])}
    latest: Dict[Any, Dict[str, Any]] = {}
    for q in quotes:
        ref = q.get("RefId")
        if ref not in latest or (q.get("version") or 0) > (latest[ref].get("version") or 0):
            latest[ref] = q
    missing = [q for ref, q in latest.items() if ref not in on_a_card]
    def days(q):
        u = q.get("updatedAt")
        return round((now - u).total_seconds() / 86400) if isinstance(u, datetime) else None
    return {
        "references_total": len(latest),
        "not_on_all_card": len(missing),
        "examples": [{"ref": q.get("RefId"), "version": q.get("version"), "logged": bool(q.get("isLogged")),
                      "quotation_date": (q.get("quoteCreatedAt").date().isoformat() if isinstance(q.get("quoteCreatedAt"), datetime) else None),
                      "ordered": bool(q.get("myorders")), "cancelled": bool(q.get("isCancelled")), "days_since_update": days(q),
                      "target_cost_asked": bool(q.get("isTargetCostActivated")), "customer_target_cost": bool(q.get("userTargetCost")),
                      "target_cost_handled_by_admin": bool(q.get("isTargetCostUpdatedByAdmin")),
                      "has_price": bool(q.get("price1") or q.get("price2") or q.get("price3"))} for q in missing[:sample]],
    }


def get_sales_order_status_summary(year: Optional[int] = None, limit: int = 25, list_card: Optional[str] = None,
                                   count_by_customer_on: Optional[str] = None) -> Dict[str, Any]:
    """
    The card counts of the admin Sales Orders page and Quotations page, with exactly the rules those pages use.
    Use this when asked how many orders are in progress, on hold, shipped, delivered, invoiced, completed, cancelled or
    have open issues, how many quotations are draft, ready to order, completed or cancelled, to list shipped orders, or
    to list the orders on any Sales Orders card (pass list_card, for example 'in_progress' for open orders), or which
    customers have the most orders on a card (pass count_by_customer_on, for example 'cancelled' or 'hold').
    These are the figures people see on those two screens (all time unless a year is given). Shipped orders have already
    shipped: for what is ready to ship use get_mes_production_and_wip_summary with status 'Ready to Dispatch', and for a
    list of quotations with their customers and values use get_quotation_values.

    Args:
        year: Optional calendar year (orders by creation date, quotations by quotation date). Omit for all time, like the pages.
        limit: Maximum number of orders to list (default 25, max 50).
        list_card: Optional Sales Orders card whose orders to list: all, in_progress, hold, shipped, delivered, invoiced,
            completed, issues or cancelled. 'open' means in_progress.
        count_by_customer_on: Optional Sales Orders card (same names) whose orders to count per customer, most first.

    Returns:
        sales_orders_page and quotations_page card counts, the rule behind each, the shipped orders, and the orders on
        list_card when one is given.
    """
    try:
        db = get_analytics_db()
        order_match: Dict[str, Any] = {}
        quote_match: Dict[str, Any] = {}
        if year:
            yr = int(year)
            span = {"$gte": datetime(yr, 1, 1), "$lt": datetime(yr + 1, 1, 1)}
            order_match = {"createdAt": span}
            quote_match = {"quoteCreatedAt": span}
        orders = list(db["checkouts"].aggregate([
            {"$match": order_match},
            {"$lookup": {"from": "invoices", "localField": "_id", "foreignField": "salesOrderId", "as": "inv"}},
            {"$lookup": {"from": "issues", "localField": "_id", "foreignField": "orderId", "as": "iss"}},
            {"$lookup": {"from": "quotes", "localField": "quoteId", "foreignField": "_id", "as": "quote"}},
            {"$lookup": {"from": "users", "localField": "userId", "foreignField": "_id", "as": "buyer"}},
        ]))
        orders = [o for o in orders if o["buyer"] and o["quote"]]  # the page drops orders without a buyer or quotation
        cards = classify_sales_orders(orders)
        quotes = list(db["quotes"].find(quote_match, {
            "RefId": 1, "version": 1, "myorders": 1, "isCancelled": 1, "isLogged": 1, "updatedAt": 1, "quoteCreatedAt": 1, "selectedProcess": 1,
            "isSent": 1, "isEmailSent": 1, "userTargetCost": 1, "isTargetCostActivated": 1, "isTargetCostUpdatedByAdmin": 1,
            "price1": 1, "price2": 1, "price3": 1, "isManualReviewRequiredAutomatedProcess": 1, "stManualPrice": 1,
        }))
        cap = min(max(int(limit or 25), 1), 50)
        aliases = {"open": "in_progress", "on_hold": "hold"}
        card, err = pick_card(list_card, cards, aliases)
        count_card, count_err = pick_card(count_by_customer_on, cards, aliases)
        if err or count_err:
            return {"error": err or count_err}
        listing = {}
        if count_card:
            listing["by_customer"] = count_by_customer(db, cards[count_card], count_card)
        if card:
            def buyer(o: Dict[str, Any]) -> str:
                return " ".join(filter(None, (o["buyer"][0].get("firstName"), o["buyer"][0].get("lastName"))))

            listing = {"listed_card": {
                "card": card, "count": len(cards[card]), "listed": min(cap, len(cards[card])),
                "orders": [{"order_ref": o.get("RefId"), "customer": buyer(o), "customer_po": o.get("purchaseOrderNumber"),
                            "created": o.get("createdAt")} for o in cards[card][:cap]],
            }}
        return {
            **listing,
            "instance": settings.INSTANCE_NAME,
            "scope": str(int(year)) if year else "all time",
            "sales_orders_page": {k: len(v) for k, v in cards.items()},
            "quotations_page": classify_quotations(quotes, datetime.utcnow()),
            "quotations_list": "Counts only. Asked to list the quotations, call get_quotation_values: it lists each quotation with its customer, company, date, card and value.",
            "quotation_references": {
                **quotations_on_no_card(quotes, datetime.utcnow()),
                "note": "A plain count of quotation references (get_rfq_quote_summary) can be higher than the Quotations page's All card: "
                        "the page counts only quotations on one of its cards. For 'how many quotations' give the page's All card. Bring up this "
                        "difference only if the user asks why two counts differ, and never name these fields.",
            },
            "rules": {
                "in_progress": "Open, not completed, no open issue, no shipped date, and quantities not all invoiced or an invoice that is neither shipped nor delivered.",
                "shipped": "Open, not completed, no open issue, has invoices and none is sent, one is shipped and not every invoice is delivered. An order with a sent invoice is Invoiced instead.",
                "invoiced": "Not on hold, cancelled or completed, and at least one invoice is sent.",
                "completed": "Marked complete, not cancelled, refunded or on hold, and no open issue.",
                "quotations": "Latest version of each quotation reference. A quotation with no order and no update for 45 days counts as Cancelled. Completed means the quotation became an order.",
            },
            "shipped_orders": [{"order_ref": o.get("RefId"), "customer_po": o.get("purchaseOrderNumber")} for o in cards["shipped"][:cap]],
            "shipped_orders_note": "shipped_orders is only the Shipped card: orders that have been shipped but have no sent invoice yet. An order whose invoice has been sent "
                                   "(or paid) is on Invoiced or Completed instead, even though its goods were shipped. So never say a specific order is 'not shipped' "
                                   "because it is not in this list: call trace_reference for that order and answer from each invoice's shipped and delivered dates.",
        }
    except Exception as e:  # noqa: BLE001
        logger.error(f"Error in get_sales_order_status_summary: {e}")
        return {"error": str(e)}


_DELIVERY_OPTIONS = {"rapid": 1, "standard": 2, "economy": 3}


def get_quotation_values(year: Optional[int] = None, option: str = "rapid", limit: int = 10,
                         count_by_customer_on: Optional[str] = None) -> Dict[str, Any]:
    """
    Lists the quotations, each with its customer, company, date, card and value, ranked by value, with the totals the admin
    Quotations page shows for its three delivery options (RAPID, STANDARD, ECONOMY): parts at that option's price times quantity, plus shipping, certification and tax. Use this when
    asked for the total value of all quotations, which quotation has the highest value, for the largest or top quotations by value, for a list of quotations
    with their customers and values, or for a quotation's overall value. For which customers have the most quotations on a
    card (most cancelled, most completed, most waiting), pass count_by_customer_on.

    Args:
        year: Optional calendar year of the quotation date. Omit for all time, like the page.
        option: The delivery option to rank by: 'rapid' (default; the page's Organization Currency column), 'standard' or 'economy'.
        limit: How many quotations to list, highest first (default 10, max 50).
        count_by_customer_on: Optional Quotations page card whose quotations to count per customer, most first: all, draft,
            unlogged_draft, ready_to_order, target_cost_requested, target_cost_received, completed or cancelled.

    Returns:
        The quotations on the page's All card (latest version of each), highest first, each with its three option totals
        including tax in the organization currency and the card it is on.
    """
    try:
        method = _DELIVERY_OPTIONS.get(str(option or "").strip().lower(), 1)
        db = get_analytics_db()
        match: Dict[str, Any] = {}
        if year:
            match["quoteCreatedAt"] = {"$gte": datetime(int(year), 1, 1), "$lt": datetime(int(year) + 1, 1, 1)}
        cards = _quotation_cards(list(db["quotes"].find(match)), datetime.utcnow())
        count_card, err = pick_card(count_by_customer_on, {"all": 0, "draft": 0, "unlogged_draft": 0, "ready_to_order": 0,
                                                           "target_cost_requested": 0, "target_cost_received": 0, "completed": 0,
                                                           "cancelled": 0}, {"ready": "ready_to_order", "lost": "cancelled"})
        if err:
            return {"error": err}
        by_customer = {}
        if count_card:
            on_card = _latest_per_ref(cards[{"all": "every", "unlogged_draft": "unlogged", "ready_to_order": "ready",
                                             "target_cost_requested": "requested", "target_cost_received": "received"}
                                            .get(count_card, count_card)])
            by_customer = {"by_customer": count_by_customer(db, on_card, count_card)}
        card_of: Dict[int, str] = {}
        for key, label in (("completed", "Completed (became an order)"), ("cancelled", "Cancelled"), ("ready", "Ready to order"),
                           ("received", "Target cost received"), ("requested", "Target cost requested"), ("draft", "Draft")):
            for q in cards[key]:
                card_of.setdefault(id(q), label)
        listed = list({id(q): q for q in _latest_per_ref(cards["every"])}.values())
        users = {u["_id"]: u for u in db["users"].find({"_id": {"$in": [q.get("userId") for q in listed]}},
                                                          {"firstName": 1, "lastName": 1, "companySiteId": 1})}
        companies = {c["_id"]: c for c in db["companies"].find({"_id": {"$in": [u.get("companySiteId") for u in users.values()]}},
                                                                  {"companyName": 1, "taxes2Label": 1, "taxes2": 1})}

        def company(q: Dict[str, Any]) -> Dict[str, Any]:
            return companies.get((users.get(q.get("userId")) or {}).get("companySiteId")) or {}

        def total(q: Dict[str, Any], m: int) -> float:
            if not q.get(f"price{m}"):
                return 0.0  # the page shows 0 for an option without a price
            co = company(q)  # the page applies the company's first tax, and the second when it has one
            return round(erp_order_total(q, m, 2 if co.get("taxes2Label") and co.get("taxes2") else 1, None, None), 2)

        def row(q: Dict[str, Any]) -> Dict[str, Any]:
            u = users.get(q.get("userId")) or {}
            created = q.get("quoteCreatedAt")
            name = q.get("projectName") or ""
            return {
                "quotation": q.get("RefId"),
                "version": q.get("version"),
                "project": (f"{q['versionDescription']}-{name}" if q.get("versionDescription") and name else name) or None,
                "customer": " ".join(filter(None, [u.get("firstName"), u.get("lastName")])) or None,
                "company": company(q).get("companyName"),
                "quotation_date": created.date().isoformat() if isinstance(created, datetime) else None,
                "card": card_of.get(id(q)),
                "rapid": total(q, 1), "standard": total(q, 2), "economy": total(q, 3),
            }

        listed.sort(key=lambda q: total(q, method), reverse=True)
        names = {1: "RAPID", 2: "STANDARD", 3: "ECONOMY"}
        # The largest total on the page can be another option than the one ranked by (a STANDARD price above every RAPID one).
        best = max(((total(q, m), m, q) for q in listed for m in (1, 2, 3)), key=lambda t: t[0], default=None)
        other = best is not None and best[0] > total(listed[0], method)
        cur = get_org_currency()
        return {
            "instance": settings.INSTANCE_NAME,
            "scope": str(int(year)) if year else "all time",
            "currency": cur["currency"],
            "currency_symbol": cur["currency_symbol"],
            "ranked_by": names[method],
            **by_customer,
            "quotations_on_page": len(listed),
            "total_value_of_all": {name.lower(): round(sum(total(q, m) for q in listed), 2) for m, name in names.items()},
            "quotations": [row(q) for q in listed[:min(max(int(limit or 10), 1), 50)]],
            **({"highest_on_any_option": {"quotation": best[2].get("RefId"), "option": names[best[1]], "total": best[0]}} if other else {}),
            "rules": "Each quotation once, at its latest version, as on the Quotations page's All card. A total is that delivery option's "
                     "parts price times quantity plus shipping, certification and tax, in the organization currency: the page's "
                     "Organization Currency column shows the RAPID total, and its RAPID, STANDARD and ECONOMY columns show the totals "
                     "in the customer's currency. Another option of a quotation can be higher than the one ranked by. "
                     "total_value_of_all adds up every quotation on the page for each option, cancelled ones and those that became "
                     "orders included; the options are alternatives, so never add them together.",
        }
    except Exception as e:  # noqa: BLE001
        logger.error(f"Error in get_quotation_values: {e}")
        return {"error": str(e)}


def classify_invoices(invoices: List[Dict[str, Any]]) -> Dict[str, List[Dict[str, Any]]]:
    """The cards of the admin Customer Invoices page (fetchFilteredInvoices), with its rules. An invoice can be on
    more than one card (a paid invoice is also on All; a shipment-notified one is not on Sent)."""
    return {
        "all": list(invoices),
        "draft": [i for i in invoices if i.get("status") == "draft"],
        "shipment_notified": [i for i in invoices if i.get("isShippingEmailSent") and not i.get("isSent")],
        "sent": [i for i in invoices if i.get("isSent") and i.get("status") == "sent" and not i.get("isPaid")],
        "approved": [i for i in invoices if i.get("status") == "approved" and not i.get("isShippingEmailSent")],
        "paid": [i for i in invoices if i.get("isPaid")],
    }


# An invoice is draft, then approved, then sent; Zoho sets viewed once the customer opens it, and paid ends it.
_ISSUED = ("approved", "sent", "viewed")


def outstanding_invoices(invoices: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Invoices issued to the customer and not yet paid: status approved, sent or viewed, and not marked paid. That is the
    Sent card, the unpaid Approved and Shipment notified invoices, and viewed ones (on no card but All); drafts are not
    issued, even when a shipping email went out."""
    return [i for i in invoices if i.get("status") in _ISSUED and not i.get("isPaid")]


def get_customer_invoice_status_summary(year: Optional[int] = None, limit: int = 10,
                                        count_by_customer_on: Optional[str] = None) -> Dict[str, Any]:
    """
    The card counts of the admin Customer Invoices page, with exactly the rules that page uses: all invoices, draft,
    approved, shipment notified, sent (sent and not yet paid) and paid, each with its count and total amount.
    Use this for any question about customer invoices: how many are paid, sent, unpaid, approved or draft, and how
    much is outstanding or overdue, and which customers have the most invoices on a card or outstanding or overdue (pass
    count_by_customer_on). 'Sent' on that page means sent to the customer and still unpaid. Outstanding is every
    issued invoice (approved, sent or viewed) not yet paid; overdue is outstanding past its due date. All time unless a
    year is given.

    Args:
        year: Optional calendar year of the invoice creation date. Omit for all time, like the page.
        limit: Maximum number of outstanding invoices to list with the customer's name (default 10, largest first).
        count_by_customer_on: Optional card whose invoices to count per customer, most first: all, draft, approved,
            shipment_notified, sent, paid, outstanding or overdue.

    Returns:
        invoices_page: per card the count and total_incl_tax; outstanding and overdue: count and total; the largest of each listed.
    """
    try:
        db = get_analytics_db()
        query: Dict[str, Any] = {}
        if year:
            query["createdAt"] = {"$gte": datetime(int(year), 1, 1), "$lt": datetime(int(year) + 1, 1, 1)}
        invoices = list(db["invoices"].find(query))
        cards = classify_invoices(invoices)
        cur = get_org_currency()

        def total(rows):
            return round(sum(float(r.get("invoiceTotalAmount") or 0) for r in rows), 2)

        cap = max(1, min(int(limit or 10), 50))
        unpaid = outstanding_invoices(invoices)
        card_of = {id(i): name for k, name in (("sent", "Sent (unpaid)"), ("shipment_notified", "Shipment notified"), ("approved", "Approved"))
                   for i in cards[k]}
        listed = sorted(unpaid, key=lambda r: float(r.get("invoiceTotalAmount") or 0), reverse=True)[:cap]
        now = datetime.utcnow()
        overdue = [r for r in unpaid if isinstance(r.get("dueDate"), datetime) and r["dueDate"] < now]
        listed_overdue = sorted(overdue, key=lambda r: r["dueDate"])[:cap]
        groups = {**cards, "outstanding": unpaid, "overdue": overdue}
        count_card, err = pick_card(count_by_customer_on, groups, {"unpaid": "outstanding"})
        if err:
            return {"error": err}
        by_customer = {}
        if count_card:
            by_customer = {"by_customer": count_by_customer(db, groups[count_card], count_card)}
        users = {u["_id"]: u for u in db["users"].find({"_id": {"$in": [r.get("userId") for r in listed + listed_overdue]}}, {"firstName": 1, "lastName": 1})}

        def row(r):
            due = r.get("dueDate")
            return {
                "invoice_number": r.get("invoiceNumber"),
                "card": card_of.get(id(r), "All only"),
                "status": r.get("status"),
                "customer": " ".join(filter(None, [(users.get(r.get("userId")) or {}).get("firstName"), (users.get(r.get("userId")) or {}).get("lastName")])) or None,
                "total_incl_tax": float(r.get("invoiceTotalAmount") or 0),
                "created": r["createdAt"].date().isoformat() if isinstance(r.get("createdAt"), datetime) else None,
                "due": due.date().isoformat() if isinstance(due, datetime) else None,
                "days_overdue": (now - due).days if isinstance(due, datetime) and due < now else None,
            }
        return {
            "scope": str(year) if year else "all time",
            "currency": cur.get("currency_symbol", ""),
            "invoices_page": {k: {"count": len(v), "total_incl_tax": total(v)} for k, v in cards.items()},
            **by_customer,
            "rules": {
                "sent": "sent to the customer (status sent) and not yet paid",
                "shipment_notified": "shipping email sent and the invoice itself not sent",
                "approved": "status approved and no shipping email yet",
                "paid": "marked paid (a paid invoice is also on All)",
                "outstanding": "issued and not yet paid: status approved, sent or viewed (the customer opened it) and not "
                               "marked paid. That is the Sent card, unpaid Approved and Shipment notified invoices, and viewed "
                               "ones, which are on no card but All. Drafts are not counted.",
                "overdue": "outstanding invoices whose due date (set when the invoice is sent: the payment term after it) has "
                           "passed; an outstanding invoice with no due date is not overdue.",
            },
            "outstanding": {"count": len(unpaid), "total_incl_tax": total(unpaid)},
            "outstanding_invoices": [row(r) for r in listed],
            "overdue": {"count": len(overdue), "total_incl_tax": total(overdue)},
            "overdue_invoices": [row(r) for r in listed_overdue],
        }
    except Exception as e:  # noqa: BLE001
        logger.error(f"Error in get_customer_invoice_status_summary: {e}")
        return {"error": str(e)}


def get_zoho_invoice_sync_status(limit: int = 10) -> Dict[str, Any]:
    """Invoice sync to Zoho Books as the admin Zoho Integration page counts it: how many invoices are pending, synced and
    failed, and the failed ones with their error. Use for which invoices failed to sync to Zoho, Zoho sync errors, and how
    many invoices have synced.
    Args: limit (failed invoices to list, latest retry first; default 10, max 50)."""
    try:
        invoices = get_analytics_db()["invoices"]
        counts = {s: invoices.count_documents({"zoho_sync_status": s}) for s in ("pending", "synced", "failed")}
        failed = invoices.find({"zoho_sync_status": "failed"}, {"invoiceNumber": 1, "zoho_sync_error": 1, "zoho_sync_timestamp": 1,
                                                                 "zoho_sync_retry_count": 1}).sort("zoho_sync_last_retry_at", -1).limit(min(max(int(limit or 10), 1), 50))
        return {
            "instance": settings.INSTANCE_NAME,
            "page": "Admin > Zoho Integration, invoice sync",
            "invoice_sync": counts,
            "failed_invoices": [{"invoice": r.get("invoiceNumber"), "error": r.get("zoho_sync_error") or None, "last_attempt": r.get("zoho_sync_timestamp"),
                                 "retries": r.get("zoho_sync_retry_count") or 0} for r in failed],
            "rules": "Invoices by Zoho sync status, as the page counts them: every invoice starts pending until it syncs; invoices "
                     "deleted in Zoho are in none of the three counts. When failed is 0, no invoice has failed to sync: say so.",
        }
    except Exception as e:  # noqa: BLE001
        logger.error(f"Error in get_zoho_invoice_sync_status: {e}")
        return {"error": str(e)}


_BASE_REF = re.compile(r"(\d+[A-Za-z]+)")


def _reference_base(reference: str) -> Optional[str]:
    """The quotation base reference inside any of its spellings: "9GN", "S9GN V-0", "9GN-V-0", "S-PLS-1-856TS-V-0", "1003BA_Wheeled"."""
    m = _BASE_REF.search(reference or "")
    return m.group(1).upper() if m else None


def quotation_asked_for(reference: str, quotes: List[Dict[str, Any]], orders: List[Dict[str, Any]], order: Optional[Dict[str, Any]] = None) -> Optional[Dict[str, Any]]:
    """Which version of a quotation a reference is about, from its versions oldest first. An order stays on the version the
    customer ordered when the quotation is revised later, so: order (the one an invoice number or customer PO number led to)
    gives its own version; then the version named (9GN-V-0); then, for an order reference without one (S9GN), the version
    ordered last; else the latest."""
    named = re.search(r"\bV-?(\d+)", reference, re.I)
    if order:
        wanted = [q for q in quotes if q["_id"] == order.get("quoteId")]
    elif named:
        wanted = [q for q in quotes if int(_js_num(q.get("version"))) == int(named.group(1))]
    elif re.match(r"S-?\d", reference, re.I):
        ordered = {o.get("quoteId") for o in orders}
        wanted = [q for q in quotes if q["_id"] in ordered]
    else:
        wanted = []
    return (wanted or quotes or [None])[-1]


_ORDER_CARD_NAMES = {"in_progress": "In Progress", "hold": "Hold", "shipped": "Shipped", "delivered": "Delivered", "invoiced": "Invoiced",
                     "completed": "Completed", "issues": "Issues", "cancelled": "Cancelled"}
_INVOICE_CARD_NAMES = {"draft": "Draft", "approved": "Approved", "shipment_notified": "Shipment notified", "sent": "Sent (unpaid)", "paid": "Paid"}
_PO_CARD_NAMES = {"draft": "Draft", "awaiting_po_acceptance": "Awaiting PO acceptance", "order_processing": "Order processing", "shipped": "Shipped",
                  "billed": "Billed", "completed": "Completed", "issues": "Issues", "cancelled": "Cancelled"}


# The Sales Orders page labels each row by assigning its card names in this order, so the last one an order is on wins.
_ORDER_ROW_PRECEDENCE = ("Completed", "Issues", "Cancelled", "Delivered", "Shipped", "In Progress", "Hold")


def order_row_status(on_cards: List[str]) -> Optional[str]:
    """The single status the Sales Orders page shows for an order that is on these cards (None when it is on no card that labels a row)."""
    shown = None
    for name in _ORDER_ROW_PRECEDENCE:
        if name in on_cards:
            shown = name
    return shown


def _on_cards(cards: Dict[str, List[Dict[str, Any]]], names: Dict[str, str], record: Dict[str, Any]) -> List[str]:
    return [names[k] for k, rows in cards.items() if k in names and any(r is record for r in rows)]


def _day(d: Any) -> Optional[str]:
    return d.date().isoformat() if isinstance(d, datetime) else None


_MOST_PARTS_LISTED = 15


def part_name(p: Dict[str, Any]) -> Optional[str]:
    """What a line of a quotation, RFQ or supplier offer is called: its own name, else its file, else its description."""
    return p.get("linePartName") or p.get("partName") or (p.get("selectedFile") or {}).get("originalname") or p.get("description") or None


def parts_total(quote: Dict[str, Any], method: int) -> float:
    """The parts' price times quantity for one delivery option, as the quotation's own page adds it up. The total saved on
    the quotation (price1 to price3) stays 0 on some quotations whose parts are priced."""
    return sum(_js_num(p.get(f"price{method}")) * _js_num(p.get("Qty")) for p in quote.get("partsData") or [])


def _listed_parts(parts: Optional[List[Dict[str, Any]]], specs: Optional[List[Dict[str, str]]] = None) -> Dict[str, Any]:
    """How many parts a record has, and their names and quantities (with what part_specs gave for them)."""
    parts = parts or []
    return {"parts_count": len(parts), "parts": [
        {"part": part_name(p), "quantity": _js_num(_nullish(p.get("Qty"), p.get("qty"))),
         **(specs[i] if specs else {})} for i, p in enumerate(parts[:_MOST_PARTS_LISTED])]}


# What a quotation page shows of a part, by the field on its line: (collection, fields of the name, what it is).
_PART_SPECS = {"threeDTechnology": ("threedtechnologies", ("name",), "process"),
               "threeDMaterial": ("threedmaterials", ("name",), "material"),
               "threeDPostProcessing": ("threedpostprocessings", ("name",), "finish"),
               "cncMaterial": ("cnc_materials", ("cnc_material", "cnc_grade"), "material"),
               "cncSurfaceFinish": ("cnc_surface_finishes", ("cnc_surface_finish",), "finish"),
               "cncTolerance": ("cnc_tolerances", ("cnc_tolerance",), "tolerance"),
               "cncHeatTreatment": ("cnc_heat_treatments", ("cnc_heat_treatment",), "heat_treatment")}


def part_specs(make: Any, parts: List[Dict[str, Any]]) -> List[Dict[str, str]]:
    """Process, material, finish, tolerance and heat treatment of each part of a quotation, in order. They come from the
    part's line, as on the page: the calculation saved for a part keeps the ones it was made for when the line is changed."""
    specs: List[Dict[str, str]] = [{} for _ in parts]
    for field, (coll, names, what) in _PART_SPECS.items():
        ids = {p[field] for p in parts if p.get(field)}
        found = {d["_id"]: " - ".join(str(d[n]).strip() for n in names if d.get(n))
                 for d in make[coll].find({"_id": {"$in": list(ids)}}, dict.fromkeys(names, 1))} if ids else {}
        for spec, p in zip(specs, parts):
            if found.get(p.get(field)):
                spec[what] = found[p[field]]
    return specs


_MOST_COMMENTS = 5


def _full_name(person: Optional[Dict[str, Any]]) -> Optional[str]:
    return " ".join(filter(None, [(person or {}).get("firstName"), (person or {}).get("lastName")])) or None


def _latest_comments(record: Dict[str, Any]) -> List[Dict[str, Any]]:
    """The newest admin comments on a record, as its page lists them."""
    comments = sorted(record.get("adminComments") or [], key=lambda c: c.get("createdAt") or datetime.min, reverse=True)
    return [{"by": c.get("adminName"), "date": _day(c.get("createdAt")), "comment": (c.get("comment") or "")[:300]} for c in comments[:_MOST_COMMENTS]]


def _supplier_reply(offer: Dict[str, Any], supplier: Optional[str]) -> Dict[str, Any]:
    """One supplier asked on an RFQ: what they answered. The price and lead time are 0 in the record until they quote."""
    declined = bool(offer.get("isDeclined") or offer.get("isOfferDeclined"))
    return {"supplier": supplier, "reference": offer.get("supplierRFQRefId"), "status": offer.get("status"), "received": _day(offer.get("receivedDate")),
            "quoted": _day(offer.get("quoteSubmitDate")), "price": _js_num(offer.get("price")) or None, "lead_time_business_days": _js_num(offer.get("leadTime")) or None,
            "price_offered_to_supplier": _js_num(offer.get("offerPrice")) or None, "selected": bool(offer.get("isSelected")), "declined": declined,
            **({"decline_reason": ": ".join(filter(None, [offer.get("declineReason"), offer.get("declineDescription")])) or None} if declined else {})}


def trace_reference(reference: str, limit: int = 10) -> Dict[str, Any]:
    """
    Follow one reference through MAKE (quotation, order, invoices), the shop floor (MES jobs) and Supply Chain (supplier
    RFQs, purchase orders and bills), and say where it is now. Use this for any question about ONE order, quotation,
    project or job by its reference: "where is 9GN", "status of S9GN", "which customer is 25DA for", "customer PO number
    for S9GN", "has the invoice been raised for S9GN", "tracking link for S9GN", "delivery date on the PO for 16GN",
    "which supplier is doing 16GN", "when will 9GN finish", "which parts are in 9GN", "who is the sales owner of 9GN", "was 9GN sent", "which suppliers have quoted for 9GN". The reference can be the quotation reference (9GN), the order
    (S9GN V-0), the supplier PO or RFQ reference, an invoice number or the customer's PO number.

    Args:
        reference: The reference as the person wrote it.
        limit: Maximum number of records to list per stage (default 10).

    Returns:
        found, customer, quotation (versions; for the version asked for, the one ordered, or the latest, its sales owner, process, sent date, outcome,
        certifications, admin comments and parts), supplier_rfqs (status, parts, each supplier's reply with price and lead time), orders (page status, customer PO, the quotation version ordered, value, owners, hold reason, delivery, addresses, admin comments), invoices (page status,
        amounts, payment terms and date, shipped and delivered dates, carrier, tracking, and the lines each one shipped), mes_jobs (status, due date, quantities), supplier_pos (the sales_order the ERP links it to, null when it is linked to none, supplier, status, due_to_ship, shipped, or part_shipped when the rest is still to be shipped, approved and accepted dates, owner, shipping address, bills, parts) and
        where_it_is, a one-line summary of the furthest stage reached.
    """
    try:
        ref_in = (reference or "").strip()
        if not ref_in:
            return {"found": False, "error": "Give the reference (for example 9GN or S9GN V-0)."}
        make, sc, mes = get_analytics_db(), get_sc_analytics_db(), get_mes_analytics_db()
        cap = max(1, min(int(limit or 10), 25))
        base = _reference_base(ref_in)
        order = None
        if not base:  # not a quotation-style reference: an invoice number or the customer's PO number
            inv = make["invoices"].find_one({"invoiceNumber": {"$regex": "^" + re.escape(ref_in) + "$", "$options": "i"}})
            order = make["checkouts"].find_one({"_id": inv["salesOrderId"]}) if inv else make["checkouts"].find_one(
                {"purchaseOrderNumber": {"$regex": "^" + re.escape(ref_in) + "$", "$options": "i"}})
            quote = make["quotes"].find_one({"_id": order["quoteId"]}, {"RefId": 1}) if order else None
            base = _reference_base(quote.get("RefId") if quote else "")
        if not base:
            return {"found": False, "reference": ref_in, "note": "No quotation, order, invoice, job or purchase order matches this reference."}
        ref_rx = {"$regex": "^" + re.escape(base) + "$", "$options": "i"}
        quotes = list(make["quotes"].find({"RefId": ref_rx}).sort("version", 1))
        quote_ids = [q["_id"] for q in quotes]
        orders = list(make["checkouts"].aggregate([
            {"$match": {"quoteId": {"$in": quote_ids}}},
            {"$lookup": {"from": "invoices", "localField": "_id", "foreignField": "salesOrderId", "as": "inv"}},
            {"$lookup": {"from": "issues", "localField": "_id", "foreignField": "orderId", "as": "iss"}},
            {"$lookup": {"from": "quotes", "localField": "quoteId", "foreignField": "_id", "as": "quote"}},
            {"$lookup": {"from": "users", "localField": "userId", "foreignField": "_id", "as": "buyer"}},
        ])) if quote_ids else []
        order_ids = [o["_id"] for o in orders]
        order_refs = [o.get("RefId") for o in orders if o.get("RefId")]
        job_ids = [j.get("projectId") for o in orders for j in (o.get("mesIntegration") or {}).get("jobs") or [] if j.get("projectId")]
        jobs = list(mes["pl_projects"].find({"$or": [{"baseProjectId": ref_rx}, {"erpSalesOrderId": {"$in": order_refs}},
                                                      {"projectId": {"$in": job_ids}}]},
                                            {"projectId": 1, "partName": 1, "status": 1, "dueDate": 1, "totalQty": 1, "finalAcceptedQty": 1,
                                             "finalProducedQty": 1, "material": 1, "grade": 1, "priority": 1, "erpSalesOrderId": 1}).sort("projectId", 1))
        rfqs = list(sc["rfqoffers"].find({"$or": [{"quotationId": {"$in": [str(i) for i in quote_ids]}}, {"quotationRefId": {"$regex": "^" + re.escape(base) + "-V", "$options": "i"}}]},
                                         {"quotationRefId": 1, "rfqOfferStatus": 1, "projectName": 1, "partsData": 1}))
        offers = list(sc["supplierrfqoffers"].find({"rfqOfferId": {"$in": [r["_id"] for r in rfqs]}}, {"partsData": 0}))
        # A PO belongs to the order it is linked to (Associate SO; the id is stored as a string), whichever quotation it was raised from.
        pos = list(sc["purchaseorders"].aggregate([
            {"$match": {"$or": [{"supplierRfqOfferId": {"$in": [o["_id"] for o in offers]}}, {"salesOrderId": {"$in": [str(i) for i in order_ids]}}]}},
            {"$lookup": {"from": "bills", "localField": "_id", "foreignField": "purchaseOrderId", "as": "billsForOrder"}},
            {"$lookup": {"from": "supplierrfqoffers", "localField": "supplierRfqOfferId", "foreignField": "_id", "as": "supplierRfqOfferId"}},
            {"$unwind": {"path": "$supplierRfqOfferId", "preserveNullAndEmptyArrays": True}},
            {"$lookup": {"from": "suppliercompanies", "localField": "supplierId", "foreignField": "_id", "as": "supp"}},
        ])) if offers or order_ids else []
        linked_orders = {str(o["_id"]): o.get("RefId") for o in make["checkouts"].find(
            {"_id": {"$in": [ObjectId(p["salesOrderId"]) for p in pos if ObjectId.is_valid(p.get("salesOrderId") or "")]}}, {"RefId": 1})}
        pos.sort(key=lambda p: linked_orders.get(p.get("salesOrderId")) not in order_refs)  # this order's own first
        if not (quotes or orders or jobs or rfqs or pos):
            return {"found": False, "reference": ref_in, "note": "No quotation, order, invoice, job or purchase order matches this reference."}

        cards = classify_sales_orders([o for o in orders if o["buyer"] and o["quote"]])
        invoices = [i for o in orders for i in o["inv"]]
        inv_cards = classify_invoices(invoices)
        po_cards = classify_purchase_orders(pos)
        buyer = next((o["buyer"][0] for o in orders if o["buyer"]), None)
        if not buyer and quotes:
            buyer = make["users"].find_one({"_id": quotes[-1].get("userId")})
        company = make["companies"].find_one({"_id": buyer.get("companySiteId")}, {"companyName": 1, "taxes": 1, "taxes2": 1}) if buyer and buyer.get("companySiteId") else None
        cur = get_org_currency().get("currency_symbol", "")
        latest = quotes[-1] if quotes else None
        shown = quotation_asked_for(ref_in, quotes, orders, order)
        owner_ids = {str(r.get(f)) for r in [*orders, *pos, shown or {}] for f in ("adminOwnerId", "projectOwnerId") if ObjectId.is_valid(str(r.get(f)))}
        owners = {str(u["_id"]): _full_name(u) for u in make["users"].find(
            {"_id": {"$in": [ObjectId(i) for i in owner_ids]}}, {"firstName": 1, "lastName": 1})} if owner_ids else {}
        suppliers = {c["_id"]: c.get("companyName") for c in sc["suppliercompanies"].find(
            {"_id": {"$in": [o.get("supplierId") for o in offers]}}, {"companyName": 1})} if offers else {}

        def ordered_version(o):  # with its own parts when the details above them are another version's
            q = (o["quote"] or [{}])[0]
            return {"quotation_version": q.get("version"), **({} if q.get("_id") == shown["_id"] else _listed_parts(
                q.get("partsData"), part_specs(make, q.get("partsData") or [])))}

        def order_value(o):
            inc, ex = _order_values({**o, "quoteId": (o["quote"] or [{}])[0], "companyInfo": company})
            return {"value_incl_tax": round(inc, 2), "value_excl_tax": round(ex, 2)}

        def addr(a):
            a = a or {}
            return ", ".join(str(a[k]) for k in ("addressLineOne", "addressLineTwo", "city", "state", "postalCode", "country") if a.get(k)) or None

        out_orders = [{
            "order": o.get("RefId"), "customer_po": o.get("purchaseOrderNumber"), **ordered_version(o),
            "status_on_page": order_row_status(_on_cards(cards, _ORDER_CARD_NAMES, o)) or ("Invoiced" if "Invoiced" in _on_cards(cards, _ORDER_CARD_NAMES, o) else "Open"),
            "on_page_cards": _on_cards(cards, _ORDER_CARD_NAMES, o),
            "placed": _day(o.get("createdAt")), "customer_expected_delivery": _day(o.get("customerExpectedDeliveryDate")),
            "shipping_address": addr(o.get("shippingAddress")),
            "shipping_contact": _full_name(o.get("shippingAddress")), "billing_address": addr(o.get("billingAddress")),
            **order_value(o), "delivery_option": next((n.upper() for n, m in _DELIVERY_OPTIONS.items() if m == _js_num(o.get("quoteSelectedShipMethod"))), None),
            "sales_owner": owners.get(str(o.get("adminOwnerId"))), "project_owner": owners.get(str(o.get("projectOwnerId"))),
            "hold_reason": o.get("holdReason") or None, "admin_comments": _latest_comments(o),
        } for o in orders][:cap]
        # An invoice line names the order's part by its id in the quotation (partItemId = partsData[]._id).
        part_names = {str(p.get("_id")): part_name(p) for o in orders for q in o["quote"] for p in q.get("partsData") or []}
        out_invoices = [{
            "invoice": i.get("invoiceNumber"), "order": next((o.get("RefId") for o in orders if o["_id"] == i.get("salesOrderId")), None),
            "on_page_cards": _on_cards(inv_cards, _INVOICE_CARD_NAMES, i) or [str(i.get("status") or "")], "total_incl_tax": float(i.get("invoiceTotalAmount") or 0),
            "payment_terms_days": i.get("paymentTerm"), "due": _day(i.get("dueDate")), "paid": bool(i.get("isPaid")), "payment_date": _day(i.get("paymentDate")),
            "created": _day(i.get("createdAt")), "sent": _day(i.get("sentDate")), "shipped": _day(i.get("shippedDate")), "delivered": _day(i.get("deliveryDate")),
            "carrier": i.get("shippingCarrier"), "tracking_link": i.get("deliveryTrackingLink"), "tracking_status": i.get("trackingStatus"),
            "lines": [{"part": part_names.get(str(ln.get("partItemId"))), "shipped_qty": ln.get("shippedQty")} for ln in i.get("partsData") or []],
        } for i in invoices][:cap]
        out_jobs = [{
            "job": j.get("projectId"), "part": j.get("partName"), "status": j.get("status"), "due": _day(j.get("dueDate")), "priority": j.get("priority"),
            "quantity": j.get("totalQty"), "accepted_qty": j.get("finalAcceptedQty"), "produced_qty": j.get("finalProducedQty"),
            "material": j.get("material"), "grade": j.get("grade"),
        } for j in jobs][:cap]
        def shipment(p):  # a PO shipped in part is never called shipped
            day = _day(po_shipped_date(p, [b.get("shippedDate") for b in p.get("billsForOrder") or []]))
            return {"shipped": None, "part_shipped": day, "rest_to_ship": "still to be shipped"} if day and _po_quantities_left(p) else {"shipped": day}

        out_pos = [{
            "purchase_order": p.get("pORefId"), "sales_order": linked_orders.get(p.get("salesOrderId")), "supplier": (p.get("supp") or [{}])[0].get("companyName"), "status": p.get("status"),
            "on_page_cards": _on_cards(po_cards, _PO_CARD_NAMES, p), "amount": float(p.get("totalAmount") or 0), "created": _day(p.get("createdAt")),
            "due_to_ship": _day(po_due_date(p, (p.get("supplierRfqOfferId") or {}).get("leadTime"))),
            "delivery_date": _day(p.get("deliveryDate")), **shipment(p),
            "approved": _day(p.get("poApprovedDate")), "accepted_by_supplier": _day(p.get("poAcceptanceDate")),
            "owner": owners.get(str(p.get("adminOwnerId"))), "shipping_address": addr(p.get("shippingAddress")),
            "bills": [{"bill": b.get("supplierBillNumber") or b.get("billNumber"), "status": b.get("status"), "shipped": _day(_parse_dt(b.get("shippedDate")))} for b in p.get("billsForOrder") or []][:5],
            **_listed_parts([x for x in (p.get("supplierRfqOfferId") or {}).get("partsData") or [] if x.get("isPartSelected") is not False and not x.get("isDeleted")]),
        } for p in pos][:cap]
        stages = []
        if latest:
            stages.append(f"quotation {latest.get('RefId')} version {latest.get('version')}" + (" (ordered)" if latest.get("myorders") else ""))
        if out_orders:
            stages.append("order " + ", ".join(f"{x['order']} ({x['status_on_page']})" for x in out_orders[:3]))
        if out_invoices:
            stages.append("invoice " + ", ".join(f"{x['invoice']} ({'/'.join(x['on_page_cards'])})" for x in out_invoices[:3]))
        if out_jobs:
            stages.append("shop floor " + ", ".join(f"{x['job']} ({x['status']})" for x in out_jobs[:3]))
        if out_pos:
            stages.append("supplier PO " + ", ".join(f"{x['purchase_order']} ({x['status']})" for x in out_pos[:3]))
        return {
            "found": True, "reference": ref_in, "base_reference": base, "currency": cur,
            "customer": {"name": _full_name(buyer), "email": buyer.get("email"), "company": (company or {}).get("companyName")} if buyer else None,
            "quotation": {"versions": [{"version": q.get("version"), "project": q.get("projectName"), "created": _day(q.get("quoteCreatedAt")),
                                         "ordered": bool(q.get("myorders")), "cancelled": bool(q.get("isCancelled")), "value": round(_js_num(q.get("price1")) or parts_total(q, 1), 2)}
                          for q in quotes][-cap:], "details_of_version": shown.get("version"),
                          "sales_owner": owners.get(str(shown.get("adminOwnerId"))), "process": _PROCESS_NAMES.get(_js_num(shown.get("selectedProcess"))),
                          "sent_to_customer": bool(shown.get("isSent")), "sent_date": _day(shown.get("quotationSentDate")),
                          "outcome": {k: shown.get(f) or None for k, f in (
                              ("result", "quotationOutcome"), ("reason", "quotationOutcomeReason"), ("remarks", "quotationOutcomeRemarks"))},
                          "certifications": [c.get("name") for c in shown.get("certifications") or []], "admin_comments": _latest_comments(shown),
                          **_listed_parts(shown.get("partsData"), part_specs(make, shown.get("partsData") or []))} if quotes else None,
            "supplier_rfqs": [{"rfq": r.get("quotationRefId"), "status": r.get("rfqOfferStatus"), **_listed_parts(r.get("partsData")),
                               "supplier_replies": [_supplier_reply(o, suppliers.get(o.get("supplierId"))) for o in offers if o.get("rfqOfferId") == r["_id"]]} for r in rfqs][:cap],
            "orders": out_orders, "invoices": out_invoices, "mes_jobs": out_jobs, "supplier_pos": out_pos,
            "counts": {"orders": len(orders), "invoices": len(invoices), "mes_jobs": len(jobs), "supplier_pos": len(pos)},
            "where_it_is": "; ".join(stages),
            "note": "The quotation's details and parts are those of details_of_version. An order is for its own quotation_version: when that is another version, its parts are listed with the order, and the quotation's other details are not that order's; say which version you give. Say yes or no, never true or false. "
                    "status_on_page is the status the Sales Orders page shows for the order; on_page_cards lists every card the record is counted on (an order can be on In Progress and Invoiced at once). A missing stage means no record exists there yet. "
                    f"parts lists the first {_MOST_PARTS_LISTED} of parts_count; prices per part are in get_quotation_price_breakdown. A field that is null or an empty list is not set on the record: say so. "
                    f"Never say a record has none of something this result has no field for: say you cannot see it. admin_comments are the newest {_MOST_COMMENTS}. A quoted date on a supplier reply means they sent a price. "
                    "A line shipped on its invoice's shipped date: asked when lines shipped, list each invoice's lines (part and shipped_qty) with that date; an invoice with no shipped date has not been marked shipped.",
        }
    except Exception as e:  # noqa: BLE001
        logger.error(f"Error in trace_reference: {e}")
        return {"found": False, "error": str(e)}


def _js_num(v: Any) -> float:
    """JavaScript's Number(v) || 0 for the values these records hold (numbers, numeric strings, None, missing)."""
    if v is None or isinstance(v, bool):
        return float(v or 0)
    if isinstance(v, (int, float)):
        return 0.0 if v != v else float(v)
    if isinstance(v, str):
        try:
            x = float(v.strip()) if v.strip() else 0.0
        except ValueError:
            return 0.0
        return 0.0 if x != x else x
    try:
        return float(v)  # Decimal128, Int64 and the like
    except (TypeError, ValueError):
        return 0.0


def _js_truthy(v: Any) -> bool:
    return not (v is None or v is False or v == 0 or v == "" or v != v)


def _nullish(*vals: Any) -> Any:
    """JavaScript's a ?? b ?? c: the first value that is not null or missing."""
    for v in vals:
        if v is not None:
            return v
    return None


def _js_tax_amount(price: Any, pct: Any) -> float:
    """The ERP's calculateTaxAmount."""
    if not _js_truthy(price) or not _js_truthy(pct):
        return 0.0
    return _js_num(price) * _js_num(pct) / 100


def _js_total_tax(quote: Dict[str, Any], price_index: Any, tax_index: int, cert: Any, shipping: Any) -> float:
    """The ERP's calculateTotalTaxByTaxIndex: tax on the parts, the certification cost and the shipping."""
    if not quote or not _js_truthy(price_index) or not tax_index:
        return 0.0
    parts_tax = sum(_js_tax_amount(_js_num(p.get(f"price{price_index}")), _js_num(p.get(f"tax{tax_index}"))) * _js_num(p.get("Qty"))
                    for p in (quote.get("partsData") or []))
    cert_base = _nullish(cert, quote.get("orderCertificationsCost"), 0)
    ship_base = _nullish(shipping, quote.get(f"shippingCharge{price_index}"), 0)
    return (parts_tax + _js_tax_amount(cert_base, _js_num(quote.get(f"certificationTax{tax_index}")))
            + _js_tax_amount(ship_base, _js_num(quote.get(f"shippingTax{tax_index}"))))


def erp_order_total(quote: Dict[str, Any], ship_method: Any, tax_count: int, cert: Any, shipping: Any) -> float:
    """An order's value the way the ERP Spend Dashboard counts it (calculateQuoteTotalByShipMethodByPercentageValue): parts at the
    chosen ship method price times quantity, plus shipping, certification cost and, when tax_count > 0, each tax applied to
    parts, certification and shipping. tax_count is how many of the company's taxes are above zero (0 for the ex-tax value)."""
    quote = quote or {}
    certification = _nullish(cert, quote.get("orderCertificationsCost"), 0)
    ship = _nullish(shipping, quote.get(f"shippingCharge{ship_method}"), 0)
    parts = quote.get("partsData")
    if parts is not None:
        price = sum(_js_num(p.get(f"price{ship_method}")) * _js_num(p.get("Qty")) for p in parts)
    else:
        price = _nullish(quote.get(f"price{ship_method}"), 0)
    if not _js_truthy(price):
        return 0.0
    total_tax = sum(_js_total_tax(quote, ship_method, i + 1, certification, ship) for i in range(tax_count))
    return _js_num(price) + _js_num(ship) + _js_num(certification) + total_tax


def _order_values(row: Dict[str, Any]) -> Tuple[float, float]:
    """(value including tax, value excluding tax) of one joined order row."""
    co = row.get("companyInfo") or {}
    tax_count = sum(1 for t in (co.get("taxes"), co.get("taxes2")) if _js_num(t) > 0)
    method = row.get("quoteSelectedShipMethod")
    args = (row.get("quoteId"), method)
    return (erp_order_total(*args, tax_count, row.get("orderCertificationsCost"), row.get("shippingCharge")),
            erp_order_total(*args, 0, row.get("orderCertificationsCost"), row.get("shippingCharge")))


def _po_cost(po: Dict[str, Any], offer: Optional[Dict[str, Any]], ex_tax: bool) -> float:
    """The Spend Dashboard's calculatePoAmount: the PO total, or the selected parts' total plus adjustment when that is not larger."""
    parts = [p for p in ((offer or {}).get("partsData") or []) if p.get("isPartSelected") is not False and not p.get("isDeleted")]
    base = _js_num(po.get("totalAmount"))
    if parts:
        calc = sum(_js_num(p.get("price")) * _js_num(p.get("qty")) for p in parts) + _js_num(po.get("adjustmentValue"))
        if 0 < calc <= base:
            base = calc
    return base if ex_tax else _js_num(po.get("totalAmount"))


def spend_summary(rows: List[Dict[str, Any]], prev_rows: Optional[List[Dict[str, Any]]] = None) -> Dict[str, Any]:
    """Spend by customer, monthly trend and totals from joined order rows, as getYtdSpendData builds them."""
    customers: Dict[str, Dict[str, Any]] = {}
    trend: Dict[str, Dict[str, Any]] = {}
    for row in rows:
        inc, ex = _order_values(row)
        co = row.get("companyInfo") or {}
        key = str(co["_id"]) if co.get("_id") else "individual"
        c = customers.setdefault(key, {"company": co.get("companyName") or "Individual Customer", "has_company": bool(co.get("_id")),
                                       "spend_ex_tax": 0.0, "spend_inc_tax": 0.0, "orders": 0})
        c["spend_ex_tax"] += ex
        c["spend_inc_tax"] += inc
        c["orders"] += 1
        d = row["createdAt"]
        t = trend.setdefault(f"{d.year}-{d.month:02d}", {"month": f"{d.year}-{d.month:02d}", "spend_ex_tax": 0.0, "spend_inc_tax": 0.0, "orders": 0})
        t["spend_ex_tax"] += ex
        t["spend_inc_tax"] += inc
        t["orders"] += 1
    ordered = sorted(customers.values(), key=lambda c: -c["spend_ex_tax"])
    ex_total = sum(c["spend_ex_tax"] for c in ordered)
    inc_total = sum(c["spend_inc_tax"] for c in ordered)
    out = {"spend_ex_tax": ex_total, "spend_inc_tax": inc_total, "orders": sum(c["orders"] for c in ordered),
           "active_customers": sum(1 for c in ordered if c["has_company"]), "by_customer": ordered,
           "trend": sorted(trend.values(), key=lambda t: t["month"])}
    if prev_rows is not None:
        pe = sum(_order_values(r)[1] for r in prev_rows)
        pi = sum(_order_values(r)[0] for r in prev_rows)
        out["change_percent_ex_tax"] = (ex_total - pe) / pe * 100 if pe > 0 else (100.0 if ex_total > 0 else 0.0)
        out["change_percent_inc_tax"] = (inc_total - pi) / pi * 100 if pi > 0 else (100.0 if inc_total > 0 else 0.0)
    return out


def gross_profit_rows(rows: List[Dict[str, Any]], expenses: List[Dict[str, Any]], pos: List[Dict[str, Any]],
                      offers: Dict[str, Dict[str, Any]], ex_tax: bool = True) -> List[Dict[str, Any]]:
    """Gross profit per customer as the Spend Dashboard shows it: order value less supplier purchase orders, external process
    and logistics expenses. Percentage is of order value."""
    by_so: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
    for e in expenses:
        by_so[str(e.get("salesOrderId"))].append(e)
    po_by_so: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
    for p in pos:
        if p.get("salesOrderId"):
            po_by_so[str(p["salesOrderId"])].append(p)
    customers: Dict[str, Dict[str, Any]] = {}
    for row in rows:
        inc, ex = _order_values(row)
        co = row.get("companyInfo") or {}
        key = str(co["_id"]) if co.get("_id") else "individual"
        c = customers.setdefault(key, {"company": co.get("companyName") or "Individual Customer", "orders": 0, "so_ex": 0.0, "so_inc": 0.0,
                                       "ep_ex": 0.0, "ep_inc": 0.0, "log_ex": 0.0, "log_inc": 0.0, "po": 0.0, "so_ids": []})
        so = str(row["_id"])
        for e in by_so.get(so, []):
            amt = _js_num(e.get("amount"))
            amt_tax = _js_num(e.get("amountWithTax")) or amt
            if e.get("expenseCategory") == "EXTERNAL_PROCESS":
                c["ep_ex"] += amt
                c["ep_inc"] += amt_tax
            elif e.get("expenseCategory") == "LOGISTICS":
                c["log_ex"] += amt
                c["log_inc"] += amt_tax
        for p in po_by_so.get(so, []):
            c["po"] += _po_cost(p, offers.get(str(p.get("supplierRfqOfferId"))), ex_tax)
        c["so_ex"] += ex
        c["so_inc"] += inc
        c["orders"] += 1
    out = []
    for c in sorted(customers.values(), key=lambda c: -c["so_ex"]):
        so_v, ep, lg = (c["so_ex"], c["ep_ex"], c["log_ex"]) if ex_tax else (c["so_inc"], c["ep_inc"], c["log_inc"])
        cost = c["po"] + ep + lg
        out.append({"company": c["company"], "orders": c["orders"], "order_value": so_v, "supplier_po_cost": c["po"], "external_process_cost": ep,
                    "logistics_cost": lg, "total_cost": cost, "gross_profit": so_v - cost, "gross_profit_percent": (so_v - cost) / so_v * 100 if so_v > 0 else 0.0})
    return out


_SPEND_JOINS = [
    {"$lookup": {"from": "users", "localField": "userId", "foreignField": "_id", "as": "userId"}}, {"$unwind": "$userId"},
    {"$lookup": {"from": "companies", "localField": "userId.companySiteId", "foreignField": "_id", "as": "companyInfo"}},
    {"$unwind": {"path": "$companyInfo", "preserveNullAndEmptyArrays": True}},
    {"$lookup": {"from": "quotes", "localField": "quoteId", "foreignField": "_id", "as": "quoteId"}}, {"$unwind": "$quoteId"},
]


def _spend_rows(db, date_cond: Dict[str, Any], company_id: Any, process: Optional[int]) -> List[Dict[str, Any]]:
    match: Dict[str, Any] = {"status": {"$nin": ["cancelled", "refunded"]}}
    if date_cond:
        match["createdAt"] = date_cond
    pipeline: List[Dict[str, Any]] = [{"$match": match}, *_SPEND_JOINS]
    post: Dict[str, Any] = {}
    if company_id is not None:
        post["companyInfo._id"] = company_id
    if process is not None:
        post["quoteId.selectedProcess"] = process
    if post:
        pipeline.append({"$match": post})
    return list(db["checkouts"].aggregate(pipeline))


def _year_earlier(d: datetime) -> datetime:
    """The same date a year earlier, as the dashboard's setFullYear(year - 1) gives it (29 February becomes 1 March)."""
    try:
        return d.replace(year=d.year - 1)
    except ValueError:
        return d.replace(year=d.year - 1, month=3, day=1)


def _day_start(s: Optional[str]) -> Optional[datetime]:
    return datetime.strptime(s.strip()[:10], "%Y-%m-%d") if s and s.strip() else None


def get_spend_and_margin_report(start_date: Optional[str] = None, end_date: Optional[str] = None, company: Optional[str] = None,
                                process: Optional[int] = None, compare: str = "previous", top_n: int = 10) -> Dict[str, Any]:
    """
    The ERP Spend Dashboard: customer spend (order value, with and without tax), the monthly trend, the change against the previous
    period, and gross profit per customer (order value less supplier purchase orders, external process and logistics expenses).
    Use for "total sales / spend this year", "customer spend", "top customers by order value", "how much did <customer> spend",
    "gross profit", "margin", "GP %", "which customer is least profitable", "logistics cost", "external process cost". An order's value
    is the full total (parts, shipping, certification and tax) like the dashboard, not the quote price. Never work these out yourself.

    Args:
        start_date: 'YYYY-MM-DD'. Default is 1 January of this year (the dashboard's default).
        end_date: 'YYYY-MM-DD'. Default is today.
        company: Part of a customer company name.
        process: The manufacturing process number the quote was made for (the dashboard's process filter).
        compare: 'previous' (the period just before) or 'year' (the same dates a year earlier) for the change figure.
        top_n: Customers to list (default 10).
    """
    try:
        db = get_analytics_db()
        curr = get_org_currency()
        today = datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0)
        start, end = _day_start(start_date) or datetime(today.year, 1, 1), _day_start(end_date) or today
        company_id, note = None, None
        if company and company.strip():
            hit = db["companies"].find_one({"companyName": {"$regex": re.escape(company.strip()), "$options": "i"}}, {"_id": 1, "companyName": 1})
            if hit:
                company_id = hit["_id"]
            else:
                note = f"No customer company matches '{company}'."
        if note:
            return {"note": note, "period": f"{start:%Y-%m-%d} to {end:%Y-%m-%d}"}
        # The dashboard's spend figures stop at the end date's midnight; its gross profit table includes the end date's whole day.
        spend_rows = _spend_rows(db, {"$gte": start, "$lte": end}, company_id, process)
        span = end - start
        if compare == "year":
            prev_start, prev_end = _year_earlier(start), _year_earlier(end)
        else:
            prev_start, prev_end = start - span, start
        prev_rows = _spend_rows(db, {"$gte": prev_start, "$lte": prev_end}, company_id, process)
        spend = spend_summary(spend_rows, prev_rows)
        gp_orders = _spend_rows(db, {"$gte": start, "$lt": end + timedelta(days=1)}, company_id, process)
        ids = [r["_id"] for r in gp_orders]
        expenses = list(db["sales_order_expenses"].find({"salesOrderId": {"$in": ids}}, {"salesOrderId": 1, "expenseCategory": 1, "amount": 1, "amountWithTax": 1}))
        sc = get_sc_analytics_db()
        # Supply Chain stores a purchase order's salesOrderId as a string (its model says String), so ask with strings.
        pos = list(sc["purchaseorders"].find({"salesOrderId": {"$in": [str(i) for i in ids]}}, {"salesOrderId": 1, "totalAmount": 1, "adjustmentValue": 1, "supplierRfqOfferId": 1})) if ids else []
        offers = {str(o["_id"]): o for o in sc["supplierrfqoffers"].find({"_id": {"$in": [p.get("supplierRfqOfferId") for p in pos if p.get("supplierRfqOfferId")]}}, {"partsData": 1})} if pos else {}
        gp_ex = gross_profit_rows(gp_orders, expenses, pos, offers, True)
        gp_inc = gross_profit_rows(gp_orders, expenses, pos, offers, False)

        def totals(rows: List[Dict[str, Any]]) -> Dict[str, Any]:
            v, c = sum(r["order_value"] for r in rows), sum(r["total_cost"] for r in rows)
            return {"order_value": v, "supplier_po_cost": sum(r["supplier_po_cost"] for r in rows), "external_process_cost": sum(r["external_process_cost"] for r in rows),
                    "logistics_cost": sum(r["logistics_cost"] for r in rows), "total_cost": c, "gross_profit": v - c, "gross_profit_percent": (v - c) / v * 100 if v > 0 else 0.0}

        r2 = lambda x: round(x, 2)  # noqa: E731
        cap = max(1, min(int(top_n or 10), 50))
        return serialize_mongo({
            "instance": "MAKE", "source_database": "MAKE", "currency": curr, "period": f"{start:%Y-%m-%d} to {end:%Y-%m-%d}", "compared_with": f"{prev_start:%Y-%m-%d} to {prev_end:%Y-%m-%d}",
            "spend": {"orders": spend["orders"], "active_customers": spend["active_customers"], "spend_ex_tax": r2(spend["spend_ex_tax"]), "spend_inc_tax": r2(spend["spend_inc_tax"]),
                      "average_order_ex_tax": r2(spend["spend_ex_tax"] / spend["orders"]) if spend["orders"] else 0,
                      "change_percent_ex_tax": r2(spend["change_percent_ex_tax"]), "change_percent_inc_tax": r2(spend["change_percent_inc_tax"]),
                      "previous_period_orders": len(prev_rows), "previous_period_spend_ex_tax": r2(sum(_order_values(r)[1] for r in prev_rows)),
                      "change_note": ("The previous period had no spend, so the dashboard shows 100%; that is not real growth, say there is nothing to compare with."
                                      if not sum(_order_values(r)[1] for r in prev_rows) and spend["spend_ex_tax"] > 0 else None)},
            "top_customers": [{"company": c["company"], "orders": c["orders"], "spend_ex_tax": r2(c["spend_ex_tax"]), "spend_inc_tax": r2(c["spend_inc_tax"])} for c in spend["by_customer"][:cap]],
            "monthly_trend": [{"month": t["month"], "orders": t["orders"], "spend_ex_tax": r2(t["spend_ex_tax"]), "spend_inc_tax": r2(t["spend_inc_tax"])} for t in spend["trend"]],
            "gross_profit": {"ex_tax": {k: r2(v) for k, v in totals(gp_ex).items()}, "inc_tax": {k: r2(v) for k, v in totals(gp_inc).items()},
                             "orders_in_gross_profit_table": len(gp_orders),
                             "by_customer": [{"company": a["company"], "orders": a["orders"],
                                              "ex_tax": {k: r2(v) for k, v in a.items() if k not in ("company", "orders")},
                                              "inc_tax": {k: r2(v) for k, v in b.items() if k not in ("company", "orders")}}
                                             for a, b in zip(gp_ex[:cap], gp_inc[:cap])]},
            "definition": "Order value = parts at the chosen ship method price x quantity + shipping + certification cost (+ each tax for the inc-tax figure), not the quote price. "
                          "Spend figures stop at the end date's midnight (the dashboard's own rule, so orders created on the end date are not in them); the gross profit table includes the "
                          "end date's whole day. Gross profit = order value - supplier purchase orders linked to the order (any status) - external process and logistics expenses; the "
                          "percentage is of order value. Cancelled and refunded orders are left out. HEADLINE FIGURES: for 'total sales', 'how many orders', 'average order value' and "
                          "'active customers' quote the `spend` block (the dashboard's cards); the gross_profit block's order_value and orders_in_gross_profit_table belong to the gross profit "
                          "table, which also includes orders created on the end date, so they can be slightly higher than the cards: use them only for gross profit, and say so if you show both. The gross_profit ex_tax and inc_tax blocks are the totals over ALL customers, with each "
                          "cost line (supplier_po_cost, external_process_cost, logistics_cost): quote those for any total. by_customer lists only the top customers, each with BOTH an ex_tax and an inc_tax "
                          "set of the same lines (like the dashboard's two views): a value in one of its rows is that customer's alone and must never be given as a total, and an ex_tax "
                          "value must never be shown as inc_tax or the other way round. supplier_po_cost is only the purchase orders; total_cost adds the external process and logistics lines to it.",
        })
    except Exception as e:  # noqa: BLE001
        logger.error(f"Error in get_spend_and_margin_report: {e}")
        return {"error": str(e)}


_MILESTONE_FIELDS = {"deliverable": 1, "startDate": 1, "endDate": 1, "status": 1, "criticality": 1, "completionDate": 1, "refId": "$orderData.RefId", "assignedEmail": 1}


def milestone_pipeline(now: datetime, status: Optional[str] = None, criticality: Optional[str] = None, order_ref: Optional[str] = None,
                       customer_po: Optional[str] = None, assigned_email: Optional[str] = None, start_date: Optional[str] = None,
                       end_date: Optional[str] = None, bucket: Optional[str] = None, page: int = 1, limit: int = 8) -> List[Dict[str, Any]]:
    """The ERP's getMilestoneAnalytics aggregation (helpers/milestoneHelper.js) as it runs for the Milestone Analytics dashboard."""
    match: Dict[str, Any] = {}
    if status:
        match["status"] = status
    if criticality:
        match["criticality"] = criticality
    if assigned_email:
        match["assignedEmail"] = assigned_email.strip().lower()
    if start_date or end_date:
        match["createdAt"] = {}
        if start_date:
            match["createdAt"]["$gte"] = datetime.strptime(start_date[:10], "%Y-%m-%d")
        if end_date:
            match["createdAt"]["$lte"] = datetime.strptime(end_date[:10], "%Y-%m-%d").replace(hour=23, minute=59, second=59, microsecond=999000)
    join = [{"$lookup": {"from": "checkouts", "localField": "salesOrderId", "foreignField": "_id", "as": "orderData"}}, {"$unwind": "$orderData"}]
    if order_ref:
        join.append({"$match": {"orderData.RefId": {"$regex": re.escape(order_ref), "$options": "i"}}})
    if customer_po:
        join.append({"$match": {"orderData.purchaseOrderNumber": {"$regex": re.escape(customer_po), "$options": "i"}}})
    if bucket:
        bm = dict(match)
        if bucket == "completed":
            bm["status"] = "Completed"
        elif bucket == "active":
            bm["status"] = "Active"
        elif bucket == "overdue":
            bm["status"] = "Active"
            bm["endDate"] = {"$lt": now}
        elif bucket == "critical":
            bm["criticality"] = "Critical"
        elif bucket == "cancelled":
            bm["status"] = "Cancelled"
        return [{"$match": bm}, *join, {"$facet": {"metadata": [{"$count": "total"}], "data": [
            {"$sort": {"endDate": 1}}, {"$skip": (page - 1) * limit}, {"$limit": limit}, {"$project": _MILESTONE_FIELDS}]}}]
    yes = lambda cond: {"$sum": {"$cond": [cond, 1, 0]}}  # noqa: E731
    return [{"$match": match}, *join, {"$facet": {
        "summary": [{"$group": {"_id": None, "total": {"$sum": 1}, "completed": yes({"$eq": ["$status", "Completed"]}), "active": yes({"$eq": ["$status", "Active"]}),
                                "cancelled": yes({"$eq": ["$status", "Cancelled"]}), "critical": yes({"$eq": ["$criticality", "Critical"]}),
                                "overdue": yes({"$and": [{"$eq": ["$status", "Active"]}, {"$lt": ["$endDate", now]}]})}}],
        "upcomingDeliverables": [{"$match": {"status": "Active", "endDate": {"$gte": now}}}, {"$sort": {"endDate": 1}}, {"$limit": 10}, {"$project": _MILESTONE_FIELDS}],
        "overdueMilestones": [{"$match": {"status": "Active", "endDate": {"$lt": now}}}, {"$sort": {"endDate": 1}}, {"$limit": 10}, {"$project": _MILESTONE_FIELDS}],
        "trends": [{"$match": {"status": "Completed"}}, {"$group": {"_id": {"$dateToString": {"format": "%Y-%m", "date": "$completionDate"}}, "count": {"$sum": 1}}},
                   {"$sort": {"_id": 1}}, {"$limit": 12}],
        "criticalityBreakdown": [{"$group": {"_id": "$criticality", "count": {"$sum": 1}}}, {"$sort": {"count": -1}}],
    }}]


_PROCESS_NAMES = {1: "CNC Machining", 2: "3D Printing", 3: "Sheet Metal Fabrication", 4: "Injection Molding/Casting", 5: "Complete Assembly",
                  6: "Vacuum Casting", 7: "Jigs and Fixtures", 8: "Off-the-shelf parts (OEM)", 11: "Others", 12: "Reverse Engineering"}
_DAY_MS = 86400000


def _change_percent(cur: float, prev: float) -> float:
    """The dashboard's change figure: against the previous period; 100 when there was nothing before and something now."""
    if prev > 0:
        return (cur - prev) / prev * 100
    return 100.0 if cur > 0 else 0.0


def _sent_quote_values(q: Dict[str, Any]) -> Tuple[float, float]:
    """(value including tax, value excluding tax) of a sent quote at ship method 1, as the sales conversion section values it."""
    co = q.get("companyInfo") or {}
    tax_count = sum(1 for t in (co.get("taxes"), co.get("taxes2")) if _js_num(t) > 0)
    shipping = q.get("shippingCharge1") or 0
    return (erp_order_total(q, 1, tax_count, q.get("orderCertificationsCost"), shipping) or 0.0,
            erp_order_total(q, 1, 0, q.get("orderCertificationsCost"), shipping) or 0.0)


def _conversion_side(quote_rows: List[Dict[str, Any]], order_rows: List[Dict[str, Any]]):
    customers: Dict[Any, Dict[str, Any]] = {}
    techs: Dict[Any, Dict[str, Any]] = {}

    def slot(table: Dict[Any, Dict[str, Any]], key: Any, name: str) -> Dict[str, Any]:
        return table.setdefault(key, {"name": name, "q_ex": 0.0, "q_inc": 0.0, "o_ex": 0.0, "o_inc": 0.0})

    for q in quote_rows:
        inc, ex = _sent_quote_values(q)
        co = q.get("companyInfo") or {}
        pid = q.get("selectedProcess") or 11
        for t in (slot(customers, str(co["_id"]) if co.get("_id") else "individual", co.get("companyName") or "Individual Customer"),
                  slot(techs, pid, _PROCESS_NAMES.get(pid, "Others"))):
            t["q_ex"] += ex
            t["q_inc"] += inc
    for o in order_rows:
        inc, ex = _order_values(o)
        co = o.get("companyInfo") or {}
        pid = (o.get("quoteId") or {}).get("selectedProcess") or 11
        for t in (slot(customers, str(co["_id"]) if co.get("_id") else "individual", co.get("companyName") or "Individual Customer"),
                  slot(techs, pid, _PROCESS_NAMES.get(pid, "Others"))):
            t["o_ex"] += ex
            t["o_inc"] += inc
    return customers, techs


def sales_conversion(quote_rows: List[Dict[str, Any]], order_rows: List[Dict[str, Any]], prev_quote_rows: Optional[List[Dict[str, Any]]] = None,
                     prev_order_rows: Optional[List[Dict[str, Any]]] = None) -> Dict[str, Any]:
    """The Spend Dashboard's Sales Conversion Ratio as getYtdConversionData builds it: sent quotes against sales orders, in total, by
    customer and by technology. quote_to_order is quotes / orders * 100 (the card, can exceed 100%); order_to_quote is orders / quotes * 100."""
    def row(t: Dict[str, Any]) -> Dict[str, Any]:
        return {"name": t["name"], "sent_quotes_ex_tax": t["q_ex"], "sent_quotes_inc_tax": t["q_inc"], "sales_orders_ex_tax": t["o_ex"], "sales_orders_inc_tax": t["o_inc"],
                "quote_to_order_ratio_ex_tax": t["q_ex"] / t["o_ex"] * 100 if t["o_ex"] > 0 else 0.0,
                "quote_to_order_ratio_inc_tax": t["q_inc"] / t["o_inc"] * 100 if t["o_inc"] > 0 else 0.0,
                "order_to_quote_ratio_ex_tax": t["o_ex"] / t["q_ex"] * 100 if t["q_ex"] > 0 else 0.0,
                "order_to_quote_ratio_inc_tax": t["o_inc"] / t["q_inc"] * 100 if t["q_inc"] > 0 else 0.0}

    customers, techs = _conversion_side(quote_rows, order_rows)
    by_customer = sorted((row(t) for t in customers.values()), key=lambda r: -r["sales_orders_ex_tax"])
    by_technology = sorted((row(t) for t in techs.values()), key=lambda r: -r["sales_orders_ex_tax"])
    totals = {"name": "Total", "q_ex": sum(t["q_ex"] for t in customers.values()), "q_inc": sum(t["q_inc"] for t in customers.values()),
              "o_ex": sum(t["o_ex"] for t in customers.values()), "o_inc": sum(t["o_inc"] for t in customers.values())}
    out = {"summary": row(totals), "by_customer": by_customer, "by_technology": by_technology}
    if prev_quote_rows is not None and prev_order_rows is not None:
        pc, _ = _conversion_side(prev_quote_rows, prev_order_rows)
        prev = row({"name": "Previous", "q_ex": sum(t["q_ex"] for t in pc.values()), "q_inc": sum(t["q_inc"] for t in pc.values()),
                    "o_ex": sum(t["o_ex"] for t in pc.values()), "o_inc": sum(t["o_inc"] for t in pc.values())})
        out["change_percent"] = {k: _change_percent(out["summary"][k], prev[k]) for k in (
            "quote_to_order_ratio_ex_tax", "quote_to_order_ratio_inc_tax", "order_to_quote_ratio_ex_tax", "order_to_quote_ratio_inc_tax")}
    return out


def _money(x: Any) -> float:
    return float(x) if isinstance(x, (int, float)) and not isinstance(x, bool) else 0.0


def purchase_spend_summary(po_rows: List[Dict[str, Any]], customer_of: Dict[str, str], prev_total: Optional[float] = None) -> Dict[str, Any]:
    """The Spend Dashboard's Purchase Spend as getYtdSpendData (Supply Chain) builds it: purchase order totals by supplier, by technology,
    by customer (a PO is linked to a customer through its quotation) and by month, with the summary cards."""
    suppliers: Dict[str, Dict[str, Any]] = {}
    techs: Dict[Any, Dict[str, Any]] = {}
    customers: Dict[str, Dict[str, Any]] = {}
    trend: Dict[str, Dict[str, Any]] = {}
    for r in po_rows:
        amount = _money(r.get("totalAmount"))
        sid = str(r.get("supplierId"))
        s = suppliers.setdefault(sid, {"name": r.get("companyName"), "spend": 0.0, "orders": 0})
        s["spend"] += amount
        s["orders"] += 1
        pid = r.get("selectedProcess")
        t = techs.setdefault(pid, {"name": _PROCESS_NAMES.get(pid, "Unknown Technology"), "spend": 0.0, "orders": 0})
        t["spend"] += amount
        t["orders"] += 1
        qid = str(r["quotationId"]) if r.get("quotationId") else ""
        cname = customer_of.get(qid) or "Individual Customer"
        c = customers.setdefault(cname, {"name": cname, "spend": 0.0, "orders": 0})
        c["spend"] += amount
        c["orders"] += 1
        d = r["createdAt"]
        m = trend.setdefault(f"{d.year}-{d.month:02d}", {"month": f"{d.year}-{d.month:02d}", "spend": 0.0, "orders": 0})
        m["spend"] += amount
        m["orders"] += 1

    def rows(table: Dict[Any, Dict[str, Any]]) -> List[Dict[str, Any]]:
        return [{"name": v["name"], "purchase_orders": v["orders"], "total_spend": v["spend"], "average_po_value": v["spend"] / v["orders"] if v["orders"] else 0.0}
                for v in sorted(table.values(), key=lambda v: -v["spend"])]

    total = sum(s["spend"] for s in suppliers.values())
    count = sum(s["orders"] for s in suppliers.values())
    summary = {"total_spend": total, "purchase_orders": count, "average_po_value": total / count if count else 0.0, "active_suppliers": len(suppliers)}
    if prev_total is not None:
        summary["change_percent"] = _change_percent(total, prev_total)
    return {"summary": summary, "by_supplier": rows(suppliers), "by_customer": rows(customers), "by_technology": rows(techs),
            "monthly_trend": [{"month": m["month"], "purchase_orders": m["orders"], "total_spend": m["spend"]} for m in sorted(trend.values(), key=lambda m: m["month"])]}


def _users_companies(user_key: str, as_name: str = "userInfo", company_as: str = "companyInfo") -> List[Dict[str, Any]]:
    return [{"$lookup": {"from": "users", "localField": user_key, "foreignField": "_id", "as": as_name}}, {"$unwind": f"${as_name}"},
            {"$lookup": {"from": "companies", "localField": f"{as_name}.companySiteId", "foreignField": "_id", "as": company_as}},
            {"$unwind": {"path": f"${company_as}", "preserveNullAndEmptyArrays": True}}]


def _sent_quote_rows(db, cond: Dict[str, Any], company_id: Any, process: Optional[int]) -> List[Dict[str, Any]]:
    pipeline: List[Dict[str, Any]] = [{"$match": {"$and": [{"isLogged": True}, {"isSent": True}, {"quoteCreatedAt": cond}]}}, *_users_companies("userId", "userId")]
    post: Dict[str, Any] = {}
    if company_id is not None:
        post["companyInfo._id"] = company_id
    if process is not None:
        post["selectedProcess"] = process
    if post:
        pipeline.append({"$match": post})
    return list(db["quotes"].aggregate(pipeline))


def _avg_days(coll, pipeline: List[Dict[str, Any]]) -> float:
    out = list(coll.aggregate(pipeline))
    return float(out[0].get("avgDays") or 0) if out else 0.0


def _days_between(end: str, start: Any) -> Dict[str, Any]:
    return {"$divide": [{"$max": [0, {"$subtract": [end, start]}]}, _DAY_MS]}


def _quote_turnaround_days(db, cond: Dict[str, Any], company_id: Any, process: Optional[int]) -> float:
    """Average days from a quote being created to being sent, over quotes sent in the period (getProcessTimingData)."""
    pipeline: List[Dict[str, Any]] = [{"$match": {"$and": [{"isSent": True}, {"quotationSentDate": {"$exists": True, "$ne": None}}, {"quoteCreatedAt": cond}]}}]
    post: Dict[str, Any] = {}
    if company_id is not None:
        post["companyInfo._id"] = company_id
    if process is not None:
        post["selectedProcess"] = process
    if post:
        pipeline += [*_users_companies("userId"), {"$match": post}]
    pipeline += [{"$project": {"daysToSent": _days_between("$quotationSentDate", "$quoteCreatedAt")}}, {"$group": {"_id": None, "avgDays": {"$avg": "$daysToSent"}}}]
    return _avg_days(db["quotes"], pipeline)


def _invoice_settlement_days(db, cond: Dict[str, Any], company_id: Any, process: Optional[int]) -> float:
    """Average days from a customer invoice being sent (or created) to being paid, over invoices paid and created in the period."""
    pipeline: List[Dict[str, Any]] = [{"$match": {"$and": [{"isPaid": True}, {"paymentDate": {"$exists": True, "$ne": None}}, {"createdAt": cond}]}}]
    post: Dict[str, Any] = {}
    if company_id is not None:
        post["companyInfo._id"] = company_id
    if process is not None:
        post["quoteInfo.selectedProcess"] = process
    if post:
        pipeline += [*_users_companies("userId"),
                     {"$lookup": {"from": "checkouts", "localField": "salesOrderId", "foreignField": "_id", "as": "soInfo"}},
                     {"$unwind": {"path": "$soInfo", "preserveNullAndEmptyArrays": True}},
                     {"$lookup": {"from": "quotes", "localField": "soInfo.quoteId", "foreignField": "_id", "as": "quoteInfo"}},
                     {"$unwind": {"path": "$quoteInfo", "preserveNullAndEmptyArrays": True}}, {"$match": post}]
    pipeline += [{"$project": {"daysToPay": _days_between("$paymentDate", {"$ifNull": ["$sentDate", "$createdAt"]})}},
                 {"$group": {"_id": None, "avgDays": {"$avg": "$daysToPay"}}}]
    return _avg_days(db["invoices"], pipeline)


_PO_JOINS = [
    {"$lookup": {"from": "supplierrfqoffers", "localField": "supplierRfqOfferId", "foreignField": "_id", "as": "supplierRfqOffer"}},
    {"$unwind": {"path": "$supplierRfqOffer", "preserveNullAndEmptyArrays": True}},
    {"$lookup": {"from": "rfqoffers", "localField": "supplierRfqOffer.rfqOfferId", "foreignField": "_id", "as": "rfqInfo"}},
    {"$unwind": {"path": "$rfqInfo", "preserveNullAndEmptyArrays": True}},
]


def _po_post_match(supplier_key: str, supplier_id: Any, process: Optional[int], quote_ids: Optional[List[Any]]) -> Dict[str, Any]:
    post: Dict[str, Any] = {}
    if supplier_id is not None:
        post[supplier_key] = supplier_id
    if process is not None:
        post["rfqInfo.selectedProcess"] = process
    if quote_ids is not None:
        post["rfqInfo.quotationId"] = {"$in": quote_ids}
    return post


def _purchase_order_rows(sc, cond: Dict[str, Any], supplier_id: Any, process: Optional[int], quote_ids: Optional[List[Any]]) -> List[Dict[str, Any]]:
    """Purchase orders that are not cancelled and were created in the period, each with its supplier company (a PO without one is not counted)."""
    pipeline: List[Dict[str, Any]] = [
        {"$match": {"$and": [{"status": {"$ne": "Cancelled"}}, {"createdAt": cond}]}},
        {"$lookup": {"from": "suppliercompanies", "localField": "supplierId", "foreignField": "_id", "as": "supplierInfo"}}, {"$unwind": "$supplierInfo"},
        *_PO_JOINS]
    post = _po_post_match("supplierInfo._id", supplier_id, process, quote_ids)
    if post:
        pipeline.append({"$match": post})
    pipeline.append({"$project": {"supplierId": "$supplierInfo._id", "companyName": "$supplierInfo.companyName", "selectedProcess": "$rfqInfo.selectedProcess",
                                  "quotationId": "$rfqInfo.quotationId", "createdAt": 1, "totalAmount": {"$ifNull": ["$totalAmount", 0]}}})
    return list(sc["purchaseorders"].aggregate(pipeline))


def _bill_settlement_days(sc, cond: Dict[str, Any], supplier_id: Any, process: Optional[int], quote_ids: Optional[List[Any]]) -> float:
    """Average days from a supplier bill being created to its remittance, over bills paid and created in the period."""
    pipeline: List[Dict[str, Any]] = [
        {"$match": {"$and": [{"isPaid": True}, {"remittanceDate": {"$exists": True, "$ne": None}}, {"createdAt": cond}]}},
        {"$lookup": {"from": "purchaseorders", "localField": "purchaseOrderId", "foreignField": "_id", "as": "poInfo"}}, {"$unwind": "$poInfo"},
        {"$lookup": {"from": "supplierrfqoffers", "localField": "poInfo.supplierRfqOfferId", "foreignField": "_id", "as": "supplierRfqOffer"}},
        {"$unwind": {"path": "$supplierRfqOffer", "preserveNullAndEmptyArrays": True}},
        {"$lookup": {"from": "rfqoffers", "localField": "supplierRfqOffer.rfqOfferId", "foreignField": "_id", "as": "rfqInfo"}},
        {"$unwind": {"path": "$rfqInfo", "preserveNullAndEmptyArrays": True}}]
    post = _po_post_match("supplierId", supplier_id, process, quote_ids)
    if post:
        pipeline.append({"$match": post})
    pipeline += [{"$project": {"daysToPay": _days_between("$remittanceDate", "$createdAt")}}, {"$group": {"_id": None, "avgDays": {"$avg": "$daysToPay"}}}]
    return _avg_days(sc["bills"], pipeline)


def get_spend_dashboard_sections(start_date: Optional[str] = None, end_date: Optional[str] = None, company: Optional[str] = None,
                                 supplier: Optional[str] = None, process: Optional[int] = None, compare: str = "previous", top_n: int = 10) -> Dict[str, Any]:
    """
    The other sections of the ERP Spend Dashboard: PURCHASE SPEND (total purchase spend, number of purchase orders, average PO value,
    active suppliers, top suppliers, by customer and by technology), the SALES CONVERSION RATIO (sent quotes value against sales orders
    value, by customer and by technology) and the PROCESS TIMING KPIs (quote turnaround days, invoice settlement days, bill settlement days).
    Use for "total purchase spend", "how many purchase orders", "average PO value", "active suppliers", "top suppliers by spend",
    "sales conversion", "quote to order ratio", "quote turnaround", "invoice settlement days", "bill settlement days", "how long do we take to
    pay suppliers / get paid". These are NOT the supplier bills or the purchase order summary tools: this tool counts the way the dashboard does.
    Never work these out yourself.

    Args:
        start_date: 'YYYY-MM-DD'. Default is 1 January of this year (the dashboard's default).
        end_date: 'YYYY-MM-DD'. Default is today.
        company: Part of a customer company name (the dashboard's customer filter).
        supplier: Part of a supplier company name (the dashboard's supplier filter).
        process: The manufacturing process number (the dashboard's process filter).
        compare: 'previous' (the period just before) or 'year' (the same dates a year earlier) for the change figures.
        top_n: Rows to list in each table (default 10).
    """
    try:
        db, sc = get_analytics_db(), get_sc_analytics_db()
        curr = get_org_currency()
        today = datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0)
        start, end = _day_start(start_date) or datetime(today.year, 1, 1), _day_start(end_date) or today
        company_id = supplier_id = None
        if company and company.strip():
            hit = db["companies"].find_one({"companyName": {"$regex": re.escape(company.strip()), "$options": "i"}}, {"_id": 1})
            if not hit:
                return {"note": f"No customer company matches '{company}'.", "period": f"{start:%Y-%m-%d} to {end:%Y-%m-%d}"}
            company_id = hit["_id"]
        if supplier and supplier.strip():
            hit = sc["suppliercompanies"].find_one({"companyName": {"$regex": re.escape(supplier.strip()), "$options": "i"}}, {"_id": 1})
            if not hit:
                return {"note": f"No supplier company matches '{supplier}'.", "period": f"{start:%Y-%m-%d} to {end:%Y-%m-%d}"}
            supplier_id = hit["_id"]
        span = end - start
        if compare == "year":
            prev_start, prev_end = _year_earlier(start), _year_earlier(end)
        else:
            prev_start, prev_end = start - span, start
        cur, prev = {"$gte": start, "$lte": end}, {"$gte": prev_start, "$lte": prev_end}

        # Purchase spend: with a customer filter the page passes the ids of that customer's quotes (a dummy id when it has none).
        quote_ids = None
        if company_id is not None:
            quote_ids = [q["_id"] for q in db["quotes"].aggregate([*_users_companies("userId"), {"$match": {"companyInfo._id": company_id}}, {"$project": {"_id": 1}}])] or [ObjectId("0" * 24)]
        pos = _purchase_order_rows(sc, cur, supplier_id, process, quote_ids)
        prev_pos = _purchase_order_rows(sc, prev, supplier_id, process, quote_ids)
        qids = list({r["quotationId"] for r in pos if r.get("quotationId")})
        customer_of = {str(q["_id"]): ((q.get("companyInfo") or {}).get("companyName") or "Individual Customer")
                       for q in db["quotes"].aggregate([{"$match": {"_id": {"$in": qids}}}, *_users_companies("userId")])} if qids else {}
        purchase = purchase_spend_summary(pos, customer_of, sum(_money(r.get("totalAmount")) for r in prev_pos))

        conversion = sales_conversion(_sent_quote_rows(db, cur, company_id, process), _spend_rows(db, cur, company_id, process),
                                      _sent_quote_rows(db, prev, company_id, process), _spend_rows(db, prev, company_id, process))

        quote_days, quote_days_prev = _quote_turnaround_days(db, cur, company_id, process), _quote_turnaround_days(db, prev, company_id, process)
        inv_days, inv_days_prev = _invoice_settlement_days(db, cur, company_id, process), _invoice_settlement_days(db, prev, company_id, process)
        bill_days, bill_days_prev = _bill_settlement_days(sc, cur, supplier_id, process, quote_ids), _bill_settlement_days(sc, prev, supplier_id, process, quote_ids)

        r2 = lambda x: round(x, 2)  # noqa: E731
        cap = max(1, min(int(top_n or 10), 100))

        def tidy(rows: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
            return [{k: (r2(v) if isinstance(v, float) else v) for k, v in r.items()} for r in rows[:cap]]

        def tidy_one(d: Dict[str, Any]) -> Dict[str, Any]:
            return {k: (r2(v) if isinstance(v, float) else v) for k, v in d.items()}

        return serialize_mongo({
            "instance": "MAKE", "source_database": "MAKE and Supply Chain", "currency": curr, "period": f"{start:%Y-%m-%d} to {end:%Y-%m-%d}",
            "compared_with": f"{prev_start:%Y-%m-%d} to {prev_end:%Y-%m-%d}",
            "purchase_spend": {"summary": tidy_one(purchase["summary"]), "suppliers_total": len(purchase["by_supplier"]), "by_supplier": tidy(purchase["by_supplier"]),
                               "by_customer": tidy(purchase["by_customer"]), "by_technology": tidy(purchase["by_technology"]), "monthly_trend": [tidy_one(m) for m in purchase["monthly_trend"]]},
            "sales_conversion": {"summary": tidy_one(conversion["summary"]), "change_percent": tidy_one(conversion.get("change_percent", {})),
                                 "by_customer": tidy(conversion["by_customer"]), "by_technology": tidy(conversion["by_technology"])},
            "process_timing": {"quote_turnaround_days": r2(quote_days), "invoice_settlement_days": r2(inv_days), "bill_settlement_days": r2(bill_days),
                               "previous_period": {"quote_turnaround_days": r2(quote_days_prev), "invoice_settlement_days": r2(inv_days_prev), "bill_settlement_days": r2(bill_days_prev)},
                               "change_percent": {"quote_turnaround": r2(_change_percent(quote_days, quote_days_prev)), "invoice_settlement": r2(_change_percent(inv_days, inv_days_prev)),
                                                  "bill_settlement": r2(_change_percent(bill_days, bill_days_prev))}},
            "definition": "PURCHASE SPEND = the totals of purchase orders (not cancelled) created in the period, whose supplier company exists; the dashboard labels every purchase "
                          "figure 'excluding tax', so call them that and never 'inc. tax'; it is NOT the supplier bills and "
                          "NOT the purchase order summary tool. Average PO value = total / number of purchase orders; active suppliers = suppliers with at least one such PO; by_customer "
                          "links a PO to a customer through its quotation. SALES CONVERSION: sent_quotes = quotes marked logged and sent, created in the period, valued at ship method 1; "
                          "sales_orders = the orders the spend dashboard counts. quote_to_order_ratio = sent quotes / sales orders x 100 (this is the dashboard's 'Sales Conversion "
                          "Ratio' card, e.g. 1046.8% = 10.47x, and it can exceed 100%); order_to_quote_ratio = orders / quotes x 100 (the 'Order / Quote Ratio (Standard)' column). When asked for the conversion ratio, give both: "
                          "the card's quote_to_order_ratio first, named as the card names it, then the order_to_quote_ratio. "
                          "PROCESS TIMING = average days from quote created to sent (quotes sent in the period), from invoice sent to paid (invoices paid and created in the period) and from "
                          "supplier bill created to remittance (bills paid and created in the period). Figures stop at the end date's midnight, like the spend figures. "
                          "Say which figure is with or without tax for the conversion values.",
        })
    except Exception as e:
        logger.error(f"Error in get_spend_dashboard_sections: {e}")
        return {"error": str(e), "instance": settings.INSTANCE_NAME}


def get_milestone_summary(status: Optional[str] = None, criticality: Optional[str] = None, order_ref: Optional[str] = None, customer_po: Optional[str] = None,
                          assigned_email: Optional[str] = None, start_date: Optional[str] = None, end_date: Optional[str] = None,
                          bucket: Optional[str] = None, limit: int = 10) -> Dict[str, Any]:
    """
    The ERP Milestone Analytics dashboard: how many sales order milestones are total, completed, active, cancelled, critical and
    overdue, the next deliverables due, the overdue ones, milestones completed per month and the split by criticality.
    Use for "how many milestones are overdue", "which deliverables are due next", "critical milestones", "milestones for order 9GN",
    "what is <person> assigned", "milestones completed per month". Overdue means Active and past its end date. Do not count milestones yourself.

    Args:
        status: 'Active', 'Completed' or 'Cancelled' (limits every figure, like the dashboard filter).
        criticality: 'Low', 'Medium', 'High' or 'Critical'.
        order_ref: Part of the sales order reference (the order's RefId, such as 'S8GN').
        customer_po: Part of the customer's purchase order number.
        assigned_email: The assignee's email address.
        start_date / end_date: 'YYYY-MM-DD' filter on when the milestone was created. With neither given the tool uses the dashboard's
            default, the last 180 days up to today (the figures then match the screen); for all time pass start_date='2000-01-01'.
        bucket: 'completed', 'active', 'overdue', 'critical' or 'cancelled' to list that group's milestones, earliest end date first.
            'active' includes the overdue ones, so never use it for "due next": the default call's next_due list is the upcoming ones.
        limit: Milestones to list for a bucket (default 10, at most 50).
    """
    try:
        db = get_analytics_db()
        now = datetime.utcnow()
        cap = max(1, min(int(limit or 10), 50))
        defaulted = not start_date and not end_date
        if defaulted:  # the dashboard opens on the last 180 days (created date), so its cards cover only those
            start_date, end_date = (now - timedelta(days=180)).strftime("%Y-%m-%d"), now.strftime("%Y-%m-%d")
        window = f"{start_date or 'the beginning'} to {end_date or 'today'}" + (" (the dashboard's default: the last 180 days by created date)" if defaulted else "")
        pipeline = milestone_pipeline(now, status, criticality, order_ref, customer_po, assigned_email, start_date, end_date, bucket, 1, cap)
        res = list(db["milestones"].aggregate(pipeline))
        first = res[0] if res else {}

        def row(m: Dict[str, Any]) -> Dict[str, Any]:
            return {"order": m.get("refId"), "deliverable": m.get("deliverable"), "status": m.get("status"), "criticality": m.get("criticality"),
                    "start": m.get("startDate"), "due": m.get("endDate"), "completed": m.get("completionDate"), "assigned_to": m.get("assignedEmail")}
        note = "Overdue = status Active and end date before now. Counts are of milestones on orders that still exist."
        if bucket:
            total = (first.get("metadata") or [{}])[0].get("total", 0) if first else 0
            return serialize_mongo({"instance": "MAKE", "source_database": "MAKE", "created_between": window, "bucket": bucket, "total": total, "milestones": [row(m) for m in first.get("data", [])], "note": note})
        summary = (first.get("summary") or [{}])[0] if first else {}
        zero = {"total": 0, "completed": 0, "active": 0, "cancelled": 0, "critical": 0, "overdue": 0}
        return serialize_mongo({
            "instance": "MAKE", "source_database": "MAKE", "created_between": window, "summary": {**zero, **{k: v for k, v in summary.items() if k != "_id"}},
            "next_due": [row(m) for m in first.get("upcomingDeliverables", [])], "next_due_count": len(first.get("upcomingDeliverables", [])),
            "overdue": [row(m) for m in first.get("overdueMilestones", [])],
            "completed_per_month": [{"month": t["_id"], "completed": t["count"]} for t in first.get("trends", [])],
            "by_criticality": [{"criticality": t["_id"], "count": t["count"]} for t in first.get("criticalityBreakdown", [])],
            "note": note + " next_due only lists Active milestones whose end date is today or later: when next_due_count is 0 nothing is upcoming, and Active milestones past their end date are overdue, not due next. The next due and overdue lists, and the monthly completions, ignore the status filter, as on the dashboard; completions per month show the first 12 months with any.",
        })
    except Exception as e:  # noqa: BLE001
        logger.error(f"Error in get_milestone_summary: {e}")
        return {"error": str(e)}


def get_customer_order_rankings(
    year: Optional[int] = None,
    top_n: int = 10,
    sort_by: str = "count",
) -> Dict[str, Any]:
    """
    Retrieve customer order rankings (top clients by order count/spend). Not for overdue orders (get_erp_dashboard_summary)
    or overdue invoices (get_customer_invoice_status_summary).
    Args:
        year: Optional calendar year filter (e.g. 2026).
        top_n: Max records to return (default 10).
        sort_by: "count" ranks by number of orders (default); "value" ranks by total order value. Use "value" when the
            question says order value, spend, revenue or biggest customers by money.
    """
    try:
        db = get_analytics_db()
        curr = get_org_currency()

        # Sales orders as the dashboard counts them: refunded and cancelled orders are left out, and the amount is the
        # quotation value in the organization currency (price1).
        match_filter: Dict[str, Any] = {"status": {"$nin": ["refunded", "cancelled"]}}
        if year:
            start_date = datetime(year, 1, 1)
            end_date = datetime(year + 1, 1, 1)
            match_filter["createdAt"] = {"$gte": start_date, "$lt": end_date}

        order_key = ("total_spent", "order_count") if (sort_by or "").strip().lower() == "value" else ("order_count", "total_spent")
        pipeline = [
            {"$match": match_filter},
            {"$lookup": {"from": "quotes", "localField": "quoteId", "foreignField": "_id", "as": "quote"}},
            {"$match": {"quote": {"$ne": []}}},
            {"$group": {
                "_id": "$userId",
                "order_count": {"$sum": 1},
                "total_spent": {"$sum": {"$toDouble": {"$ifNull": [{"$arrayElemAt": ["$quote.price1", 0]}, 0]}}},
            }},
            {"$addFields": {"avg_order_value": {"$divide": ["$total_spent", "$order_count"]}}},
            {"$sort": {order_key[0]: -1, order_key[1]: -1}},
            {"$limit": min(top_n, 50)}
        ]

        raw_ranks = list(db["checkouts"].aggregate(pipeline))
        rankings = []

        for r in raw_ranks:
            uid = r.get("_id")
            user_name = "Unknown Customer"
            email = "Unknown"
            company = "N/A"

            if uid:
                try:
                    user_obj_id = ObjectId(str(uid)) if not isinstance(uid, ObjectId) else uid
                    u = db["users"].find_one({"_id": user_obj_id})
                    if u:
                        first = u.get("firstName") or ""
                        last = u.get("lastName") or ""
                        user_name = f"{first} {last}".strip() or u.get("email") or "Customer"
                        email = u.get("email") or ""
                        cid = u.get("companySiteId")
                        if cid:
                            c_obj_id = ObjectId(str(cid)) if not isinstance(cid, ObjectId) else cid
                            c = db["companies"].find_one({"_id": c_obj_id})
                            if c:
                                company = c.get("companyName") or "N/A"
                except Exception:
                    pass

            rankings.append({
                "customer_name": user_name,
                "company": company,
                "email": email,
                "order_count": r.get("order_count", 0),
                "total_spent": round(float(r.get("total_spent", 0.0)), 2),
                "avg_order_value": round(float(r.get("avg_order_value", 0.0)), 2)
            })

        return serialize_mongo({
            "instance": settings.INSTANCE_NAME,
            "currency": curr["currency"],
            "currency_symbol": curr["currency_symbol"],
            "year": year or "All Time / Current",
            "ranked_by": "total order value" if order_key[0] == "total_spent" else "number of orders",
            "counted_orders": "sales orders that are not refunded or cancelled; amounts in the organization currency",
            "top_customers": rankings,
            "total_active_ordering_customers": len(rankings),
        })
    except Exception as e:
        logger.error(f"Error in get_customer_order_rankings: {e}")
        return {"error": str(e), "instance": settings.INSTANCE_NAME}


def get_rfq_quote_summary(
    year: Optional[int] = None,
    assigned_sales_owner_only: bool = False,
    sales_owner: Optional[str] = None,
    limit: int = 25,
) -> Dict[str, Any]:
    """
    Retrieve quotation and RFQ summary statistics or sales-owner-assigned quotes from the ERP database.
    Use this tool when the user asks about quotation conversion rates, pending RFQs,
    win/loss rates, quotation volume trends, or quotes with a sales owner assigned.

    Args:
        year: The calendar year to filter by (e.g. 2026). If omitted, returns all available months.
        assigned_sales_owner_only: If True, return a list of quotes that have a sales owner (`adminOwnerId`) assigned.
        sales_owner: Optional sales owner name or email to filter assigned quotes.
        limit: Maximum number of quote records to return when listing assigned quotes (default 25, max 50).

    Returns:
        Summary metrics (or assigned quote list with owner name/email when `assigned_sales_owner_only=True` or `sales_owner` is set).
    """
    try:
        db = get_analytics_db()
        curr = get_org_currency()

        if assigned_sales_owner_only or (sales_owner and sales_owner.strip()):
            match: Dict[str, Any] = _year_date_match(year)
            if sales_owner and sales_owner.strip():
                owner_rx = {"$regex": re.escape(sales_owner.strip()), "$options": "i"}
                matched_users = list(db["users"].find(
                    {"$or": [{"firstName": owner_rx}, {"lastName": owner_rx}, {"email": owner_rx}]},
                    {"_id": 1},
                ).limit(50))
                if not matched_users:
                    return {
                        "instance": settings.INSTANCE_NAME,
                        "currency": curr["currency"],
                        "currency_symbol": curr["currency_symbol"],
                        "assigned_quotes_count": 0,
                        "quotes": [],
                    }
                id_variants = []
                for u in matched_users:
                    id_variants.append(u["_id"])
                    id_variants.append(str(u["_id"]))
                match["adminOwnerId"] = {"$in": id_variants}
            else:
                match["adminOwnerId"] = {"$exists": True, "$nin": [None, ""]}

            cap = min(max(int(limit or 25), 1), 50)
            total_assigned = db["quotes"].count_documents(match)
            docs = list(
                db["quotes"]
                .find(match, {"RefId": 1, "status": 1, "price1": 1, "myorders": 1, "adminOwnerId": 1, "createdAt": 1})
                .sort("createdAt", -1)
                .limit(cap)
            )
            owner_oids = [
                ObjectId(str(d["adminOwnerId"]))
                for d in docs
                if d.get("adminOwnerId") and ObjectId.is_valid(str(d["adminOwnerId"]))
            ]
            owner_map: Dict[str, Dict[str, str]] = {}
            if owner_oids:
                for u in db["users"].find({"_id": {"$in": owner_oids}}, {"firstName": 1, "lastName": 1, "email": 1}):
                    full_name = f"{u.get('firstName', '')} {u.get('lastName', '')}".strip()
                    owner_map[str(u["_id"])] = {
                        "name": full_name or u.get("email") or str(u["_id"]),
                        "email": u.get("email") or "",
                    }

            quotes_list = []
            for d in docs:
                oid_str = str(d.get("adminOwnerId") or "")
                owner_info = owner_map.get(oid_str, {"name": oid_str, "email": ""})
                created = d.get("createdAt")
                quotes_list.append({
                    "RefId": d.get("RefId"),
                    "status": d.get("status"),
                    "price1": d.get("price1"),
                    "is_order": bool(d.get("myorders")),
                    "sales_owner_name": owner_info["name"],
                    "sales_owner_email": owner_info["email"],
                    "createdAt": created.isoformat() if isinstance(created, datetime) else str(created or ""),
                })

            return {
                "instance": settings.INSTANCE_NAME,
                "currency": curr["currency"],
                "currency_symbol": curr["currency_symbol"],
                "assigned_quotes_count": total_assigned,
                "quotes": quotes_list,
            }

        # A quotation can have several versions (several documents with the same RefId). Count each quotation once,
        # in the month its first version was created; it counts as a confirmed order if any version was ordered.
        pipeline = [
            {"$match": _year_date_match(year)},
            {"$group": {
                "_id": {"$ifNull": ["$RefId", {"$toString": "$_id"}]},
                "created": {"$min": "$createdAt"},
                "ordered": {"$max": {"$cond": [{"$eq": ["$myorders", True]}, 1, 0]}},
                "versions": {"$sum": 1},
            }},
            {"$group": {
                "_id": {"$dateToString": {"format": "%Y-%m", "date": "$created"}},
                "total_rfqs": {"$sum": 1},
                "confirmed_orders": {"$sum": "$ordered"},
                "versions": {"$sum": "$versions"},
            }},
            {"$sort": {"_id": 1}},
        ]

        monthly_rfqs: Dict[str, int] = {}
        monthly_orders: Dict[str, int] = {}
        total_quotes = 0
        total_orders = 0
        total_versions = 0

        for row in db["quotes"].aggregate(pipeline):
            key = row.get("_id")
            if not key:
                continue
            rfqs = int(row.get("total_rfqs") or 0)
            orders = int(row.get("confirmed_orders") or 0)
            monthly_rfqs[key] = rfqs
            total_quotes += rfqs
            total_versions += int(row.get("versions") or 0)
            if orders > 0:
                monthly_orders[key] = orders
                total_orders += orders

        conv_rate = round((total_orders / total_quotes * 100), 1) if total_quotes > 0 else 0.0

        return {
            "instance": settings.INSTANCE_NAME,
            "currency": curr["currency"],
            "currency_symbol": curr["currency_symbol"],
            "total_rfqs_received": total_quotes,
            "quote_versions_total": total_versions,
            "counting_note": "Each quotation is counted once even if it has several versions; quote_versions_total counts every version.",
            "confirmed_orders_count": total_orders,
            "conversion_rate_percent": conv_rate,
            "monthly_rfq_counts": monthly_rfqs,
            "monthly_confirmed_order_counts": monthly_orders
        }
    except Exception as e:
        logger.error(f"Error in get_rfq_quote_summary: {e}")
        return {"error": str(e), "instance": settings.INSTANCE_NAME}


def _js_qty(v: Any) -> Optional[float]:
    """A quantity as the Purchase Orders page's JavaScript sees it: None for a missing key (never <= 0), 0 for null."""
    if v is None:
        return 0.0
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def _po_quantities_left(po: Dict[str, Any]) -> bool:
    """The Order Processing card's extra rule: some selected line still has quantity left after unrejected bills."""
    left: Dict[str, Optional[float]] = {}
    for line in (po.get("supplierRfqOfferId") or {}).get("partsData") or []:
        if line.get("isPartSelected") is not False:
            left[str(line.get("_id"))] = _js_qty(line["qty"]) if "qty" in line else None
    for bill in po.get("billsForOrder") or []:
        if bill.get("isRejected"):
            continue
        for line in bill.get("partsData") or []:
            key = str(line.get("partItemId"))
            have = left.get(key)
            shipped = _js_qty(line.get("shippedQty")) if line.get("shippedQty") else 0.0
            left[key] = (have if have else 0.0) - (shipped or 0.0)
    return not all(v is not None and v <= 0 for v in left.values())


def classify_purchase_orders(pos: List[Dict[str, Any]]) -> Dict[str, List[Dict[str, Any]]]:
    """The cards of the admin Purchase Orders page (Supply Chain fetchFilteredPOs), with its rules. A PO with a bill
    counts as Shipped and Billed until it is completed."""
    def billed(p):
        return len(p.get("billsForOrder") or []) > 0
    return {
        "all": list(pos),
        "draft": [p for p in pos if p.get("status") == "Draft"],
        "awaiting_po_acceptance": [p for p in pos if p.get("status") == "Awaiting PO Acceptance" and not p.get("isCompleted")],
        "order_processing": [p for p in pos if p.get("status") == "Order Processing" and not p.get("isCompleted") and _po_quantities_left(p)],
        "shipped": [p for p in pos if (p.get("status") in ("Shipped", "Delivered") or billed(p)) and not p.get("isCompleted") and p.get("status") != "Cancelled"],
        "billed": [p for p in pos if billed(p) and not p.get("isCompleted")],
        "completed": [p for p in pos if p.get("isCompleted") or p.get("status") == "Closed"],
        "issues": [p for p in pos if p.get("status") == "Under Resolution" and not p.get("isCompleted")],
        "cancelled": [p for p in pos if p.get("status") == "Cancelled"],
    }


# The Purchase Orders page reads POs with these lookups; a PO without its supplier company or supplier offer is not on it.
_PO_PAGE_PIPELINE = [
    {"$lookup": {"from": "bills", "localField": "_id", "foreignField": "purchaseOrderId", "as": "billsForOrder"}},
    {"$lookup": {"from": "suppliercompanies", "localField": "supplierId", "foreignField": "_id", "as": "supplierId"}},
    {"$unwind": "$supplierId"},
    {"$lookup": {"from": "supplierrfqoffers", "localField": "supplierRfqOfferId", "foreignField": "_id", "as": "supplierRfqOfferId"}},
    {"$unwind": "$supplierRfqOfferId"},
    {"$project": {"status": 1, "isCompleted": 1, "pORefId": 1, "purchaseOrderNumber": 1, "totalAmount": 1,
                  "supplierId.companyName": 1, "supplierRfqOfferId.partsData": 1,
                  "billsForOrder.isRejected": 1, "billsForOrder.partsData": 1}},
]


def classify_supplier_bills(bills: List[Dict[str, Any]]) -> Dict[str, List[Dict[str, Any]]]:
    """The cards of the admin Supplier Bills page (Supply Chain fetchFilteredBills)."""
    return {
        "all": list(bills),
        "pending_for_approval": [b for b in bills if b.get("status") == "pending for approval"],
        "approved": [b for b in bills if b.get("status") == "approved"],
        "paid": [b for b in bills if b.get("status") == "paid"],
        "rejected": [b for b in bills if b.get("status") == "rejected"],
    }


def classify_rfq_offers(rfqs: List[Dict[str, Any]]) -> Dict[str, List[Dict[str, Any]]]:
    """The cards of the admin RFQ & Offers page (Supply Chain fetchFilteredRFQs)."""
    return {
        "all": list(rfqs),
        "active": [r for r in rfqs if r.get("rfqOfferStatus") == "active"],
        "in_progress": [r for r in rfqs if r.get("rfqOfferStatus") == "in-progress"],
        "completed": [r for r in rfqs if r.get("rfqOfferStatus") in ("completed", "offer accepted")],
        "cancelled": [r for r in rfqs if r.get("rfqOfferStatus") == "cancelled"],
        "declined_offers": [r for r in rfqs if r.get("rfqOfferStatus") == "cancelled-offer"],
    }


def _sc_year(year: Optional[int]) -> Dict[str, Any]:
    return {"createdAt": {"$gte": datetime(int(year), 1, 1), "$lt": datetime(int(year) + 1, 1, 1)}} if year else {}


def get_supplier_bill_status_summary(year: Optional[int] = None, limit: int = 10,
                                     count_by_supplier_on: Optional[str] = None) -> Dict[str, Any]:
    """
    The card counts of the admin Supplier Bills page, with exactly that page's rules: all bills, pending for approval,
    approved, paid and rejected, each with its count and total amount. Use this for any question about supplier bills
    (vendor invoices): how many are pending approval, approved, paid or rejected, how much is owed to suppliers, and
    which suppliers have the most bills on a card (pass count_by_supplier_on). All time unless a year is given.

    Args:
        year: Optional calendar year of the bill's creation date. Omit for all time, like the page.
        limit: Maximum number of bills pending approval to list with the supplier name (default 10, largest first).
        count_by_supplier_on: Optional card whose bills to count per supplier, most first: all, pending_for_approval,
            approved, paid or rejected.
    """
    try:
        db = get_sc_analytics_db()
        bills = list(db["bills"].find(_sc_year(year), {"status": 1, "billTotalAmount": 1, "supplierBillNumber": 1, "billNumber": 1,
                                                        "supplierId": 1, "purchaseOrderId": 1, "createdAt": 1}))
        cards = classify_supplier_bills(bills)
        count_card, err = pick_card(count_by_supplier_on, cards, {"pending": "pending_for_approval", "pending_approval": "pending_for_approval"})
        if err:
            return {"error": err}

        def total(rows):
            return round(sum(float(r.get("billTotalAmount") or 0) for r in rows), 2)

        cap = max(1, min(int(limit or 10), 50))
        pending = sorted(cards["pending_for_approval"], key=lambda r: float(r.get("billTotalAmount") or 0), reverse=True)[:cap]
        counted = cards[count_card] if count_card else []
        names = {s["_id"]: s.get("companyName") for s in db["suppliercompanies"].find(
            {"_id": {"$in": [b.get("supplierId") for b in pending + counted]}}, {"companyName": 1})}
        pos = {p["_id"]: p.get("pORefId") or p.get("purchaseOrderNumber") for p in db["purchaseorders"].find({"_id": {"$in": [b.get("purchaseOrderId") for b in pending]}}, {"pORefId": 1, "purchaseOrderNumber": 1})}
        return {
            "scope": str(year) if year else "all time",
            "currency": get_org_currency().get("currency_symbol", ""),
            "supplier_bills_page": {k: {"count": len(v), "total": total(v)} for k, v in cards.items()},
            **({"by_supplier": {"card": count_card, **count_by_name(counted, lambda b: names.get(b.get("supplierId")))}} if count_card else {}),
            "pending_for_approval_bills": [{
                "bill_number": b.get("supplierBillNumber") or b.get("billNumber"),
                "supplier": names.get(b.get("supplierId")),
                "purchase_order": pos.get(b.get("purchaseOrderId")),
                "total": float(b.get("billTotalAmount") or 0),
                "created": b["createdAt"].date().isoformat() if isinstance(b.get("createdAt"), datetime) else None,
            } for b in pending],
        }
    except Exception as e:  # noqa: BLE001
        logger.error(f"Error in get_supplier_bill_status_summary: {e}")
        return {"error": str(e)}


def get_supplier_rfq_offer_summary(year: Optional[int] = None, limit: int = 10) -> Dict[str, Any]:
    """
    The card counts of the admin RFQ & Offers page (RFQs sent to suppliers and their offers), with exactly that page's
    rules: all, active, in progress, completed (including offer accepted), cancelled RFQs and declined offers.
    Use this for questions about supplier RFQs or offers: how many are active, in progress, completed, cancelled or
    declined. Not for customer quotations (use get_sales_order_status_summary). All time unless a year is given.

    Args:
        year: Optional calendar year of the RFQ's creation date. Omit for all time, like the page.
        limit: Maximum number of active and in-progress RFQs to list (default 10, newest first).
    """
    try:
        db = get_sc_analytics_db()
        rfqs = list(db["rfqoffers"].find(_sc_year(year), {"rfqOfferStatus": 1, "projectName": 1, "quotationRefId": 1, "createdAt": 1}))
        cards = classify_rfq_offers(rfqs)
        cap = max(1, min(int(limit or 10), 50))
        open_rows = sorted(cards["active"] + cards["in_progress"], key=lambda r: r.get("createdAt") or datetime.min, reverse=True)[:cap]
        return {
            "scope": str(year) if year else "all time",
            "rfq_offers_page": {k: len(v) for k, v in cards.items()},
            "card_names": {"cancelled": "Cancelled RFQ", "declined_offers": "Declined offers"},
            "open_rfqs": [{"project": r.get("projectName"), "quotation_ref": r.get("quotationRefId"),
                           "status": "active" if r.get("rfqOfferStatus") == "active" else "in progress",
                           "created": r["createdAt"].date().isoformat() if isinstance(r.get("createdAt"), datetime) else None}
                          for r in open_rows],
        }
    except Exception as e:  # noqa: BLE001
        logger.error(f"Error in get_supplier_rfq_offer_summary: {e}")
        return {"error": str(e)}


def get_purchase_order_summary(status: Optional[str] = None, supplier_name: Optional[str] = None,
                               count_by_supplier_on: Optional[str] = None) -> Dict[str, Any]:
    """
    Retrieve purchase order (PO) metrics, supplier breakdowns, and open supplier orders from the Supply Chain database.
    PO counts by stage are the cards of the admin Purchase Orders page, with that page's rules (purchase_orders_page):
    all, draft, awaiting PO acceptance, order processing, shipped, billed, completed, issues, cancelled.
    Use this tool whenever the user asks:
    - How many purchase orders exist, or total purchase orders?
    - Which suppliers have open orders, active POs, or current jobs?
    - Supplier spending, supplier breakdown, or PO status overview (draft, awaiting acceptance, order processing, shipped, billed).
    - Details or list of purchase orders (e.g. S-PLS-*, S-PIPL_*).
    It has no delivery due dates: for overdue, late or delayed POs use get_supplier_scorecard_and_delay_radar, never a status.

    Args:
        status: Optional filter by PO status (e.g. 'Order Processing', 'Awaiting PO Acceptance', 'Shipped', 'Delivered').
        supplier_name: Optional filter by supplier company name (e.g. 'Sujeet Suppliers', 'supplier-company').
        count_by_supplier_on: Optional Purchase Orders page card whose POs to count per supplier, most first (which
            suppliers have the most cancelled, open or issue POs): all, draft, awaiting_po_acceptance, order_processing,
            shipped, billed, completed, issues or cancelled.

    Returns:
        Summary metrics including total PO count, total spend, status breakdown, supplier distribution, and itemized PO records.
    """
    try:
        sc_db = get_sc_analytics_db()

        page_pos = list(sc_db["purchaseorders"].aggregate(_PO_PAGE_PIPELINE))
        po_cards = classify_purchase_orders(page_pos)
        page_cards = {k: len(v) for k, v in po_cards.items()}
        count_card, err = pick_card(count_by_supplier_on, po_cards, {"open": "order_processing", "under_resolution": "issues"})
        if err:
            return {"error": err}

        record_filters: Dict[str, Any] = {}
        if status and status.strip():
            record_filters["po_status"] = {"$regex": re.escape(status.strip()), "$options": "i"}
        if supplier_name and supplier_name.strip():
            record_filters["supp_name"] = {"$regex": re.escape(supplier_name.strip()), "$options": "i"}

        records_branch: List[Dict[str, Any]] = []
        if record_filters:
            records_branch.append({"$match": record_filters})
        records_branch.extend([
            {"$sort": {"_id": 1}},
            {"$limit": 50},
            {
                "$lookup": {
                    "from": "bills",
                    "let": {"poid": "$_id"},
                    "pipeline": [
                        {
                            "$match": {
                                "$expr": {
                                    "$and": [
                                        {"$eq": ["$status", "approved"]},
                                        {"$eq": [{"$toString": "$purchaseOrderId"}, {"$toString": "$$poid"}]},
                                    ]
                                }
                            }
                        },
                        {"$limit": 1},
                        {"$project": {"_id": 1}},
                    ],
                    "as": "_billed_docs",
                }
            },
            {
                "$project": {
                    "_id": 1,
                    "pORefId": 1,
                    "supp_name": 1,
                    "amt": 1,
                    "po_status": 1,
                    "createdAt": 1,
                    "is_billed": {"$gt": [{"$size": "$_billed_docs"}, 0]},
                }
            },
        ])

        pipeline = [
            # only the POs the Purchase Orders page shows (with their supplier company and supplier offer)
            {"$lookup": {"from": "suppliercompanies", "localField": "supplierId", "foreignField": "_id", "as": "_pg_s"}},
            {"$lookup": {"from": "supplierrfqoffers", "localField": "supplierRfqOfferId", "foreignField": "_id", "as": "_pg_o"}},
            {"$match": {"_pg_s.0": {"$exists": True}, "_pg_o.0": {"$exists": True}}},
            {"$project": {"_pg_s": 0, "_pg_o": 0}},
            {
                "$lookup": {
                    "from": "suppliercompanies",
                    "let": {"sid": "$supplierId"},
                    "pipeline": [
                        {"$match": {"$expr": {"$eq": [{"$toString": "$_id"}, {"$toString": "$$sid"}]}}},
                        {"$limit": 1},
                        {"$project": {"companyName": 1, "supplierRefId": 1}},
                    ],
                    "as": "_supp",
                }
            },
            {
                "$addFields": {
                    "amt": {"$round": [{"$toDouble": {"$ifNull": ["$totalAmount", 0]}}, 2]},
                    "_supp_doc": {"$arrayElemAt": ["$_supp", 0]},
                    "po_status": {
                        "$cond": [
                            {"$and": [{"$ne": ["$status", None]}, {"$ne": ["$status", ""]}]},
                            "$status",
                            {"$cond": [{"$ifNull": ["$shippedDate", False]}, "Shipped", "Order Processing"]},
                        ]
                    },
                }
            },
            {
                "$addFields": {
                    "supp_name": {
                        "$ifNull": [
                            "$_supp_doc.companyName",
                            {"$ifNull": ["$_supp_doc.supplierRefId", "Unknown Supplier"]},
                        ]
                    }
                }
            },
            {
                "$facet": {
                    "totals": [{"$group": {"_id": None, "count": {"$sum": 1}, "total_val": {"$sum": "$amt"}}}],
                    "statuses": [{"$group": {"_id": "$po_status", "count": {"$sum": 1}}}],
                    "suppliers": [
                        {
                            "$group": {
                                "_id": "$supp_name",
                                "order_count": {"$sum": 1},
                                "total_spend": {"$sum": "$amt"},
                                "statuses": {"$addToSet": "$po_status"},
                            }
                        },
                        {"$sort": {"order_count": -1}},
                    ],
                    "records": records_branch,
                }
            },
        ]

        facet_res = list(sc_db["purchaseorders"].aggregate(pipeline))
        facet = facet_res[0] if facet_res else {}

        totals = (facet.get("totals") or [{}])[0]
        total_purchase_orders = int(totals.get("count") or 0)
        total_val = round(float(totals.get("total_val") or 0.0), 2)

        supplier_summary = [
            {
                "supplier_name": row.get("_id") or "Unknown Supplier",
                "order_count": int(row.get("order_count") or 0),
                "total_spend": round(float(row.get("total_spend") or 0.0), 2),
                "statuses": list(row.get("statuses") or []),
            }
            for row in facet.get("suppliers", [])
        ]

        po_records = [
            {
                "po_id": str(p.get("_id")),
                "po_number": p.get("pORefId") or "N/A",
                "supplier_name": p.get("supp_name") or "Unknown Supplier",
                "total_amount": round(float(p.get("amt") or 0.0), 2),
                "status": p.get("po_status") or "Order Processing",
                "is_billed": bool(p.get("is_billed")),
                "created_at": str(p.get("createdAt") or ""),
            }
            for p in facet.get("records", [])
        ]

        curr = get_org_currency()
        return {
            "instance": settings.INSTANCE_NAME,
            "currency": curr["currency"],
            "currency_symbol": curr["currency_symbol"],
            "total_purchase_orders": total_purchase_orders,
            "total_po_value": total_val,
            "purchase_orders_page": page_cards,
            **({"by_supplier": {"card": count_card, **count_by_name(po_cards[count_card], lambda po: (po.get("supplierId") or {}).get("companyName"))}}
               if count_card else {}),
            "suppliers_with_orders": supplier_summary,
            "purchase_orders": po_records
        }
    except Exception as e:
        logger.error(f"Error in get_purchase_order_summary: {e}")
        return {"error": str(e), "instance": settings.INSTANCE_NAME}


def query_database_records(
    collection_name: str,
    filter_json: str = "{}",
    projection_fields: str = "",
    limit: int = 15,
    database: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Execute a flexible, strictly read-only query on any MAKE (ERP), Supply Chain (SC), or MES collection.
    NOT for NCRs or MES user accounts: use get_mes_quality_and_ncr_insights (NCR counts, owners, who raised them) and
    get_mes_users_summary. This tool cannot see owner names and gives wrong NCR ownership answers.
    Use this tool when the user asks about specific records across the 3 connected read-only databases
    not covered by aggregate summary tools.

    Available collections:
    MAKE (ERP):
    - 'quotes': Customer RFQs and confirmed sales orders (fields: RefId, myorders, price1, status, userId, adminOwnerId, createdAt)
    - 'invoices': Billing invoices (fields: invoiceNumber, invoiceTotalAmount, status, isPaid, userId, createdAt)
    - 'users': Customer and admin users (fields: firstName, lastName, email, companySiteId)
    - 'companies': Customer company accounts (fields: companyName, country, currency, status)
    - 'stockitems': Raw material and tooling inventory

    Supply Chain (SC):
    - 'purchaseorders': Supplier purchase orders (fields: pORefId, totalAmount, status, supplierId, createdAt)
    - 'suppliercompanies' (or 'suppliers'): Approved manufacturing vendors and subcontractors
    - 'bills': Supplier bills (fields: billNumber, purchaseOrderId, billTotalAmount, status)
    - 'supplierrfqoffers': Supplier RFQ quotes
    - 'poissues': Purchase order quality or delay issues

    MES:
    - 'pl_projects', 'pl_job_orders': Shop-floor jobs/projects, status, operations, quantities
    - 'pl_machines': Shop machines (`code`, `name`, `status`, `hourlyRate`, `controllerBrand`)
    - 'timelogs', 'downtimelogs': Operator clock logs and machine downtime events
    - 'pl_ncrs', 'pl_capas', 'qualityinspections': Quality nonconformances, CAPAs, and inspections
    - 'pl_raw_materials', 'pl_tool_assemblies', 'pl_pm_work_orders': Stock, tooling crib, and maintenance

    Args:
        collection_name: The MongoDB collection to query (e.g. 'invoices', 'purchaseorders', 'pl_projects', 'pl_ncrs').
        filter_json: A valid JSON string containing the MongoDB query filter (e.g. '{"status": "sent"}' or '{}').
        projection_fields: Comma-separated list of field names to return (e.g. 'pORefId, totalAmount, status').
        limit: Maximum number of records to return (default 15, max 50).
        database: Optional target DB override: 'make' (or 'erp'), 'sc', or 'mes'. Auto-detected when omitted.

    Returns:
        A list of matching records with ObjectIds serialized as strings.
    """
    try:
        coll_clean = collection_name.strip().lower()
        if coll_clean in {"sessions"}:
            return {"error": f"Collection '{coll_clean}' is restricted for security.", "instance": settings.INSTANCE_NAME}

        sc_collections = {
            "purchaseorders", "bills", "suppliercompanies", "supplierrfqoffers",
            "poissues", "suppliers", "supplierusers",
        }
        mes_collections = {
            "timelogs", "downtimelogs", "qualityinspections", "activitylogs",
            "nonconformances", "capas", "joborders", "parts",
        }
        db_override = (database or "").strip().lower()
        if coll_clean in _DEDICATED_TOOL_COLLECTIONS:
            return {"error": _DEDICATED_TOOL_COLLECTIONS[coll_clean]}

        if db_override == "mes" or (not db_override and (coll_clean in mes_collections or coll_clean.startswith(("pl_", "recovery_")))):
            db = get_mes_analytics_db()
            coll = db[collection_name.strip()]
            source_db = "MES"
        elif db_override == "sc" or (not db_override and coll_clean in sc_collections):
            target_coll = "suppliercompanies" if coll_clean == "suppliers" else collection_name.strip()
            db = get_sc_analytics_db()
            coll = db[target_coll]
            source_db = "Supply Chain"
        else:
            db = get_analytics_db()
            coll = db[collection_name.strip()]
            source_db = "ERP"

        try:
            filt = json.loads(filter_json) if filter_json and filter_json.strip() else {}
        except Exception:
            filt = {}

        SENSITIVE_FIELD_BLACKLIST = {
            "password", "salt", "token", "resetPasswordToken", "resetPasswordExpires",
            "otp", "secretKey", "accessToken", "refreshToken", "hashedPassword",
            "bankAccount", "bankDetails", "creditCard", "session",
        }

        proj = None
        if projection_fields:
            fields = [f.strip() for f in projection_fields.split(",") if f.strip()]
            if fields:
                proj = {f: 1 for f in fields if f not in SENSITIVE_FIELD_BLACKLIST}
        elif coll_clean in ("users", "supplierusers"):
            # Enforce safe default projection on user accounts across MAKE, SC, and MES
            proj = {
                "firstName": 1, "lastName": 1, "username": 1, "email": 1, "userType": 1,
                "role": 1, "companySiteId": 1, "status": 1, "createdAt": 1,
            }

        docs_cursor = coll.find(filt, proj).limit(min(limit, 50))
        docs = [serialize_mongo(d) for d in docs_cursor]

        # Post-retrieval scrubber: guaranteed exclusion of credentials/tokens
        for d in docs:
            if isinstance(d, dict):
                for k in list(d.keys()):
                    if k in SENSITIVE_FIELD_BLACKLIST or "password" in k.lower() or "secret" in k.lower() or "token" in k.lower():
                        d.pop(k, None)

        # If querying SC purchaseorders, enrich with supplier company name via targeted $in lookup
        if source_db == "Supply Chain" and coll_clean == "purchaseorders" and docs:
            sc_db = get_sc_analytics_db()
            supplier_oids = []
            for d in docs:
                sid = d.get("supplierId")
                if sid:
                    try:
                        supplier_oids.append(ObjectId(str(sid)))
                    except Exception:
                        pass
            if supplier_oids:
                supp_map = {
                    str(s["_id"]): s.get("companyName") or "Unknown"
                    for s in sc_db["suppliercompanies"].find({"_id": {"$in": supplier_oids}}, {"companyName": 1})
                }
                for d in docs:
                    s_id = str(d.get("supplierId"))
                    if s_id and s_id in supp_map:
                        d["supplierName"] = supp_map[s_id]

        curr = get_org_currency()
        return {
            "instance": settings.INSTANCE_NAME,
            "currency": curr["currency"],
            "currency_symbol": curr["currency_symbol"],
            "source_database": source_db,
            "collection": coll_clean,
            "count": len(docs),
            "records": docs
        }
    except Exception as e:
        logger.error(f"Error in query_database_records: {e}")
        return {"error": str(e), "instance": settings.INSTANCE_NAME}


def get_knowledge_reference(topic: str = "all", query: Optional[str] = None) -> Dict[str, Any]:
    """
    Search or retrieve operational knowledge, company lead times, quoting policies,
    database schema definitions, business rules, or manufacturing standards from the
    system knowledge base.
    Prefer passing `query` with specific keywords (e.g. 'rush lead time anodize',
    'setup amortization', 'confirmed order') to fetch only the relevant sections; or
    pass `topic` matching any loaded topic listed in the system prompt's Knowledge Base index.

    Args:
        topic: Topic name from the Available Knowledge Base Topics index, or 'all' (default).
        query: Optional keyword search phrase to retrieve the most relevant matching sections.

    Returns:
        Dictionary containing matching reference content and available topic names.
    """
    from core.knowledge_base import get_full_knowledge, get_knowledge_cache, search_knowledge

    available_topics = sorted(get_knowledge_cache().keys())
    searched = bool(query and query.strip())
    content = search_knowledge(query=query, topic=topic) if searched else get_full_knowledge(topic)
    out = {
        "instance": settings.INSTANCE_NAME,
        "topic": topic,
        "query": query,
        "available_topics": available_topics,
        "content": content
    }
    if searched:
        out["note"] = ("These are the closest matching notes and may not answer the question. If they do not, say so; for general "
                       "engineering, quality or safety practice (formulas, standards, measuring, machining, safety steps) then answer "
                       "from general practice, labelled as such. Never present general practice as the company's own procedure, "
                       "app behaviour or data.")
    return out


def get_manufacturing_master_data(
    category: str,
    search_query: Optional[str] = None,
    limit: int = 15
) -> Dict[str, Any]:
    """
    Query the ERP master database for live manufacturing engineering masters:
    materials, surface finishes, machine tools, certifications, and tolerances.
    Use this tool whenever the user asks about:
    - Supported materials, material grades, densities, or raw alloy properties (category='materials')
    - Available surface treatments, coatings, plating, anodizing, or finishes (category='finishes')
    - Machine capabilities, 3-axis/5-axis milling, turning, lathe capabilities (category='machines')
    - Quality inspection reports, certificates, CoC, MTR, DIR (category='certifications')
    - Standard or precision CNC machining tolerances (category='tolerances')

    Args:
        category: Master category: 'materials', 'finishes', 'machines', 'certifications', or 'tolerances'.
        search_query: Optional keyword or alloy/finish name to search (e.g. 'Inconel', 'Anodiz', 'PEEK', 'CoC', 'Titanium').
        limit: Max records to return (default 15).

    Returns:
        Structured catalog of verified engineering masters from the live database.
    """
    try:
        db = get_analytics_db()
        cat = category.strip().lower()
        q_esc = re.escape(search_query.strip()) if search_query and search_query.strip() else ""
        records = []

        if "mat" in cat:
            filt = {}
            if q_esc:
                filt = {
                    "$or": [
                        {"cnc_material": {"$regex": q_esc, "$options": "i"}},
                        {"cnc_grade": {"$regex": q_esc, "$options": "i"}},
                        {"cnc_material_desc": {"$regex": q_esc, "$options": "i"}}
                    ]
                }
            docs = list(db["cnc_materials"].find(filt, {
                "cnc_material": 1, "cnc_grade": 1, "cnc_material_desc": 1,
                "cnc_material_density_gms_cm3": 1, "cnc_hardening": 1, "cnc_hardening_scale": 1
            }).limit(min(limit, 50)))
            for d in docs:
                records.append({
                    "material": d.get("cnc_material"),
                    "grade": d.get("cnc_grade"),
                    "density_g_cm3": d.get("cnc_material_density_gms_cm3"),
                    "hardness": f"{d.get('cnc_hardening')} {d.get('cnc_hardening_scale', '')}".strip() if d.get("cnc_hardening") else "Standard",
                    "description": (d.get("cnc_material_desc") or "").strip()
                })

        elif "finish" in cat or "surface" in cat:
            filt = {}
            if q_esc:
                filt = {
                    "$or": [
                        {"cnc_surface_finish": {"$regex": q_esc, "$options": "i"}},
                        {"cnc_sf_desc": {"$regex": q_esc, "$options": "i"}}
                    ]
                }
            docs = list(db["cnc_surface_finishes"].find(filt, {
                "cnc_surface_finish": 1, "cnc_sf_desc": 1, "cnc_sf_colour": 1
            }).limit(min(limit, 50)))
            for d in docs:
                records.append({
                    "finish_name": d.get("cnc_surface_finish"),
                    "description": (d.get("cnc_sf_desc") or "").strip(),
                    "colors": d.get("cnc_sf_colour") or "Standard"
                })

        elif "mac" in cat:
            filt = {"cnc_machine": {"$regex": q_esc, "$options": "i"}} if q_esc else {}
            docs = list(db["cnc_machines"].find(filt, {
                "cnc_machine": 1, "cnc_per_hr_cost2": 1, "cnc_min_set_up_cost2": 1
            }).limit(min(limit, 20)))
            for d in docs:
                records.append({
                    "machine": d.get("cnc_machine"),
                    "hourly_rate": d.get("cnc_per_hr_cost2"),
                    "setup_cost": d.get("cnc_min_set_up_cost2")
                })

        elif "cert" in cat:
            filt = {"name": {"$regex": q_esc, "$options": "i"}} if q_esc else {}
            docs = list(db["certifications"].find(filt, {"name": 1, "description": 1}).limit(min(limit, 20)))
            for d in docs:
                records.append({
                    "certification": d.get("name"),
                    "description": d.get("description") or "Standard conformance compliance"
                })

        elif "tol" in cat:
            filt = {"cnc_tolerance": {"$regex": q_esc, "$options": "i"}} if q_esc else {}
            docs = list(db["cnc_tolerances"].find(filt, {
                "cnc_tolerance": 1, "cnc_tol_2D_dwg_required": 1
            }).limit(min(limit, 20)))
            for d in docs:
                records.append({
                    "tolerance_standard": d.get("cnc_tolerance"),
                    "requires_2d_drawing": d.get("cnc_tol_2D_dwg_required")
                })

        curr = get_org_currency()
        return {
            "instance": settings.INSTANCE_NAME,
            "currency": curr["currency"],
            "currency_symbol": curr["currency_symbol"],
            "category": cat,
            "search_query": search_query or "All",
            "count": len(records),
            "records": records
        }
    except Exception as e:
        logger.error(f"Error in get_manufacturing_master_data: {e}")
        return {"error": str(e), "instance": settings.INSTANCE_NAME}


# Active analytical tools available to AI Function Calling across MAKE (ERP), SC, and MES
from services.cad_estimator import estimate_cad_part_cost
from services.cam_advisor import CAM_ADVISOR_TOOLS
from services.code_intel import CODE_INTEL_TOOLS
from services.nc_tools import NC_TOOLS
from services.blockers import get_job_blockers, get_order_blockers
from services.codebase_tools import CODEBASE_TOOLS
from services.cross_db_tools import CROSS_DB_TOOLS, _parse_dt, po_due_date, po_shipped_date
from services.erp_dashboard import get_erp_dashboard_summary
from services.mes_actual_vs_planned import get_mes_actual_vs_planned
from services.mes_gp_report import get_mes_gp_by_account
from services.mes_tools import MES_TOOLS
from services.quote_price import get_quotation_price_breakdown
from services.shopfloor_reports import SHOPFLOOR_TOOLS

def aggregate_database_records(
    collection_name: str,
    pipeline_json: str,
    database: Optional[str] = None,
    limit: int = 25,
) -> Dict[str, Any]:
    """
    Execute a strictly read-only MongoDB aggregation pipeline on any MAKE (ERP), Supply Chain (SC), or MES collection.
    NOT for NCRs or MES user accounts: use get_mes_quality_and_ncr_insights (NCR counts, owners, who raised them) and
    get_mes_users_summary. This tool cannot see owner names and gives wrong NCR ownership answers.
    Use this for grouped analytics, 'most used X per customer', averages, counts, or cross-collection $lookup joins
    (e.g., unwinding quotes.partsData and joining cnc_materials / users to find top material per customer).

    Allowed stages ONLY: $match, $unwind, $group, $project, $sort, $limit, $skip, $lookup, $count, $addFields.
    Write/code stages ($out, $merge, $where, $function, $accumulator) are strictly blocked.

    Args:
        collection_name: Collection to aggregate (e.g. 'quotes', 'purchaseorders', 'pl_projects').
        pipeline_json: Valid JSON array string of aggregation stage dicts.
        database: Optional target DB override: 'make' (or 'erp'), 'sc', or 'mes'. Auto-detected when omitted.
        limit: Max documents returned (default 25, max 50).

    Returns:
        Aggregated rows with ObjectIds/dates serialized as strings.
    """
    ALLOWED_STAGES = {
        "$match", "$unwind", "$group", "$project", "$sort",
        "$limit", "$skip", "$lookup", "$count", "$addFields",
    }
    BLOCKED_KEYS = {"$where", "$function", "$accumulator", "$out", "$merge"}

    def _has_blocked_key(obj: Any) -> Optional[str]:
        if isinstance(obj, dict):
            for k, v in obj.items():
                if k in BLOCKED_KEYS:
                    return k
                found = _has_blocked_key(v)
                if found:
                    return found
        elif isinstance(obj, list):
            for item in obj:
                found = _has_blocked_key(item)
                if found:
                    return found
        return None

    try:
        coll_clean = (collection_name or "").strip().lower()
        if not coll_clean or coll_clean in {"sessions"}:
            return {"error": f"Collection '{coll_clean}' is restricted.", "instance": settings.INSTANCE_NAME}

        try:
            pipeline = json.loads(pipeline_json) if pipeline_json and pipeline_json.strip() else []
        except Exception as je:
            return {"error": f"Invalid pipeline_json: {je}", "instance": settings.INSTANCE_NAME}

        if not isinstance(pipeline, list) or not pipeline:
            return {"error": "pipeline_json must be a non-empty JSON array.", "instance": settings.INSTANCE_NAME}
        if len(pipeline) > 12:
            return {"error": "Pipeline exceeds maximum of 12 stages.", "instance": settings.INSTANCE_NAME}

        for idx, stage in enumerate(pipeline):
            if not isinstance(stage, dict) or len(stage) != 1:
                return {"error": f"Stage {idx} must be a single-key dict.", "instance": settings.INSTANCE_NAME}
            stage_key = next(iter(stage.keys()))
            if stage_key not in ALLOWED_STAGES:
                return {
                    "error": f"Stage '{stage_key}' is not allowed. Allowed: {sorted(ALLOWED_STAGES)}",
                    "instance": settings.INSTANCE_NAME,
                }
            if stage_key == "$lookup":
                from_coll = str((stage["$lookup"] or {}).get("from", "")).strip().lower()
                if from_coll in {"sessions"}:
                    return {"error": f"$lookup to restricted collection '{from_coll}' is blocked.", "instance": settings.INSTANCE_NAME}
            bad = _has_blocked_key(stage)
            if bad:
                return {"error": f"Operator '{bad}' is blocked for security.", "instance": settings.INSTANCE_NAME}

        cap = min(max(int(limit or 25), 1), 50)
        safe_pipeline = list(pipeline) + [{"$limit": cap}]

        sc_collections = {
            "purchaseorders", "bills", "suppliercompanies", "supplierrfqoffers",
            "poissues", "suppliers", "supplierusers",
        }
        mes_collections = {
            "timelogs", "downtimelogs", "qualityinspections", "activitylogs",
            "nonconformances", "capas", "joborders", "parts",
        }
        db_override = (database or "").strip().lower()
        if coll_clean in _DEDICATED_TOOL_COLLECTIONS:
            return {"error": _DEDICATED_TOOL_COLLECTIONS[coll_clean]}

        if db_override == "mes" or (not db_override and (coll_clean in mes_collections or coll_clean.startswith(("pl_", "recovery_")))):
            db = get_mes_analytics_db()
            coll = db[collection_name.strip()]
            source_db = "MES"
        elif db_override == "sc" or (not db_override and coll_clean in sc_collections):
            target_coll = "suppliercompanies" if coll_clean == "suppliers" else collection_name.strip()
            db = get_sc_analytics_db()
            coll = db[target_coll]
            source_db = "Supply Chain"
        else:
            db = get_analytics_db()
            coll = db[collection_name.strip()]
            source_db = "ERP"

        SENSITIVE_FIELD_BLACKLIST = {
            "password", "salt", "token", "resetPasswordToken", "resetPasswordExpires",
            "otp", "secretKey", "accessToken", "refreshToken", "hashedPassword",
            "bankAccount", "bankDetails", "creditCard", "session",
        }

        def _scrub(obj: Any) -> Any:
            if isinstance(obj, dict):
                return {k: _scrub(v) for k, v in obj.items() if k not in SENSITIVE_FIELD_BLACKLIST}
            if isinstance(obj, list):
                return [_scrub(i) for i in obj]
            return obj

        rows = [_scrub(serialize_mongo(d)) for d in coll.aggregate(safe_pipeline)]
        return {
            "instance": settings.INSTANCE_NAME,
            "database": source_db,
            "collection": collection_name.strip(),
            "count": len(rows),
            "results": rows,
        }
    except Exception as e:
        logger.error(f"Error in aggregate_database_records: {e}")
        return {"error": str(e), "instance": settings.INSTANCE_NAME}


ERP_ANALYTICS_TOOLS = [
    get_customer_order_rankings,
    get_erp_dashboard_summary,
    get_sales_order_status_summary,
    get_quotation_values,
    get_quotation_price_breakdown,
    get_customer_invoice_status_summary,
    get_zoho_invoice_sync_status,
    trace_reference,
    get_order_blockers,
    get_job_blockers,
    get_spend_and_margin_report,
    get_spend_dashboard_sections,
    get_milestone_summary,
    get_purchase_order_summary,
    get_supplier_bill_status_summary,
    get_supplier_rfq_offer_summary,
    get_sales_analytics,
    get_rfq_quote_summary,
    get_manufacturing_master_data,
    get_knowledge_reference,
    query_database_records,
    aggregate_database_records,
    estimate_cad_part_cost,
    *MES_TOOLS,
    *SHOPFLOOR_TOOLS,
    get_mes_gp_by_account,
    get_mes_actual_vs_planned,
    *CROSS_DB_TOOLS,
    *CAM_ADVISOR_TOOLS,
    *CODEBASE_TOOLS,
    *CODE_INTEL_TOOLS,
    *NC_TOOLS,
]
