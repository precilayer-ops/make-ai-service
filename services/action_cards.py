"""Changes the person can save from the chat, prepared here and never made here.

This service only reads. When the person asks for a change ("mark 9GN as lost, out of capacity"), a tool below looks the
record up and returns a card: the record, what it says now and what would be saved. The chat window shows the card; only
the person's click on Save makes the app send the change to its own backend, with their own sign-in and role.

The app says with every message which cards it can save for this person (`actions`), so a role without write access, an app
without cards (MES) and an older front end never get one.
"""

import functools
import json
import re
from typing import Any, Callable, Dict, List, Optional, Set, Tuple

from core.db import serialize_mongo
from core.identity import current_user
from core.intent import classify_intent
from schemas.chat import ChatMessage
from services.analytics_tools import _js_num, _reference_base, get_analytics_db

# The reasons the ERP offers on its Quotation Outcome form (AdminQuote.js and Quotes.js: holdReasons, lostReasons).
OUTCOME_REASONS = {
    "WON": [],
    "HOLD": ["Design change/update", "Customer lost interest / connection lost", "Project on HOLD"],
    "LOST": ["Not able to meet target price", "Out of capabilities", "Out of capacity", "Strategic misfit", "Lead time is too high"],
}
_VERSION = re.compile(r"\bV-?(\d+)", re.I)


def _exactly(text: str) -> Dict[str, str]:
    return {"$regex": f"^{re.escape(text.strip())}$", "$options": "i"}


def _versions(reference: str) -> List[Dict[str, Any]]:
    """The versions of a quotation, oldest first; only the one named when the reference names one (9GN-V-1)."""
    base = _reference_base(reference)
    if not base:
        return []
    fields = {"RefId": 1, "version": 1, "projectName": 1, "quotationOutcome": 1, "quotationOutcomeReason": 1, "quotationOutcomeRemarks": 1}
    rows = sorted(get_analytics_db()["quotes"].find({"RefId": _exactly(base)}, fields), key=lambda q: _js_num(q.get("version")))
    named = _VERSION.search(reference)
    return [q for q in rows if not named or int(_js_num(q.get("version"))) == int(named.group(1))]


def _not_found(what: str, reference: str) -> Dict[str, str]:
    return {"error": f"No {what} matches '{reference}'. Tell the user and ask which one they mean."}


def suggest_quotation_outcome(reference: str, outcome: str, reason: str = "", remarks: str = "") -> Dict[str, Any]:
    """
    Shows the user a card to mark ONE quotation as won, lost or on hold. It saves nothing: the user checks the card and
    clicks Save. For several quotations, call it once for each in the same reply.

    Args:
        reference: The quotation reference (47GN, or 47GN-V-1 for one version; the latest is used without a version).
        outcome: 'WON', 'LOST' or 'HOLD'.
        reason: Only if the user gave one. For LOST: 'Not able to meet target price', 'Out of capabilities', 'Out of capacity', 'Strategic misfit' or 'Lead time is too high'. For HOLD: 'Design change/update', 'Customer lost interest / connection lost' or 'Project on HOLD'. Leave it empty otherwise: the user picks it on the card.
        remarks: Anything else the user said about it, in their words. Leave it empty otherwise.
    """
    outcome = (outcome or "").strip().upper()
    if outcome not in OUTCOME_REASONS:
        return {"error": "The outcome is WON, LOST or HOLD. Ask the user which one."}
    found = _versions(reference or "")
    if not found:
        return _not_found("quotation", reference)
    q = found[-1]
    current = {"outcome": q.get("quotationOutcome") or "", "reason": q.get("quotationOutcomeReason") or "", "remarks": q.get("quotationOutcomeRemarks") or ""}
    said, remarks = (reason or "").strip(), (remarks or "").strip()
    picked = next((r for r in OUTCOME_REASONS[outcome] if r.lower() == said.lower()), "")
    if said and not picked:  # not one of the form's reasons: keep the words, and let the user pick
        remarks = "; ".join(filter(None, (said, remarks)))
    if outcome == current["outcome"]:
        picked, remarks = picked or current["reason"], remarks or current["remarks"]
    values = {"outcome": outcome, "reason": picked, "remarks": remarks}
    if values == current:
        return {"note": f"Quotation {q['RefId']} V-{int(_js_num(q.get('version')))} is already saved exactly like this. Tell the user; there is nothing to save."}
    return {"card": serialize_mongo({
        "kind": "quotation_outcome",
        "record": {"type": "quotation", "id": q["_id"], "label": f"Quotation {q['RefId']} V-{int(_js_num(q.get('version')))}", "name": q.get("projectName") or ""},
        "current": current, "values": values, "reasons": OUTCOME_REASONS,
    })}


