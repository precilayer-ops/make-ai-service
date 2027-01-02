"""Rule-based intent routing: pick the few tools that fit a question instead of offering all of them.

Narrowing only happens on a confident match; anything ambiguous keeps the full tool set, so a wrong
guess can never remove a tool the question needs.
"""

import re
from typing import Any, Callable, Dict, List, Optional

_I = re.IGNORECASE

_CAD = re.compile(r"\b(step file|\.step|\.stp|quote (this|the|my) part|estimate (the )?(cost|price)|machine time|cycle time of)\b", _I)
_NC = re.compile(r"\b(nc program|nc code|g-?code|gcode|setup sheet|cam setup|post processor|mastercam|toolpath)\b", _I)
# A controller or machine brand alone ("downtime on the HAAS UMC500") is a data question when it carries a data cue.
_NC_BRAND = re.compile(r"\b(haas|fanuc)\b", _I)
_DATA = re.compile(
    r"\b(how many|total|top \d+|count of|average|overdue|revenue|turnover|sales (by|in|for)|list (of )?(all |the )?|"
    r"which (customers?|suppliers?|vendors?)|wip|downtime|breakdowns?|active jobs?|jobs (are )?(overdue|on hold)|needs? attention|my (next )?(job|jobs|shift|machine|hours|work|tasks?)|what should i (do|work)|scrap|roster|who (is|are|was|were) (on|working|running|absent|off)|anyone (working|clocked)|clock(ed)?[- ]?(in|out)|hours (did|worked|logged)|overtime|reject(ion)? rate|first[- ]pass|pass rate|overdue (pm|maintenance|capas?)|pm (due|plan)|open (pos?|orders?|ncrs?)|win rate|ranking|ready to (ship|dispatch)|late (pos?|purchase orders?|orders?|jobs?|deliver(y|ies)))\b", _I)
# A period ("this year", "last month") marks a data question, except in a short follow-up, which keeps the earlier intent.
_PERIOD = re.compile(r"\b(this|last|current) (year|month|quarter|week)\b", _I)
_APP = re.compile(
    r"\b(what does [^?.]{0,60}\b(page|module|screen|portal|dashboard)\b|what is (the )?[\w ]{0,40}(module|page|screen|feature|workflow|dashboard)|how (does|do|can) [\w ]{0,60}(work|get|gets|become|happen)|"
    r"how (does|do|is|are|can) [\w ]{0,60}(decide|decides|generated|created|processed|process|stored|priced|validated|sent|updated|assigned)|"
    r"how (does|do|is|are|can) [^?.]{0,80}\b(erp|mes|sc portal|portal|quaoar|module)\b|"
    r"how is [\w ]{0,60}(calculated|computed|implemented|handled|decided|closed|completed|approved)|what happens|"
    r"(which|what) (statuses|roles|permissions|stages|states)|what statuses|explain (the )?[\w ]{0,40}(module|page|flow|workflow)|"
    r"where is [\w ]{0,40}(defined|handled)|actual logic|pm2|server logs?)\b", _I)
_CODE_ASK = re.compile(r"\b(endpoints?|api routes?|source code|which (source )?file|model fields?|what fields)\b", _I)
_GENERAL = re.compile(r"\b(gd&t|gdt|feeds? and speeds?|tolerance|surface finish|anodiz\w*|heat treat\w*|chatter|workholding|dfm)\b", _I)
# A request to write a document. Checked before the data and NC cues, which its facts often carry ("breakdown report",
# "HAAS VF2-SS"). An analysis (5-why, 8D, CAPA) is not a draft: there the model is meant to propose the causes.
_DRAFT = re.compile(
    r"^\s*(please |pls |kindly |can you |could you |help me |i need (you )?to )?(write|draft|compose|prepare)\b[^.?!:\n]{0,40}?"
    r"\b(e-?mails?|mails?|letters?|messages?|notes?|memos?|repl(y|ies)|notices?|reports?|handovers?|ncrs?)\b", _I)
_ANALYSIS = re.compile(r"\b(5[- ]?whys?|8d|capa|fmea|fishbone|root cause analysis)\b", _I)


def _written_analysis(text: str) -> bool:
    """Is the document asked for an analysis ('write an 8D report', 'draft a 5-why for NCR …')? Only the words between
    the verb and the document count, so an email about an 8D is still a draft."""
    m = _DRAFT.search(text)
    return bool(m and _ANALYSIS.search(m.group(0)))


