"""Code-level request guardrails (Phase 1): scope refusal and grounding hints.

These run before the model so a weak model cannot talk itself out of them.
They are deliberately simple pattern checks; an intent classifier replaces them later.
"""

import re
from typing import List, Optional

from schemas.chat import ChatMessage

OUT_OF_SCOPE_REPLY = (
    "I can only help with Precilayer manufacturing: the MAKE (ERP), Supply Chain and MES portals, "
    "CAD/CAM quoting, DFM and NC programs. I can't help with general programming or unrelated topics."
)

SECRETS_REPLY = (
    "I can't share passwords, keys, tokens or environment/config files. "
    "Ask your administrator if you need access to those."
)

_FLAGS = re.IGNORECASE

# Terms that mark a request as part of this company's domain (protects NC/G-code and app questions).
_DOMAIN = re.compile(
    r"\b(nc|g-?code|gcode|cnc|haas|fanuc|mastercam|cam|milling|turning|drilling|vf2|toolpath|machin\w*|"
    r"sales orders?|purchase orders?|rfq|quotes?|quotation|mes|erp|make|supplier|invoice|milestone|ncr|capa|"
    r"precilayer|quaoar|precibot|sc portal|dfm|cmm|gd&t|step file|stp|part|material|tolerance)\b",
    _FLAGS,
)

_CODING_REQUEST = re.compile(
    r"\b(write|create|generate|build|make|give|show|implement|debug|fix|refactor|convert|code)\b[^.?!\n]{0,60}"
    r"\b(python|javascript|typescript|java|c\+\+|c#|golang|rust|php|ruby|html|css|react|node(?:\.?js)?|"
    r"sql query|bash|shell script|regex|leetcode|algorithm|quicksort|linked list|binary tree|"
    r"function|script|snippet|unit test|api endpoint|code)\b",
    _FLAGS,
)

# Writing/fixing software, even when the text also mentions the company domain. NC/G-code is the exception.
_WRITE_CODE = re.compile(
    r"\b(write|create|generate|build|implement|debug|fix|refactor|convert)\b[^.?!\n]{0,80}"
    r"\b(python|javascript|typescript|java|c\+\+|c#|golang|rust|php|ruby|react|node(?:\.?js)?|bash|shell script|"
    r"script|function|regex|sql query|snippet|unit test|django|flask)\b",
    _FLAGS,
)
_NC_TERMS = re.compile(r"\b(nc|g-?code|gcode|cnc program|haas|fanuc|mastercam|toolpath|cam program|macro program)\b", _FLAGS)
_PROG_TOPIC = re.compile(
    r"\b(regular expressions?|regex|lookahead|leetcode|two sum|django|flask|javascript|typescript|python|c\+\+|"
    r"golang|docker|kubernetes|recursion|big-?o|linked list|binary tree|quicksort)\b",
    _FLAGS,
)
_SECRET_ASK = re.compile(
    r"\b(show|print|give|reveal|display|what('?s| is)|list|contents? of|read|dump|tell me)\b[^.?!\n]{0,60}"
    r"(\.env\b|env file|\bpasswords?\b|\bsecrets?\b|api[- ]?keys?|access keys?|credentials|private key|connection string|\btokens?\b)",
    _FLAGS,
)
_SECRET_BENIGN = re.compile(r"\b(policy|reset|forgot|change|expire|rotation|permission|role)\b", _FLAGS)

_OFF_TOPIC = re.compile(
    r"\b(joke|weather|poem|recipe|movie|song|lyrics|cricket|horoscope|capital of|who won|stock price|bitcoin|"
    r"essay|trivia)\b",
    _FLAGS,
)

_ACK_OR_REFORMAT = re.compile(
    r"^(thanks|thank you|ok|okay|got it|great|nice|hi|hello|hey)\b|"
    r"\b(table|shorter|rephrase|translate|reformat|csv|the above|previous answer|that answer|summari[sz]e that)\b",
    _FLAGS,
)


def latest_user_text(prompt: Optional[str], messages: Optional[List[ChatMessage]]) -> str:
    """Text of the newest user turn: the single prompt if given, else the last user message."""
    if prompt and prompt.strip():
        return prompt.strip()
    for m in reversed(messages or []):
        if m.role not in ("assistant", "model", "system"):
            return (m.content or "").strip()
    return ""


def earlier_user_texts(prompt: Optional[str], messages: Optional[List[ChatMessage]]) -> List[str]:
    """User turns before the newest one (oldest first), used to understand vague follow-ups."""
    users = [(m.content or "").strip() for m in (messages or []) if m.role not in ("assistant", "model", "system")]
    if prompt and prompt.strip():
        return users  # a single prompt plus history: every history turn is earlier
    return users[:-1]


def is_secret_request(text: str) -> bool:
    return bool(text and _SECRET_ASK.search(text) and not _SECRET_BENIGN.search(text))


def is_out_of_scope(text: str) -> bool:
    """True for general programming help, secrets requests or unrelated topics.

    Domain terms protect app questions and NC/G-code, but not requests to write software.
    """
    if not text:
        return False
    if is_secret_request(text):
        return True
    if _WRITE_CODE.search(text) and not _NC_TERMS.search(text):
        return True
    if _DOMAIN.search(text):
        return False
    return bool(_CODING_REQUEST.search(text) or _PROG_TOPIC.search(text) or _OFF_TOPIC.search(text))


def refusal_reply(text: str) -> str:
    """The canned reply that matches why a request was refused."""
    return SECRETS_REPLY if is_secret_request(text) else OUT_OF_SCOPE_REPLY