def suggest_comment(reference: str, comment: str, record_type: str = "") -> Dict[str, Any]:
    """
    Shows the user a card to add ONE admin comment to a quotation, a sales order or a customer invoice. It saves nothing:
    the user checks the card and clicks Save. For several records, call it once for each in the same reply.

    Args:
        reference: The reference of the record: a quotation (47GN), a sales order (S47GN V-0) or an invoice number.
        comment: The comment, with only what the user said, in their words.
        record_type: 'quotation', 'order' or 'invoice'. Leave it empty when the user did not say.
    """
    reference, comment = (reference or "").strip(), (comment or "").strip()
    if not comment:
        return {"error": "Ask the user what the comment should say."}
    kind = (record_type or "").strip().lower() or ("order" if re.match(r"S-?\d", reference, re.I) else "quotation")
    db = get_analytics_db()
    if kind == "invoice":
        doc = db["invoices"].find_one({"invoiceNumber": _exactly(reference)}, {"invoiceNumber": 1}) if reference else None
        if not doc:
            return _not_found("customer invoice", reference)
        record = {"id": doc["_id"], "label": f"Invoice {doc['invoiceNumber']}", "name": ""}
    elif kind == "order":
        quotes = {q["_id"]: q for q in _versions(reference)}
        orders = list(db["checkouts"].find({"quoteId": {"$in": list(quotes)}}, {"RefId": 1, "quoteId": 1}))
        if not orders:
            return _not_found("sales order", reference)
        if len(orders) > 1:
            return {"error": f"There are several sales orders for it: {', '.join(str(o.get('RefId')) for o in orders)}. Ask the user which one."}
        record = {"id": orders[0]["_id"], "label": f"Sales order {orders[0].get('RefId')}", "name": quotes[orders[0]["quoteId"]].get("projectName") or ""}
    elif kind == "quotation":
        found = _versions(reference)
        if not found:
            return _not_found("quotation", reference)
        record = {"id": found[-1]["RefId"], "label": f"Quotation {found[-1]['RefId']}", "name": found[-1].get("projectName") or ""}  # its versions share their comments
    else:
        return {"error": "Comments can be added to a quotation, a sales order or a customer invoice only. Tell the user."}
    return {"card": serialize_mongo({"kind": f"{kind}_comment", "record": {"type": kind, **record}, "values": {"comment": comment}})}


# The kinds of card, as the app names the ones this person's role may save.
OUTCOME = "quotation_outcome"
COMMENT_KINDS = {"quotation_comment": "quotations", "order_comment": "sales orders", "invoice_comment": "customer invoices"}
_CHANGE_NAMES = {"outcome": "changing a quotation's outcome", "comment": "adding a comment"}


def _comment_tool(actions: List[str]) -> Callable[..., Dict[str, Any]]:
    """suggest_comment, for the kinds of record this person's role may comment on."""
    @functools.wraps(suggest_comment)
    def tool(*args: Any, **kwargs: Any) -> Dict[str, Any]:
        res = suggest_comment(*args, **kwargs)
        kind = res.get("card", {}).get("kind")
        if kind and kind not in actions:
            return {"error": f"The user's role in the ERP does not allow comments on {COMMENT_KINDS[kind]}. Tell the user."}
        return res
    return tool

_REF = r"[A-Z]{0,3}-?\d+[A-Z]{2,}\w*"
_RECORD = rf"(quot\w*|sales orders?|orders?|invoices?|{_REF})"
_VERB = r"\b(mark|set|update|change|move|put|record|make|log|add|leave|save|post|write)\b"
_ASKING = re.compile(r"^\s*(how|what|which|who|when|why|where|did|do|does|is|are|was|were|has|have|show|list|find)\b|\bhow (to|do|does|can)\b", re.I)
_OUTCOME = re.compile(rf"{_VERB}[^.?!\n]{{0,80}}\b(won|lost|hold|outcome)\b|\bwe(['’]ve| have)? (won|lost) (the |this |that )?(quot\w*|one|{_REF})", re.I)
# "put order S9GN on hold" or "mark the job as lost" is about another record, unless the sentence names a quotation.
_OTHER_RECORD = re.compile(r"\b(orders?|jobs?|pos?|purchase|invoices?|machines?|milestones?|suppliers?)\b", re.I)
_COMMENT = re.compile(rf"{_VERB}[^.?!\n]{{0,60}}\bcomments?\b|^\s*(please )?comment on\b|{_VERB}[^.?!\n]{{0,40}}\bnotes?\b[^.?!\n]{{0,30}}\b(on|to|in|for|against|under) (the |this |my |our )?{_RECORD}", re.I)

# A comment asked for without its text: "add a comment to 9GN", "add a note on this quote".
_NO_TEXT = re.compile(rf"\b(comments?|notes?)( (on|to|in|for|against|under) (the |this |my |our )?({_RECORD}|it|this)( {_REF})?( V-?\d+)?)?\W*$", re.I)
ASK_COMMENT = "What should the comment say? I'll put it on a card for you to check and save."


