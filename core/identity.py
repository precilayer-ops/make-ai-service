"""Who is asking. Set once per request (api/deps.py) and read by tools that answer "my job", "my hours", "my shift"."""

import re
from contextvars import ContextVar
from typing import Any, Dict, List, Optional

_current: ContextVar[Optional[Dict[str, Any]]] = ContextVar("current_user", default=None)


def set_current_user(user: Optional[Dict[str, Any]]) -> None:
    _current.set(user)


def current_user() -> Optional[Dict[str, Any]]:
    return _current.get()


_ME = re.compile(r"^\s*(me|my|myself|mine|i|self)\s*$", re.I)


def is_me(text: Optional[str]) -> bool:
    return bool(text and _ME.match(text))


def operator_names(db, user: Optional[Dict[str, Any]]) -> List[str]:
    """Every spelling of this person used in the shop-floor data: MES user name, display name, e-mail local part.

    Roster rows use the user name (anil_yadav); time logs use the display name (Anil Yadav).
    """
    if not user:
        return []
    names: List[str] = []
    for key in ("username", "name"):
        if user.get(key):
            names.append(str(user[key]))
    ors: List[Dict[str, Any]] = []
    if user.get("username"):
        ors.append({"username": {"$regex": "^" + re.escape(str(user["username"])) + "$", "$options": "i"}})
    if user.get("email"):
        ors.append({"email": {"$regex": "^" + re.escape(str(user["email"])) + "$", "$options": "i"}})
    if ors:
        rec = db["users"].find_one({"$or": ors}, {"username": 1, "firstName": 1, "lastName": 1})
        if rec:
            if rec.get("username"):
                names.append(rec["username"])
            full = f"{rec.get('firstName') or ''} {rec.get('lastName') or ''}".strip()
            if full:
                names.append(full)
    seen, out = set(), []
    for n in names:
        k = re.sub(r"[^a-z0-9]", "", n.lower())
        if k and k not in seen:
            seen.add(k)
            out.append(n)
    return out