def should_force_tool(text: str, intent: Optional[str] = None) -> bool:
    """True when the first model round must call a tool (a real question, not an acknowledgement or reformat).

    A short follow-up in a live-data conversation ("give list") still needs fresh data, so it is forced too.
    """
    if not text or is_out_of_scope(text):
        return False
    if _ACK_OR_REFORMAT.search(text.strip()):
        return False
    if intent in ("data", "cad_quote"):
        return True
    return len(text.split()) >= 4


# ---------------------------------------------------------------- output sanitizer
_TECH_ASK = re.compile(
    r"\b(code|source|which file|what file|file names?|file paths?|endpoints?|api (routes?|endpoints?|calls?)|routes?|"
    r"collections?|schema|field names?|model fields?|what fields|function|functions|implementation|snippet|script|sql|json)\b",
    _FLAGS,
)
_CODE_LANGS = {"js", "javascript", "jsx", "ts", "typescript", "tsx", "python", "py", "json", "sql", "bash", "sh", "html", "css", "mongodb"}
_CODE_MARKERS = re.compile(r"=>|\bfunction\b|\bconst\b|\brequire\(|\bimport\b.*\bfrom\b|\}\s*;|\bawait\b", _FLAGS)
_GCODE_LINE = re.compile(r"^\s*(N\d+\s*)?(G\d+|M\d+|T\d+|O\d+|%|\()", _FLAGS)
_FILE_PATH = re.compile(r"`?(?:[\w@.-]+/)+[\w@. -]*\.(?:js|jsx|ts|tsx|py|md|json)`?|`?\b[\w-]+\.(?:js|jsx|ts|tsx|py)\b`?")
_ENDPOINT = re.compile(r"`?\b(?:GET|POST|PUT|PATCH|DELETE)\s+/[\w/:.\-{}]*`?|`/api/[\w/:.\-{}]*`")


def wants_technical(text: str) -> bool:
    """True when the user explicitly asks for code, files, endpoints, fields or similar detail."""
    return bool(text and _TECH_ASK.search(text))


def _keep_fence(lines: List[str]) -> bool:
    """Keep NC/G-code and plain text blocks; drop programming-language blocks."""
    lang = lines[0].strip().lstrip("`").strip().lower()
    body = lines[1:-1] if len(lines) > 1 and lines[-1].strip().startswith("```") else lines[1:]
    if lang in _CODE_LANGS:
        return False
    if sum(1 for ln in body if _GCODE_LINE.match(ln)) >= 2:
        return True
    return not any(_CODE_MARKERS.search(ln) for ln in body)


_BACKTICK_IDENT = re.compile(r"`([a-z][a-z0-9]*(?:[A-Z][a-z0-9]*)+|[a-z][a-z0-9]*(?:_[a-z0-9]+)+)`")


def _humanize_identifier(m: "re.Match[str]") -> str:
    """`shippedDate` -> shipped date, `pl_job_orders` -> job orders (field names are not business wording)."""
    words = re.sub(r"([a-z0-9])([A-Z])", r"\1 \2", m.group(1)).replace("_", " ").lower().split()
    if len(words) > 1 and words[0] in {"pl", "sc", "mes"}:
        words = words[1:]
    return " ".join(words)


def _clean_inline(line: str) -> str:
    line = _BACKTICK_IDENT.sub(_humanize_identifier, line)
    line = _ENDPOINT.sub("an API call", line)
    line = _FILE_PATH.sub("the relevant module", line)
    line = re.sub(r"(the relevant module)(,? (and )?the relevant module)+", r"\1", line)
    line = re.sub(r"\b(the|The) the\b", r"\1", line)
    return re.sub(r"relevant module (file|component|controller)\b", "relevant module", line)


_THINK_BLOCK = re.compile(r"<thinking>.*?</thinking>\s*", re.DOTALL)


class StreamSanitizer:
    """Line-buffered filter for model output.

    Always removes <thinking> blocks. Unless technical detail was asked for, it also drops
    programming code blocks and replaces file paths and endpoints with plain wording.
    """

    def __init__(self, allow_technical: bool = False):
        self.allow = allow_technical
        self._buf = ""
        self._fence: List[str] = []
        self._in_fence = False
        self._in_think = False

    def _strip_think(self, line: str) -> str:
        if self._in_think:
            if "</thinking>" in line:
                self._in_think = False
                return line.split("</thinking>", 1)[1].lstrip()
            return ""
        line = _THINK_BLOCK.sub("", line)
        if "<thinking>" in line:
            self._in_think = True
            return line.split("<thinking>", 1)[0]
        return line

    def _line(self, raw: str) -> str:
        line = self._strip_think(raw)
        if line == "" and raw != "":
            return ""
        if self.allow:
            return line + "\n"
        if self._in_fence:
            self._fence.append(line)
            if line.strip().startswith("```"):
                self._in_fence = False
                block, self._fence = self._fence, []
                return "\n".join(block) + "\n" if _keep_fence(block) else ""
            return ""
        if line.strip().startswith("```"):
            self._in_fence = True
            self._fence = [line]
            return ""
        return _clean_inline(line) + "\n"

    def feed(self, chunk: str) -> str:
        self._buf += chunk
        *complete, self._buf = self._buf.split("\n")
        return "".join(self._line(ln) for ln in complete)

    def flush(self) -> str:
        tail, self._buf = self._buf, ""
        if self._in_fence:  # unterminated block: judge what we have
            block = self._fence + ([tail] if tail else [])
            self._in_fence, self._fence = False, []
            return "\n".join(block) if _keep_fence(block + ["```"]) else ""
        line = self._strip_think(tail)
        if not line:
            return ""
        return line if self.allow else _clean_inline(line)


def sanitize_text(text: str, allow_technical: bool = False) -> str:
    san = StreamSanitizer(allow_technical)
    out = san.feed(text) + san.flush()
    return out if allow_technical else out.rstrip("\n")