_LETTER = re.compile(r"\b(e-?mails?|mails?|letters?|messages?|repl(y|ies)|notices?)$", _I)
_INSIDE = re.compile(
    r"\b(team|colleagues?|managers?|management|supervisors?|operators?|directors?|boss|internal(ly)?|sales owner|"
    r"outcomes?|won(?!['’]?t)|lost|on hold|(admin )?comments?)\b", _I)


def outside_letter(text: str) -> bool:
    """Is this a request for an email or letter to someone outside the company? Not a report or a note, not one for the
    team, and not one that itself asks about the outcome or the comments."""
    m = _DRAFT.search(text)
    return bool(m and _LETTER.search(m.group(0)) and not _INSIDE.search(text))


_TO = r"\b(to|for|ask|tell|remind|e-?mail) (the |our |this |that |their )?"
_TO_SUPPLIER = re.compile(_TO + r"(supplier|vendor)", _I)
_TO_CUSTOMER = re.compile(_TO + r"(customer|client|buyer)", _I)
_SUPPLIER = re.compile(r"\b(supplier|vendor)", _I)
_CUSTOMER = re.compile(r"\b(customer|client|buyer)", _I)
_SUPPLIER_PAGE = re.compile(r"OPEN RECORD: the user has (purchase order|supplier bill|supplier RFQ|supplier offer) ")


def supplier_letter(text: str, page_note: str = "") -> bool:
    """Is this letter for a supplier? By whom it is written to, else by who is mentioned, else ("write them an email") by the
    page it is asked on."""
    for pattern, answer in ((_TO_SUPPLIER, True), (_TO_CUSTOMER, False), (_SUPPLIER, True), (_CUSTOMER, False)):
        if pattern.search(text):
            return answer
    return bool(_SUPPLIER_PAGE.match(page_note))

_BASE = {"get_knowledge_reference"}
_CODE = {"find_in_code", "read_code_file", "search_codebase", "read_pm2_logs"}
_CAD_TOOLS = {"estimate_cad_part_cost", "get_manufacturing_master_data", "get_cam_setup_and_tooling_advice"}
_NC_GENERATORS = {"generate_haas_nc_program", "lint_nc_program"}
# Words that show the person is working on a machining program. Without one of them (and not an NC intent) the
# generators are not offered, so "open ncrs" or "who owns them" can never turn into a G-code program.
_NC_HINT = re.compile(r"\b(nc|cnc|g-?code|gcode|haas|fanuc|program|facing|drill(ing)?|holes?|pockets?|toolpath|g\d{1,3}|m\d{1,3})\b", _I)
# get_mes_production_and_wip_summary finds a named part or job in MES (status, material, quantity): a MES sign-in has no
# other way to look one up, since get_cam_setup_and_tooling_advice reads MAKE.
_NC_TOOLS = {"get_manufacturing_master_data", "get_cam_setup_and_tooling_advice", "get_mes_resources_and_inventory",
             "get_mes_production_and_wip_summary", "generate_haas_nc_program", "lint_nc_program"}


def classify_intent(text: str) -> str:
    """One of: cad_quote, nc_cam, draft, data, app_howto, general_mfg, unknown."""
    if not text:
        return "unknown"
    if re.search(r"\bquaoar\b", text, _I) and _APP.search(text):
        return "app_howto"
    if _CODE_ASK.search(text):
        return "app_howto"
    if _DRAFT.search(text) and not _written_analysis(text):
        return "draft"
    if _CAD.search(text):
        return "cad_quote"
    if _NC.search(text):
        return "nc_cam"
    if _DATA.search(text) or (_PERIOD.search(text) and not _is_followup(text)):
        return "data"
    if _NC_BRAND.search(text):
        return "nc_cam"
    if _GENERAL.search(text):
        return "general_mfg"
    if _APP.search(text):
        return "app_howto"
    return "unknown"


