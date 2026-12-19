"""UI map extraction for the knowledge pack (deterministic, no LLM).

For every frontend screen it records what each button does (label -> handler -> API call -> backend function
-> data written), which labels the user sees for which data fields, and what the screen loads. The facts come
only from the code; nothing is guessed. Helpers from build_knowledge_pack are passed in (`h`) to avoid a
circular import.
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Tuple

HTTP = "get|post|put|patch|delete"
_CALL_HTTP = re.compile(rf"\b[\w$]+\s*\.\s*({HTTP})\s*(?:<[^>(]*>)?\(\s*(`[^`]*`|'[^']*'|\"[^\"]*\")")
_CALL_APIREQ = re.compile(rf"\bapiRequest\(\s*['\"]({HTTP.upper()})['\"]\s*,\s*(`[^`]*`|'[^']*'|\"[^\"]*\")")
_CALL_APIFETCH = re.compile(
    r"\b(?:apiFetch|apiGet|apiPost|authFetch|request)\(\s*(`[^`]*`|'[^']*')\s*(?:,\s*\{([^{}]*(?:\{[^{}]*\}[^{}]*)*)\})?", re.S)
_CALL_FETCH = re.compile(r"\bfetch\(\s*(`[^`]*`|'[^']*')\s*,\s*\{[^}]*?method:\s*['\"](\w+)['\"]", re.S)
_SKIP_CALLS = {"preventDefault", "stopPropagation", "e.preventDefault", "e.stopPropagation", "event.preventDefault",
               "if", "for", "while", "switch", "catch", "function", "return", "await", "async", "Boolean", "String",
               "Number", "parseInt", "parseFloat", "Promise", "Array", "Object", "JSON", "console.log", "console.error"}
_SKIP_TAGS = {"div", "tr", "td", "th", "li", "ul", "Row", "Col", "tbody", "thead", "table", "form", "Form", "section", "main"}
_SIDE = [
    (r"\b(sendEmail|sendMail|transporter\.sendMail|sendgrid|mailer)\b", "sends an email"),
    (r"\b(createNotification|sendNotification|notify\w*|pushNotification|io\.emit|socket\.emit)\b", "sends a notification"),
    (r"\b(uploadToS3|s3\.upload|putObject|PutObjectCommand)\b", "stores a file in cloud storage"),
    (r"\bzoho\w*\b", "syncs with Zoho"),
    (r"\bquaoar\w*\b", "calls the Quaoar CAD service"),
    (r"\bwebhook\w*\b", "triggers a webhook"),
]


def norm_url(raw: str) -> str:
    """Template/quoted URL -> '/a/:param/b' without query string."""
    u = raw.strip("`'\"")
    u = re.sub(r"^\$\{[^}]*\}(?=/)", "", u)  # leading ${BASE_URL}/ is the server address, not part of the route
    u = re.sub(r"\$\{[^}]*\}", ":param", u)
    u = u.split("?")[0]
    u = re.sub(r"^https?://[^/]+", "", u)
    return "/" + u.strip("/") if u.strip("/") else "/"


def _cmp_path(p: str) -> str:
    p = re.sub(r"^/api(/v\d+)?", "", p)
    p = re.sub(r":\w+", ":p", p)
    return "/" + p.strip("/")


def exact_body(body: str, h: Any) -> str:
    """The real body of a function whose text starts at `body` (stops at the closing brace, not the next function)."""
    head = body[:900]
    kw = re.match(r"\s*(?:export\s+)?(?:default\s+)?(?:async\s+)?function\b[^(]*\(", head)
    if kw:
        close = h.match_close(body, kw.end() - 1, "(", ")")
        brace = body.find("{", close) if close > 0 else -1
    else:
        arrow = re.search(r"=>\s*", head)
        if not arrow:
            return body[:1500]
        brace = arrow.end() if body[arrow.end():arrow.end() + 1] == "{" else -1
        if brace == -1:
            end = body.find("\n", arrow.end())
            return body[arrow.end():end if end > 0 else 600][:600]
    if brace < 0:
        return body[:1500]
    end = h.match_close(body, brace, "{", "}")
    return body[brace:end + 1] if end > 0 else body[brace:brace + 3000]


def _humanize(name: str) -> str:
    s = re.sub(r"^(handle|on|do)", "", name)
    s = re.sub(r"(?<=[a-z0-9])(?=[A-Z])", " ", s).strip()
    return s[:1].upper() + s[1:] if s else name


def _consts(text: str) -> Dict[str, str]:
    return {m.group(1): m.group(2) for m in re.finditer(r"\bconst\s+([A-Z_][A-Z0-9_]*)\s*=\s*[\"'`]([^\"'`$]+)[\"'`]", text)}


def api_calls_in(text: str, consts: Optional[Dict[str, str]] = None) -> List[Tuple[str, str]]:
    out: List[Tuple[str, str]] = []
    if consts:
        for name, val in consts.items():
            text = text.replace("${" + name + "}", val)
    for m in _CALL_APIFETCH.finditer(text):
        url = norm_url(m.group(1))
        meth = re.search(r"method:\s*['\"](\w+)['\"]", m.group(2) or "")
        if url.startswith("/api") or url.count("/") >= 2:
            out.append(((meth.group(1) if meth else "GET").upper(), url))
    for m in _CALL_HTTP.finditer(text):
        url = norm_url(m.group(2))
        if url.startswith("/") and len(url) > 1:
            out.append((m.group(1).upper(), url))
    for m in _CALL_APIREQ.finditer(text):
        out.append((m.group(1).upper(), norm_url(m.group(2))))
    for m in _CALL_FETCH.finditer(text):
        out.append((m.group(2).upper(), norm_url(m.group(1))))
    return list(dict.fromkeys(out))


def build_api_index(fe: Dict[str, str], h: Any) -> Dict[str, List[Dict[str, str]]]:
    """{function name: [{method, path, file}]} for frontend helper functions that wrap one HTTP call."""
    index: Dict[str, List[Dict[str, str]]] = {}
    for path, text in fe.items():
        if not re.search(rf"\.({HTTP})\s*[<(]|apiRequest\(|fetch\(|apiFetch\(", text):
            continue
        consts = _consts(text)
        for fn in h.extract_functions(path, text):
            calls = api_calls_in(fn["body"][:1500], consts)
            if calls:
                m, u = calls[0]
                index.setdefault(fn["name"], []).append({"method": m, "path": u, "file": path})
        # object-style clients:   export const api = { group: { method: (..) => apiFetch(...) } }
        group = ""
        lines = text.split("\n")
        for i, line in enumerate(lines):
            gm = re.match(r"^ {2}(\w+):\s*\{\s*$", line)
            if gm:
                group = gm.group(1)
                continue
            mm = re.match(r"^ {4}(\w+):\s*(?:async\s*)?\(", line)
            if mm and group:
                chunk = "\n".join(lines[i:i + 14])
                nxt = re.search(r"\n {4}\w+:\s", chunk[1:])
                chunk = chunk[: nxt.start() + 1] if nxt else chunk
                calls = api_calls_in(chunk, consts)
                if calls:
                    index.setdefault(f"{group}.{mm.group(1)}", []).append({"method": calls[0][0], "path": calls[0][1], "file": path})
    return index


_FX_CACHE: Dict[Tuple[int, Tuple[Tuple[str, str], ...]], Dict[str, Any]] = {}


def backend_effects(body: str, entity_aliases: Dict[str, str]) -> Dict[str, Any]:
    """Facts about one backend function: data read/written/deleted, statuses set/checked, side effects, rejections."""
    key = (hash(body), tuple(sorted(entity_aliases.items())))
    if key not in _FX_CACHE:
        _FX_CACHE[key] = _backend_effects(body, entity_aliases)
    return _FX_CACHE[key]


def _backend_effects(body: str, entity_aliases: Dict[str, str]) -> Dict[str, Any]:
    reads: Set[str] = set()
    writes: Set[str] = set()
    deletes: Set[str] = set()
    for alias, ent in entity_aliases.items():
        a = re.escape(alias)
        if re.search(rf"\b{a}\.(find\w*|aggregate|countDocuments|distinct|exists)\(", body):
            reads.add(ent)
        if re.search(rf"\b{a}\.(create|insertMany|update\w*|findByIdAndUpdate|findOneAndUpdate|replaceOne|bulkWrite)\(|new\s+{a}\(", body):
            writes.add(ent)
        if re.search(rf"\b{a}\.(delete\w*|findByIdAndDelete|findOneAndDelete|remove)\(", body):
            deletes.add(ent)
    if re.search(r"\.save\(\)", body):
        writes.update(reads or set())
    status_set = list(dict.fromkeys(re.findall(r"\bstatus\s*[:=]\s*['\"]([\w][\w -]{0,30})['\"]", body)))
    status_checked = list(dict.fromkeys(re.findall(r"\bstatus\s*(?:===?|!==?)\s*['\"]([\w][\w -]{0,30})['\"]", body)))
    side = [label for pat, label in _SIDE if re.search(pat, body, re.I)]
    rejects = list(dict.fromkeys(
        m.group(1) for m in re.finditer(r"status\(\s*4\d\d\s*\)\s*\.\s*(?:json|send)\(\s*\{[^}]*?message:\s*['\"`]([^'\"`$]{4,90})['\"`]", body)))
    return {"reads": sorted(reads), "writes": sorted(writes), "deletes": sorted(deletes), "status_set": status_set,
            "status_checked": status_checked, "side": side, "rejects": rejects[:5]}


def describe_effects(fx: Dict[str, Any]) -> str:
    parts = []
    if fx["writes"]:
        parts.append("saves changes to " + ", ".join(fx["writes"]))
    if fx["deletes"]:
        parts.append("deletes " + ", ".join(fx["deletes"]))
    if fx["status_set"]:
        parts.append("sets status to " + " / ".join(fx["status_set"][:4]))
    if fx["status_checked"]:
        parts.append("only when status is " + " / ".join(fx["status_checked"][:4]))
    if fx["side"]:
        parts.append(", ".join(fx["side"]))
    if fx["rejects"]:
        parts.append("can reject with: " + "; ".join(f'"{r}"' for r in fx["rejects"][:3]))
    if not parts and fx["reads"]:
        parts.append("reads " + ", ".join(fx["reads"]))
    return "; ".join(parts)


# ---------------------------------------------------------------- JSX parsing
def _tag_bounds(text: str, pos: int, h: Any) -> Optional[Tuple[int, int, str]]:
    start = text.rfind("<", 0, pos)
    while start != -1 and not (start + 1 < len(text) and text[start + 1].isalpha()):
        start = text.rfind("<", 0, start)
    if start == -1 or pos - start > 1500:
        return None
    name = re.match(r"<([A-Za-z][\w.]*)", text[start:]).group(1)
    depth, i, quote = 0, start, ""
    while i < len(text) and i - start < 3000:
        c = text[i]
        if quote:
            if c == quote and text[i - 1] != "\\":
                quote = ""
        elif depth == 0 and c in "\"'`":
            quote = c
        elif c == "{":
            depth += 1
        elif c == "}":
            depth -= 1
        elif c == ">" and depth == 0:
            return start, i, name
        i += 1
    return None


def _label_of(attrs: str, text: str, tag_end: int, tag: str) -> str:
    for key in ("text", "label", "title", "aria-label", "tooltip"):
        m = re.search(rf"\b{key}\s*=\s*(?:\"([^\"]*)\"|'([^']*)'|\{{\s*[\"'`]([^\"'`]*)[\"'`]\s*\}})", attrs)
        if m:
            val = next((g for g in m.groups() if g), "").strip()
            if val:
                return val[:70]
    if attrs.rstrip().endswith("/"):
        return ""
    close = text.find(f"</{tag}>", tag_end)
    if close == -1 or close - tag_end > 400:
        return ""
    inner = text[tag_end + 1:close]
    for _ in range(3):
        inner = re.sub(r"\{\s*[\"'`]([^\"'`{}]*)[\"'`]\s*\}", r"\1", inner)
        inner = re.sub(r"\{[^{}]*\}", " ", inner)
    inner = re.sub(r"<[^>]*>", " ", inner)
    inner = re.sub(r"\s+", " ", inner).strip()
    return inner[:70] if re.search(r"[A-Za-z]", inner) else ""


def _handler_info(expr: str) -> Tuple[str, List[str]]:
    expr = expr.strip()
    if re.fullmatch(r"[\w$.]+", expr):
        return expr, [expr]
    body = expr.split("=>", 1)[1] if "=>" in expr else expr
    calls = [c for c in re.findall(r"([A-Za-z_$][\w$.]*)\s*\(", body) if c not in _SKIP_CALLS]
    return (calls[0] if calls else ""), list(dict.fromkeys(calls))


def _dialog_text(body: str) -> List[str]:
    out = []
    for m in re.finditer(r"\b(?:title|content|text)\s*:\s*[\"'`]([^\"'`$]{6,140})[\"'`]", body):
        out.append(m.group(1))
    return out[:2]


def _toasts(body: str) -> List[str]:
    return list(dict.fromkeys(m.group(2) for m in re.finditer(
        r"\b(?:toast|message|notification)\.(success|error)\(\s*[\"'`]([^\"'`$]{4,100})[\"'`]", body)))[:3]


def extract_fields(text: str) -> Tuple[Dict[str, str], List[str]]:
    """({data field: label shown to users}, other labels) from table columns, form items and labelled inputs."""
    pairs: Dict[str, str] = {}

    def add(label: str, field: str) -> None:
        label, field = label.strip(), field.strip()
        if label and field and len(label) <= 60 and re.search(r"[A-Za-z]", label) and field not in pairs:
            pairs[field] = label

    for m in re.finditer(r"\btitle:\s*[\"']([^\"']+)[\"'][^{}]{0,120}?\bdataIndex:\s*[\"'](\w[\w.]*)[\"']", text):
        add(m.group(1), m.group(2))
    for m in re.finditer(r"\bdataIndex:\s*[\"'](\w[\w.]*)[\"'][^{}]{0,120}?\btitle:\s*[\"']([^\"']+)[\"']", text):
        add(m.group(2), m.group(1))
    for m in re.finditer(r"\b(?:header|Header):\s*[\"']([^\"']+)[\"'][^{}]{0,80}?\b(?:key|accessorKey|accessor|field):\s*[\"'](\w+)[\"']", text):
        add(m.group(1), m.group(2))
    for m in re.finditer(r"\b(?:key|accessorKey|accessor|field):\s*[\"'](\w+)[\"'][^{}]{0,80}?\b(?:header|Header|label):\s*[\"']([^\"']+)[\"']", text):
        add(m.group(2), m.group(1))
    for m in re.finditer(r"<[A-Za-z][\w.]*\s[^<>]*?>", text):
        tag = m.group(0)
        lab = re.search(r"\blabel\s*=\s*[\"']([^\"']+)[\"']", tag)
        fld = re.search(r"\b(?:name|k|field|dataKey|htmlFor)\s*=\s*[\"'](\w[\w.]*)[\"']", tag)
        if lab and fld:
            add(lab.group(1), fld.group(1))
    for m in re.finditer(r"<(?:label|Label|FormLabel)\b([^>]*)>([^<{]{2,60})</(?:label|Label|FormLabel)>", text):
        target = re.search(r"htmlFor\s*=\s*[\"'](\w+)[\"']", m.group(1))
        if target:
            add(m.group(2), target.group(1))
        else:
            nxt = re.search(r"\b(?:name|id)\s*=\s*[\"'](\w[\w.]*)[\"']", text[m.end():m.end() + 400])
            if nxt:
                add(m.group(2), nxt.group(1))
    others = []
    for m in re.finditer(r"\blabel\s*=\s*[\"']([^\"']{2,50})[\"']", text):
        if m.group(1) not in pairs.values() and m.group(1) not in others:
            others.append(m.group(1))
    return pairs, others[:20]


def match_route(method: str, url: str, routes: List[Dict]) -> Optional[Dict]:
    want = _cmp_path(url)
    best, best_len = None, 0
    for r in routes:
        if r["method"] != method:
            continue
        full = _cmp_path(r.get("full_path") or r["path"])
        own = _cmp_path(r["path"])
        score = 0
        if full == want:
            score = 1000 + len(full)
        elif want.endswith(full) and full.count("/") >= 2:
            score = 500 + len(full)
        elif full.endswith(want) and want.count("/") >= 2:
            score = 400 + len(want)
        elif own != "/" and own.count("/") >= 2 and want.endswith(own):
            score = 100 + len(own)
        if score > best_len:
            best, best_len = r, score
    return best


def analyse_screen(path: str, text: str, api_index: Dict, routes: List[Dict], funcs_by_name: Dict[str, List[Dict]],
                   entity_aliases_by_file: Dict[str, Dict[str, str]], h: Any) -> Dict[str, Any]:
    defs = {}
    for f in h.extract_functions(path, text):
        at = text.find(f["body"][:120])
        defs[f["name"]] = exact_body(text[at:] if at >= 0 else f["body"], h)
    modal_of = {m.group(2): m.group(1) for m in re.finditer(
        r"<([A-Z]\w+)[^>]*?\b(?:show|open|visible|isOpen)=\{\s*(\w+)\s*\}", text)}
    aliases_fe = h.import_aliases(text)

    consts = _consts(text)
    mutation_src: Dict[str, str] = {}
    for m in re.finditer(r"\b(\w+)\s*=\s*useMutation\s*\(", text):
        end = h.match_close(text, m.end() - 1, "(", ")")
        if end > 0:
            mutation_src[m.group(1)] = text[m.end():end]

    def lookup(n: str) -> Optional[Dict[str, str]]:
        parts = n.split(".")
        for key in (n, ".".join(parts[-2:]), parts[-1]):
            if key in api_index:
                cands = api_index[key]
                if key == parts[-1] and "." in n and len(cands) > 1 and "." not in key:
                    continue
                stem = aliases_fe.get(parts[0])
                return next((c for c in cands if Path(c["file"]).stem == stem), cands[0])
        return None

    def resolve(names: List[str], body: str, depth: int = 0) -> List[Tuple[str, str]]:
        found: List[Tuple[str, str]] = list(api_calls_in(body, consts))
        for n in names:
            base = n.split(".")[0]
            if base in mutation_src and n.endswith((".mutate", ".mutateAsync")):
                src = mutation_src[base]
                inner = list(dict.fromkeys(c for c in re.findall(r"([A-Za-z_$][\w$.]*)\s*\(", src) if c not in _SKIP_CALLS))
                found += resolve(inner, src, depth + 1) if depth < 3 else []
            elif lookup(n):
                pick = lookup(n)
                found.append((pick["method"], pick["path"]))
            elif depth < 2 and n in defs:
                inner_body = defs[n]
                inner = list(dict.fromkeys(c for c in re.findall(r"([A-Za-z_$][\w$.]*)\s*\(", inner_body) if c not in _SKIP_CALLS))
                found += resolve(inner, inner_body, depth + 1)
        return list(dict.fromkeys(found))

    buttons: List[Dict[str, Any]] = []
    seen: Set[Tuple[str, str]] = set()
    for m in re.finditer(r"\b(onClick|onClickFunction|onSelect|onPress|onSubmit)\s*=\s*\{", text):
        bounds = _tag_bounds(text, m.start(), h)
        if not bounds:
            continue
        start, tag_end, tag = bounds
        end = h.match_close(text, m.end() - 1, "{", "}")
        if end < 0:
            continue
        expr = text[m.end():end]
        primary, called = _handler_info(expr)
        label = _label_of(text[start:tag_end], text, tag_end, tag)
        body = defs.get(primary, "") + "\n" + expr
        apis = resolve(called, expr)
        if not label and not apis:
            continue
        if tag in _SKIP_TAGS and not apis:
            continue
        if not label and re.match(r"(handle|on|do)[A-Z]", primary or ""):
            label = _humanize(primary)
        key = (label, primary)
        if key in seen or not label:
            continue
        seen.add(key)
        navs = [norm_url(x) for x in re.findall(r"navigate\(\s*(`[^`]*`|'[^']*'|\"[^\"]*\")", body)]
        opened_states = re.findall(r"\bset(\w+)\(\s*true", expr + body)
        opens = []
        for st in opened_states:
            var = st[:1].lower() + st[1:]
            comp = modal_of.get(var) or modal_of.get(st)
            if comp:
                opens.append(comp)
            elif re.search(r"modal|dialog|drawer|popup|panel|sheet|show|open", var, re.I):
                opens.append(f"a dialog or panel ({var})")
        action = {"label": label, "kind": "submit" if m.group(1) == "onSubmit" else "click", "handler": primary,
                  "apis": [], "navigate": navs[:2], "opens": opens[:2],
                  "confirm": _dialog_text(body) if re.search(r"\.confirm\(|Swal\.fire|window\.confirm|confirm\(", body) else [],
                  "toasts": _toasts(body)}
        for meth, url in apis[:3]:
            route = match_route(meth, url, routes)
            fx = None
            fn_name = route["handler"] if route else ""
            if route and fn_name in funcs_by_name:
                fn = next((f for f in funcs_by_name[fn_name] if f["file"] == route["file"]), None) or funcs_by_name[fn_name][0]
                fx = backend_effects(fn["body"], entity_aliases_by_file.get(fn["file"], {}))
            action["apis"].append({"method": meth, "url": url, "route": route, "effects": fx})
        buttons.append(action)

    queries = list(dict.fromkeys(
        norm_url(m.group(1)) for m in re.finditer(r"queryKey:\s*\[\s*(`[^`]*`|'[^']*'|\"[^\"]*\")", text)))
    called_here = set(re.findall(r"\b([A-Za-z_$][\w$]*)\(", text))
    for n in sorted(called_here & set(aliases_fe) & set(api_index)):
        entries = api_index[n]
        if entries[0]["method"] == "GET":
            queries.append(entries[0]["path"])
    pairs, others = extract_fields(text)
    return {"buttons": buttons, "fields": pairs, "labels": others, "loads": list(dict.fromkeys(queries))[:8]}


def render_screen(label: str, path: str, info: Dict[str, Any], used_by: List[str], route: str, entities: List[str]) -> str:
    name = Path(path).stem
    tag = f"{name} screen ({label})"
    out = [f"# {tag}", "", f"User interface file `{path}` in the {label} application."]
    if route:
        out.append(f"Page route: `{route}`.")
    if used_by:
        out.append("Shown inside: " + ", ".join(Path(u).stem for u in used_by[:5]) + ".")
    if entities:
        out.append("Works with data: " + ", ".join(entities[:6]) + ".")
    if info["buttons"]:
        out += ["", f"## {tag} - buttons and actions", ""]
        for b in info["buttons"][:40]:
            parts = []
            if b["confirm"]:
                parts.append('asks first: "' + b["confirm"][0] + '"')
            if b["opens"]:
                parts.append("opens " + ", ".join(dict.fromkeys(b["opens"])))
            elif not b["apis"] and not b["navigate"] and b["handler"].startswith("set"):
                parts.append("changes what is shown on the screen (" + b["handler"][3:4].lower() + b["handler"][4:] + ")")
            if b["navigate"]:
                parts.append("goes to page " + ", ".join(b["navigate"]))
            for api in b["apis"]:
                seg = f"calls {api['method']} {api['url']}"
                route_info = api["route"]
                if route_info:
                    seg += f" -> backend `{route_info['handler']}` ({route_info['file']})"
                    if route_info.get("permission"):
                        seg += f", needs permission {route_info['permission']}"
                    if api["effects"]:
                        d = describe_effects(api["effects"])
                        if d:
                            seg += ": " + d
                parts.append(seg)
            if b["toasts"]:
                parts.append("shows: " + "; ".join(f'"{t}"' for t in b["toasts"]))
            out.append(f"- **{b['label']}**" + (f" (handler `{b['handler']}`)" if b["handler"] else "") + (": " + "; ".join(parts) if parts else ""))
    if info["fields"]:
        out += ["", f"## {tag} - fields and columns", ""]
        out += [f"- {lab} = `{fld}`" for fld, lab in list(info["fields"].items())[:60]]
    if info["labels"]:
        out += ["", f"## {tag} - other labels", "", ", ".join(info["labels"])]
    if info["loads"]:
        out += ["", f"## {tag} - data loaded", ""] + [f"- GET {u}" for u in info["loads"]]
    return "\n".join(out) + "\n"