def asked_changes(text: str) -> Set[str]:
    """The kinds of change this message asks for. A question about a change ("how do I mark a quote as lost") asks for none."""
    if not text or _ASKING.search(text):
        return set()
    kinds = set()
    if _OUTCOME.search(text) and (re.search(r"\b(quot\w*|outcome)\b", text, re.I) or not _OTHER_RECORD.search(text)):
        kinds.add("outcome")
    if _COMMENT.search(text):
        kinds.add("comment")
    return kinds


def _cards_shown(actions: Optional[List[str]]) -> bool:
    """MES sign-ins read MES data only, and every card is about a MAKE record."""
    return actions is not None and (current_user() or {}).get("source") != "mes"


def comment_without_text(text: str, actions: Optional[List[str]]) -> bool:
    return _cards_shown(actions) and bool(COMMENT_KINDS.keys() & set(actions)) and asked_changes(text) == {"comment"} and bool(_NO_TEXT.search(text))


def card_request(text: str, earlier_user_texts: List[str], actions: Optional[List[str]]) -> Tuple[List[Callable[..., Any]], str]:
    """(card tools to offer for this message, the rules to put at its end); nothing unless the person asks for a change.
    A short reply such as "out of capacity" or "make it 9GN" still belongs to the change asked for just before."""
    if not _cards_shown(actions):
        return [], ""
    asked = asked_changes(text)
    if not asked and earlier_user_texts and comment_without_text(earlier_user_texts[-1], actions) and not _ASKING.search(text):
        asked = {"comment"}  # the answer to "what should the comment say?", however long
    elif not asked and len(text.split()) <= 12 and not _ASKING.search(text) and classify_intent(text) == "unknown":
        asked = next((kinds for kinds in map(asked_changes, reversed(earlier_user_texts[-2:])) if kinds), set())
    if not asked:
        return [], ""
    tools = []
    if "outcome" in asked and OUTCOME in actions:
        tools.append(suggest_quotation_outcome)
    if "comment" in asked and COMMENT_KINDS.keys() & set(actions):
        tools.append(_comment_tool(actions))
    if not tools:
        return [], ("CHANGE RULES: you cannot change any record. The user's role in the ERP does not allow "
                    f"{' or '.join(_CHANGE_NAMES[k] for k in sorted(asked))}. If that is what they ask for, say so in one or two lines and that an administrator "
                    "manages roles. Never say that anything was saved.")
    return tools, (
        "CHANGE RULES: you cannot change any record, and typing 'yes' or 'save it' saves nothing: only the user's click on Save on a card does. If the user "
        f"asks for a change, call {' or '.join(t.__name__ for t in tools)}, which shows them that card. Pass only what the user said: never make up a "
        "reason, a remark or a comment. 'This' means the record they have open. If the record, the outcome or the comment's text is missing, ask for it instead. "
        "Never say a change was made. If asked whether one was saved, look the record up.")


def cards_from(tool_results: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """The cards among one round's tool results."""
    cards = []
    for block in tool_results:
        for part in block.get("toolResult", {}).get("content", []):
            card = json.loads(part["text"]).get("card") if part.get("text", "").startswith('{"card"') else None
            if card:
                cards.append(card)
    return cards


_CARD_INTRO = "I prepared this change on a card for you to check. It is saved only if you click Save on the card."
_CARD_RECORD = re.compile(r"^- (.+?): (?:outcome |add a comment)", re.M)


def without_card_turns(messages: List[ChatMessage]) -> List[ChatMessage]:
    """The chat with each request for a card, and the reply that came with the card, cut down to the record they were about.
    For an email to a customer: an outcome, its reason and a comment are internal, and with them in the chat the model wrote
    them into the email although a rule told it not to."""
    kept: List[ChatMessage] = []
    for m in messages:
        if m.role in ("assistant", "model") and _CARD_INTRO in m.content:
            records = " and ".join(dict.fromkeys(_CARD_RECORD.findall(m.content)))
            if kept and kept[-1].role == "user":
                kept[-1] = kept[-1].model_copy(update={"content": f"I am working on {records}."})
            m = m.model_copy(update={"content": f"OK, {records}."})
        kept.append(m)
    return kept


def cards_text(cards: List[Dict[str, Any]]) -> str:
    """The reply that goes with the cards. It is fixed text, so it can never claim that something was saved."""
    def line(card: Dict[str, Any]) -> str:
        label, values = card["record"]["label"], card["values"]
        if card["kind"] in COMMENT_KINDS:
            return f"{label}: add a comment"
        return f"{label}: outcome {values['outcome']}" + (f" ({values['reason']})" if values["reason"] else "")
    return f"{_CARD_INTRO}\n\n" + "\n".join(f"- {line(c)}" for c in cards)


_CLAIM = re.compile(r"\b(I['’]ve|I have|has been|have been|is now|successfully)\b[^.\n]{0,40}\b(marked|added|saved|updated|recorded|changed|set)\b", re.I)


def not_saved_note(reply: str) -> str:
    """A correction for a reply that says a change was made although no card was shown (empty otherwise)."""
    return "\n\n_Nothing has been changed: a record changes only when you click Save on a card here, or in the app itself._" if _CLAIM.search(reply) else ""