def resolve_intent(text: str, earlier_user_texts: List[str]) -> str:
    """Intent of this message; a vague follow-up ("give list", "and last year") inherits the most recent clear one."""
    intent = classify_intent(text)
    if intent != "unknown":
        return intent
    if not _is_followup(text):  # a new topic in the same chat must not inherit the previous question's intent
        return "unknown"
    for earlier in reversed(earlier_user_texts[-3:]):
        prior = classify_intent(earlier)
        if prior != "unknown":
            # a follow-up to a draft ("why is it late?") asks about it: the draft rules would only write the draft again
            return "data" if prior == "draft" else prior
    return "unknown"


_FOLLOWUP = re.compile(
    r"^(and|also|then|so|what about|how about|why|how does (it|that|this)|how do (they|these|those)|does (it|that|this)|"
    r"is (it|that|this)|can (it|they|i)|give|show|list|more|same|tell me more|"
    r"check|re-?check|double[- ]check|verify|try|retry|redo|refresh|look)\b|"
    r"\b(it|its|that|this|they|them|those|these|there|same|again|are you sure|still|wrong|incorrect)\b",
    _I,
)


def nc_context(text: str, earlier_user_texts: List[str]) -> str:
    """The text that decides whether the NC program generators are offered: this message, plus the previous one
    only when this message is a short follow-up to it. A new topic in the same chat does not inherit an NC question."""
    if followup_note(text, earlier_user_texts):
        return f"{earlier_user_texts[-1]} {text}"
    return text


def _is_followup(text: str) -> bool:
    return bool(text) and len(text.split()) <= 12 and bool(_FOLLOWUP.search(text.strip()))


_PERIOD = re.compile(
    r"\b((19|20)\d\d|\d\d-\d\d|fy ?\d*|ytd|annual(ly)?|years?|yearly|quarter(s|ly)?|q[1-4]|months?|monthly|weeks?|weekly|days|"
    r"since|jan(uary)?|feb(ruary)?|mar(ch)?|apr(il)?|(in|of|since|until|by|from|to) may|may \d+|june?|july?|aug(ust)?|sept?(ember)?|"
    r"oct(ober)?|nov(ember)?|dec(ember)?)\b",
    _I,
)


def names_period(text: str, earlier_user_texts: List[str]) -> bool:
    """True when the message, or one of the last few questions when it is a short follow-up, names a year or another period."""
    if _is_followup(text):
        text = " ".join([*earlier_user_texts[-3:], text])
    return bool(_PERIOD.search(text or ""))


def followup_note(text: str, earlier_user_texts: List[str]) -> str:
    """For a short follow-up, a note telling the model which earlier question it continues (empty otherwise)."""
    if not earlier_user_texts or not _is_followup(text):
        return ""
    prev = earlier_user_texts[-1].strip()
    if not prev:
        return ""
    return (
        "\n\nCONVERSATION CONTEXT: the user's latest message is a follow-up. Read it as a continuation of their previous "
        f"question: \"{prev[:300]}\". Keep that same subject (for example the same screen, record type or company) when "
        "you answer and when you build any search or tool query; do not switch to a broader topic. If the earlier answer "
        "was wrong or too narrow and the user is clarifying, redo it on the clarified basis. If it asks for a list (such as "
        "'give list' or 'show them'), list the records the earlier answer counted, with the tool that lists them, not the "
        "counts or a breakdown again."
    )


def draft_note(intent: str, text: str) -> str:
    """For a request to write a document, the rules that keep the draft to the facts; for a request to write an analysis
    (an 8D, a 5-why), the rule that it is written even when the records show nothing; empty otherwise. The router puts
    them at the end of the latest message: from the system prompt they did not stop the model's stock email phrases, and
    without one an 8D for a part MES has no job for was refused about one time in three."""
    if intent != "draft":
        if _written_analysis(text):
            return (
                "ANALYSIS RULES: write the full analysis now, even if no record was found or the records show nothing; say "
                "that in one line after it. Where the records give no cause or action, give possible ones from general "
                "manufacturing practice, labelled as possible. Put each detail you do not have in brackets."
            )
        return ""
    return (
        "DRAFT RULES: write the document in full now, even if no record was found or the records show nothing; say that in "
        "one line after it. Use the user's facts as given and what the records show (such as the customer and order "
        "number). Add nothing else: no reason beyond the user's words (not 'unforeseen', not 'from our supplier'), nothing "
        "about the part or how the problem was found that the user did not say (not that it meets specification or works, "
        "not 'found at inspection'), no effect on anyone, and no promise (not 'actively working', not 'expedite', not "
        "'priority', not 'tracking details', not a new date). To a customer, never name a supplier or a supplier purchase "
        "order, and never give a cost, a margin or an internal status (such as Draft or In QC): a cause you found in the "
        "records goes in the line after the draft, for the user to decide. Never tell a customer a "
        "quotation's outcome (WON, LOST, HOLD), its reason or remarks, or an admin comment, even if they came up earlier in "
        "this chat, unless this message asks you to: say it in the line after the draft. Greet the customer by the name in the records. "
        "Put each detail you do not have in brackets, such as "
        "[Reason for the delay]; possible causes or actions, where the document has a place for them, are labelled as possible. "
        "After the draft, write a line with only ---, then say in one line which details are placeholders, and in another anything in the records that speaks "
        "against sending it, such as an invoice that is still a draft, already paid or not due yet."
    )


# The user disputes an earlier answer or says what it contained ("why did you leave out 1051BA-1691? it is in final QC",
# "why did you say the delay is from our supplier?", "your list doesn't match the count").
_CHALLENGE = re.compile(
    r"\b(are you sure|wrong|incorrect|not (right|correct)|(does ?n.?t|does not|do ?n.?t|do not) match|"
    r"you (said|wrote|told|mentioned|claimed|left out|missed|forgot|skipped)|"
    r"why did you (say|write|leave|miss|put|mention|include|add|skip|forget|give)|check (it |that |this )?again|"
    r"re-?check|double[- ]check)\b", _I)


def challenge_note(text: str, answered_before: bool) -> str:
    """When the user questions an earlier answer, the rule to check before agreeing (empty otherwise). Asked "why did you
    leave out 1051BA-1691? It is in final QC", the model agreed and made up the job's QC details (MES had it In
    Programming); asked why its draft blamed a supplier, it owned up to words it never wrote."""
    if not answered_before or not _CHALLENGE.search(text or ""):
        return ""
    return (
        "CHALLENGE RULES: the user is questioning an earlier answer. Check before you agree with anything: look up any "
        "record the user names with a tool now, and compare anything the user says you wrote with your earlier messages "
        "above. Agree only with what a tool result or your earlier message shows. If the records differ from what the "
        "user says, say what they show; if you did not write what the user says, say so and quote what you did write. "
        "Never give a record's details (status, quantity, dates, machines) that no tool returned. If your earlier answer "
        "was right, keep it and say you checked."
    )


def callable_tools(offered: List[Callable[..., Any]], permitted: List[Callable[..., Any]]) -> Dict[str, Callable[..., Any]]:
    """The tools a call may run, by name: those offered for this intent plus any other tool this person may use. Narrowing
    shortens the list the model sees; when the model still asks for a permitted tool by name, it runs instead of failing
    (a failed call left the model to answer without the data). The NC program generators stay out unless offered."""
    offered_names = {t.__name__ for t in offered}
    return {t.__name__: t for t in permitted if t.__name__ in offered_names or t.__name__ not in _NC_GENERATORS}


def select_tools(intent: str, tools: List[Callable[..., Any]], context: Optional[str] = None) -> List[Callable[..., Any]]:
    """Tools offered for this intent; the full list when the intent is unknown.

    `context` is the current message plus the last few earlier ones. When given, the NC program generators are
    dropped from the "data" and "unknown" sets unless it shows the conversation is about machining programs.
    """
    if context is not None and intent in ("data", "unknown") and not _NC_HINT.search(context):
        tools = [t for t in tools if t.__name__ not in _NC_GENERATORS]
    names = {t.__name__ for t in tools}
    if intent == "app_howto":
        keep = _BASE | _CODE
    elif intent == "cad_quote":
        keep = _BASE | _CAD_TOOLS
    elif intent == "nc_cam":
        keep = _BASE | _NC_TOOLS
    elif intent == "general_mfg":
        keep = _BASE | {"get_manufacturing_master_data"}
    elif intent in ("data", "draft"):
        keep = names - _CODE - (_CAD_TOOLS - {"get_manufacturing_master_data"})
        if intent == "draft":  # a machine named in a report ("HAAS VF2-SS") is no request for a program
            keep -= _NC_GENERATORS
    else:
        return list(tools)
    chosen = [t for t in tools if t.__name__ in keep]
    return chosen or list(tools)
