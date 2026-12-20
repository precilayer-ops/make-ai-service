"""Build the generated app knowledge pack from the MAKE / SC / MES / Quaoar source code.

Deterministic (no LLM): reads Mongoose models, Express routes, controller functions and
React files, and writes one fact sheet per entity into knowledge/generated/<app>/.

    python scripts/build_knowledge_pack.py                      # auto-discover repos next to this service
    python scripts/build_knowledge_pack.py --root make-backend=/opt/erp-application/erp-make-backend/dev-pipl-deploy
"""

import argparse
import json
import re
import shutil
import sys
from pathlib import Path
from types import SimpleNamespace
from typing import Dict, List, Optional, Tuple

SERVICE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))
import pack_ui  # noqa: E402
sys.path.insert(0, str(SERVICE_DIR))
from services.codebase_tools import _redact_secrets, _repo_key  # noqa: E402

SKIP_DIRS = {"node_modules", ".git", "build", "dist", "uploads", "backups", "public", "coverage", "__pycache__",
             ".next", "scripts", "demo", "test", "tests", "__tests__", "docs"}
CODE_EXT = {".js", ".jsx", ".ts", ".tsx"}
MAX_BYTES = 400 * 1024
BLOCKED_NAME = ("secret", "credential", ".env", ".min.")

# app -> (label, [(repo alias key, subfolder)] backend, frontend)
APPS = {
    "make": ("MAKE (ERP)", [("make-backend", "")], [("make-frontend", "src")]),
    "sc": ("SC (Supply Chain)", [("sc-backend", "")], [("sc-frontend", "src")]),
    "mes": ("MES (shop floor)", [("precilayer-mes-system", "server"), ("precilayer-mes-system", "shared")],
            [("precilayer-mes-system", "client/src")]),
    "quaoar": ("Quaoar (CAD analysis)", [("quaoar-app", "src")], []),
}


# ---------------------------------------------------------------- source helpers
def read_files(root: Path) -> Dict[str, str]:
    """{relative posix path: text} for source files under root."""
    out: Dict[str, str] = {}
    if not root.is_dir():
        return out
    for p in sorted(root.rglob("*")):
        if p.suffix not in CODE_EXT or not p.is_file():
            continue
        rel = p.relative_to(root)
        if any(part.lower() in SKIP_DIRS or part.startswith(".") for part in rel.parts[:-1]):
            continue
        if any(b in p.name.lower() for b in BLOCKED_NAME) or p.stat().st_size > MAX_BYTES:
            continue
        out[rel.as_posix()] = p.read_text(encoding="utf-8", errors="ignore")
    return out


def match_close(text: str, i: int, open_c: str, close_c: str) -> int:
    """Index of the bracket closing the one at text[i]; string-aware. -1 if unbalanced."""
    depth, quote, j = 0, "", i
    while j < len(text):
        c = text[j]
        if quote:
            if c == "\\":
                j += 1
            elif c == quote:
                quote = ""
        elif c in "'\"`":
            quote = c
        elif c == open_c:
            depth += 1
        elif c == close_c:
            depth -= 1
            if depth == 0:
                return j
        j += 1
    return -1


def split_top(body: str) -> List[str]:
    """Split on commas that are not nested inside brackets or strings."""
    parts, depth, quote, cur = [], 0, "", []
    i = 0
    while i < len(body):
        c = body[i]
        if quote:
            cur.append(c)
            if c == "\\" and i + 1 < len(body):
                i += 1
                cur.append(body[i])
            elif c == quote:
                quote = ""
        elif c in "'\"`":
            quote = c
            cur.append(c)
        elif c in "{[(":
            depth += 1
            cur.append(c)
        elif c in "}])":
            depth -= 1
            cur.append(c)
        elif c == "," and depth == 0:
            parts.append("".join(cur))
            cur = []
        else:
            cur.append(c)
        i += 1
    if "".join(cur).strip():
        parts.append("".join(cur))
    return parts


def strip_comments(s: str) -> str:
    s = re.sub(r"/\*.*?\*/", "", s, flags=re.S)
    return re.sub(r"(?m)^\s*//.*$", "", s)


# ---------------------------------------------------------------- models
def parse_fields(body: str) -> List[Dict]:
    fields = []
    for part in split_top(strip_comments(body)):
        m = re.match(r"\s*['\"]?([\w$.]+)['\"]?\s*:\s*(.*)", part, re.S)
        if not m:
            continue
        name, val = m.group(1), m.group(2).strip()
        f = {"name": name, "type": "", "enum": [], "ref": "", "required": False}
        if val.startswith("{"):
            if re.search(r"\btype\s*:", val):
                tm = re.search(r"\btype\s*:\s*(\[?)\s*(?:mongoose\.)?(?:Schema\.Types\.)?(\w+)", val)
                if tm:
                    f["type"] = tm.group(2) + ("[]" if tm.group(1) else "")
                em = re.search(r"\benum\s*:\s*\[([^\]]*)\]", val)
                if em:
                    f["enum"] = [x.strip().strip("'\"") for x in em.group(1).split(",") if x.strip()]
                rm = re.search(r"\bref\s*:\s*['\"](\w+)['\"]", val)
                if rm:
                    f["ref"] = rm.group(1)
                f["required"] = bool(re.search(r"\brequired\s*:\s*true", val))
            else:
                inner = [x["name"] for x in parse_fields(val[1:-1])] if val.endswith("}") else []
                f["type"] = "object{" + ", ".join(inner[:8]) + "}"
        elif val.startswith("["):
            rm = re.search(r"\bref\s*:\s*['\"](\w+)['\"]", val)
            f["type"] = "array"
            f["ref"] = rm.group(1) if rm else ""
        else:
            f["type"] = re.split(r"[\s,]", val)[0].split(".")[-1]
        fields.append(f)
    return fields


def extract_models(path: str, text: str) -> List[Dict]:
    schemas: Dict[str, List[Dict]] = {}
    for m in re.finditer(r"(?:const|let|var)\s+(\w+)\s*=\s*new\s+(?:mongoose\.)?Schema(?:<[^>]*>)?\s*\(\s*\{", text):
        start = m.end() - 1
        end = match_close(text, start, "{", "}")
        if end > 0:
            schemas[m.group(1)] = parse_fields(text[start + 1:end])
    models = []
    for m in re.finditer(r"model(?:<[^>]*>)?\(\s*['\"](\w+)['\"]\s*,\s*(\w+)", text):
        if m.group(2) in schemas:
            models.append({"name": m.group(1), "file": path, "fields": schemas[m.group(2)]})
    return models


# ---------------------------------------------------------------- functions & routes
FUNC_PATTERNS = [
    r"(?:module\.)?exports\.(\w+)\s*=",
    r"(?:export\s+)?(?:const|let|var)\s+(\w+)\s*=\s*(?:async\s*)?(?:function\b|\([^)]*\)\s*(?::\s*[\w<>\[\]|, ]+)?\s*=>|\w+\s*=>)",
    r"(?:export\s+)?(?:default\s+)?(?:async\s+)?function\s+(\w+)\s*\(",
    r"(?m)^\s{2,4}(?:async\s+)?(\w+)\s*\([^)]*\)\s*(?::\s*[\w<>\[\]|, ]+)?\s*\{",
]
NOT_FUNCS = {"if", "for", "while", "switch", "catch", "function", "return", "constructor"}


def preceding_comment(text: str, pos: int) -> str:
    lines = text[:pos].rstrip("\n").split("\n")
    doc: List[str] = []
    for ln in reversed(lines[-6:]):
        s = ln.strip()
        if s.startswith(("//", "*", "/*")):
            doc.insert(0, s.lstrip("/* ").rstrip("*/ ").strip())
        else:
            break
    return _redact_secrets(" ".join(d for d in doc if d))[:220]


def extract_functions(path: str, text: str) -> List[Dict]:
    starts: List[Tuple[int, str]] = []
    for pat in FUNC_PATTERNS:
        for m in re.finditer(pat, text):
            if m.group(1) not in NOT_FUNCS:
                starts.append((m.start(), m.group(1)))
    starts.sort()
    funcs = []
    for idx, (pos, name) in enumerate(starts):
        end = starts[idx + 1][0] if idx + 1 < len(starts) else len(text)
        funcs.append({"name": name, "file": path, "doc": preceding_comment(text, pos), "body": text[pos:end]})
    return funcs


def extract_routes(path: str, text: str) -> List[Dict]:
    routes = []
    for m in re.finditer(r"\b\w*[rR]outer\w*\.(get|post|put|patch|delete)\s*\(", text):
        end = match_close(text, m.end() - 1, "(", ")")
        if end < 0:
            continue
        args = text[m.end():end]
        pm = re.match(r"\s*['\"`]([^'\"`]*)['\"`]", args)
        if not pm:
            continue
        rest = re.sub(r"\.bind\([^)]*\)", "", args[pm.end():])
        idents = re.findall(r"[A-Za-z_$][\w$]*(?:\.[A-Za-z_$][\w$]*)*", rest)
        if "=>" in rest or re.search(r"\bfunction\b", rest):
            inner = re.search(r"\b(\w*(?:Controller|Service|Ctrl|Helper|Handler)\w*)\.(\w+)\(", rest)
            handler = inner.group(2) if inner else "inline"
        else:
            handler = idents[-1].split(".")[-1] if idents else "inline"
        perm = re.search(r"(?:checkPermission|requirePermission|hasPermission)\(\s*['\"]([^'\"]+)", rest)
        routes.append({"method": m.group(1).upper(), "path": pm.group(1), "handler": handler,
                       "permission": perm.group(1) if perm else "", "file": path})
    return routes


def import_aliases(text: str) -> Dict[str, str]:
    """{local alias: file stem} from require()/import statements."""
    out = {}
    for m in re.finditer(r"(?:const|let|var)\s+(\w+)\s*=\s*require\(\s*['\"][^'\"]*?([\w-]+)(?:\.\w+)?['\"]\s*\)", text):
        out[m.group(1)] = m.group(2)
    for m in re.finditer(r"import\s+(\w+)\s+from\s+['\"][^'\"]*?([\w-]+)(?:\.\w+)?['\"]", text):
        out[m.group(1)] = m.group(2)
    for m in re.finditer(r"import\s+\{([^}]*)\}\s+from\s+['\"][^'\"]*?([\w-]+)(?:\.\w+)?['\"]", text):
        for a in m.group(1).split(","):
            a = a.strip().split(" as ")[-1].strip()
            if a:
                out[a] = m.group(2)
    return out


def mount_prefixes(files: Dict[str, str]) -> Dict[str, str]:
    """{route file stem: URL prefix} from app.use('/prefix', routesVar)."""
    prefixes: Dict[str, str] = {}
    for text in files.values():
        aliases = import_aliases(text)
        for m in re.finditer(r"\.use\(\s*['\"]([^'\"]+)['\"]\s*,[^;]*?\b(\w+)\s*\)", text):
            stem = aliases.get(m.group(2))
            if stem:
                prefixes.setdefault(stem, m.group(1).rstrip("/"))
    return prefixes


# ---------------------------------------------------------------- frontend
def frontend_links(fe: Dict[str, str]) -> Tuple[Dict[str, List[str]], Dict[str, str]]:
    """importers[stem] -> files that import it; routes[component stem] -> URL path."""
    importers: Dict[str, List[str]] = {}
    routes: Dict[str, str] = {}
    for path, text in fe.items():
        for stem in set(import_aliases(text).values()):
            importers.setdefault(stem, []).append(path)
        for m in re.finditer(r"<Route\b[^>]*?path=['\"{]+([^'\"}]+)['\"}][^>]*?(?:element=\{\s*<(\w+)|component=\{(\w+))", text, re.S):
            routes.setdefault(m.group(2) or m.group(3), m.group(1))
    return importers, routes


# ---------------------------------------------------------------- rendering
def stem_of(path: str) -> str:
    return Path(path).stem


def slug(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", name.lower()).strip("_")


def summary_line(model: Dict, linked: Dict) -> str:
    """One factual paragraph assembled only from extracted facts (actions, statuses, screens)."""
    parts = []
    actions = []
    for fn in linked["funcs"]:
        label = (fn["doc"].split(".")[0].split("@")[0].strip() or fn["name"])[:70]
        if label not in actions:
            actions.append(label)
    if actions:
        parts.append("Supported actions: " + "; ".join(actions[:8]) + ".")
    for f in model["fields"]:
        if f["enum"] and f["name"].lower() in ("status", "state", "type", "priority", "criticality"):
            parts.append(f"{f['name']} can be {', '.join(f['enum'][:10])}.")
    ui = [f"{Path(sc['file']).stem}" + (f" (inside {', '.join(Path(u).stem for u in sc['used_by'][:3])})" if sc["used_by"] else "")
          for sc in linked["screens"][:4]]
    if ui:
        parts.append("Shown in the UI by: " + "; ".join(ui) + ".")
    return "Summary: " + " ".join(parts) if parts else "Summary: no endpoints or screens were linked to this entity."


def load_curated_fields(curated_dir: Path, app: str, key: str) -> Dict:
    """Human-reviewed overrides: knowledge/curated/fields/<app>/<entity>.json (never overwritten by the generator)."""
    p = curated_dir / app / f"{key}.json"
    if p.is_file():
        try:
            return json.loads(p.read_text(encoding="utf-8"))
        except ValueError:
            print(f"WARNING: {p} is not valid JSON; ignored")
    return {}


def status_flow_lines(funcs: List[Dict], entity_aliases_by_file: Dict[str, Dict[str, str]], entity: str) -> List[str]:
    lines = []
    for fn in funcs:
        fx = pack_ui.backend_effects(fn["body"], entity_aliases_by_file.get(fn["file"], {}))
        if fx["status_set"] and entity in (fx["writes"] or fx["reads"]):
            when = f" (only when status is {' / '.join(fx['status_checked'][:4])})" if fx["status_checked"] else ""
            lines.append(f"- `{fn['name']}` sets status to {' / '.join(fx['status_set'][:5])}{when}")
    return lines[:25]


def render_entity(app_label: str, model: Dict, linked: Dict, refs_in: List[str],
                  field_labels: Optional[Dict[str, List[str]]] = None, curated: Optional[Dict] = None) -> str:
    field_labels = field_labels or {}
    curated = curated or {}
    name = model["name"]
    tag = f"{name} ({app_label})"
    out = [f"# {tag}", "",
           f"Data entity `{name}` in the {app_label} application. Defined in `{model['file']}`. "
           f"{len(model['fields'])} fields.", "",
           ("Summary: " + curated["summary"]) if curated.get("summary") else summary_line(model, linked), "",
           f"## {tag} - fields", "",
           "| Field | Shown in the UI as | Type | Meaning | Notes |", "| --- | --- | --- | --- | --- |"]
    cfields = curated.get("fields", {})
    for f in model["fields"][:60]:
        notes = []
        if f["required"]:
            notes.append("required")
        if f["enum"]:
            notes.append("one of: " + ", ".join(f["enum"][:20]))
        if f["ref"]:
            notes.append(f"links to {f['ref']}")
        cf = cfields.get(f["name"], {})
        shown = ", ".join(([cf["label"]] if cf.get("label") else []) + [l for l in field_labels.get(f["name"], []) if l != cf.get("label")][:3])
        meaning = cf.get("meaning", "") + (f" Unit: {cf['unit']}." if cf.get("unit") else "")
        out.append(f"| {f['name']} | {shown} | {f['type']} | {meaning.strip()} | {'; '.join(notes)} |")
    if curated.get("rules"):
        out += ["", f"## {tag} - business rules (reviewed)", ""] + [f"- {r}" for r in curated["rules"]]
    if linked.get("status_flow") or curated.get("status_flow"):
        out += ["", f"## {tag} - status changes", ""]
        out += [f"- {r}" for r in curated.get("status_flow", [])] + linked.get("status_flow", [])
    enums = [f for f in model["fields"] if f["enum"]]
    if enums:
        out += ["", f"## {tag} - statuses and allowed values", ""]
        out += [f"- {f['name']}: {', '.join(f['enum'][:20])}" for f in enums]
    if refs_in:
        out += ["", f"## {tag} - related entities", "",
                "Referenced by: " + ", ".join(sorted(set(refs_in))[:20])]
    if linked["routes"]:
        out += ["", f"## {tag} - API endpoints", "", "| Method | Path | Handler | Permission | File |", "| --- | --- | --- | --- | --- |"]
        for r in linked["routes"][:40]:
            out.append(f"| {r['method']} | {r['full_path']} | {r['handler']} | {r['permission']} | {r['file']} |")
    if linked["funcs"]:
        out += ["", f"## {tag} - backend logic", ""]
        for fn in linked["funcs"][:30]:
            out.append(f"- `{fn['name']}` ({fn['file']})" + (f": {fn['doc']}" if fn["doc"] else ""))
    if linked["screens"]:
        out += ["", f"## {tag} - screens and UI", ""]
        for s in linked["screens"][:30]:
            out.append(f"- `{s['file']}`" + (f" - shown inside: {', '.join(s['used_by'][:5])}" if s["used_by"] else "")
                       + (f" (page route {s['route']})" if s.get("route") else ""))
    return "\n".join(out) + "\n"


def build_app(app: str, label: str, be: Dict[str, str], fe: Dict[str, str], out_dir: Path,
              fields_dir: Optional[Path] = None) -> int:
    models, funcs, routes = [], [], []
    for path, text in be.items():
        models += extract_models(path, text)
        funcs += extract_funcs_safe(path, text)
        routes += extract_routes(path, text)
    prefixes = mount_prefixes(be)
    for r in routes:
        r["full_path"] = (prefixes.get(stem_of(r["file"]), "") + "/" + r["path"].lstrip("/")).replace("//", "/")

    model_stems = {stem_of(m["file"]): m["name"] for m in models}
    funcs_by_name: Dict[str, List[Dict]] = {}
    for fn in funcs:
        funcs_by_name.setdefault(fn["name"], []).append(fn)
    uses: Dict[str, List[Dict]] = {m["name"]: [] for m in models}
    for path, text in be.items():
        ents = {alias: model_stems[stem] for alias, stem in import_aliases(text).items() if stem in model_stems}
        for fn in (f for f in funcs if f["file"] == path):
            for alias, ent in ents.items():
                if re.search(rf"\b{re.escape(alias)}\b", fn["body"]):
                    uses[ent].append(fn)
    importers, page_routes = frontend_links(fe)
    refs_in: Dict[str, List[str]] = {}
    for m in models:
        for f in m["fields"]:
            if f["ref"]:
                refs_in.setdefault(f["ref"].lower(), []).append(m["name"])

    entity_aliases_by_file: Dict[str, Dict[str, str]] = {
        path: {alias: model_stems[stem] for alias, stem in import_aliases(text).items() if stem in model_stems}
        for path, text in be.items()
    }
    helpers = SimpleNamespace(match_close=match_close, extract_functions=extract_functions, import_aliases=import_aliases)
    api_index = pack_ui.build_api_index(fe, helpers)
    screens_info: Dict[str, Dict] = {}
    field_labels: Dict[str, List[str]] = {}
    for path, text in fe.items():
        if not re.search(r"onClick|onSubmit|dataIndex|label=|header:|Header:", text):
            continue
        info = pack_ui.analyse_screen(path, text, api_index, routes, funcs_by_name, entity_aliases_by_file, helpers)
        screens_info[path] = info
        for fld, lab in info["fields"].items():
            labs = field_labels.setdefault(fld, [])
            if lab not in labs:
                labs.append(lab)

    app_dir = out_dir / app
    app_dir.mkdir(parents=True, exist_ok=True)
    written = []
    seen = set()
    for model in sorted(models, key=lambda m: m["name"].lower()):
        key = slug(model["name"])
        if key in seen:
            continue
        seen.add(key)
        token = key.replace("_", "")
        ent_funcs = {(f["file"], f["name"]): f for f in uses[model["name"]]}
        ent_routes = [r for r in routes
                      if any((f["name"] == r["handler"]) for f in ent_funcs.values()) or token in r["handler"].lower()
                      or f"/{token}" in r["path"].lower().replace("-", "").replace("_", "")]
        screens = []
        for path in sorted(fe):
            if token in stem_of(path).lower().replace("_", "").replace("-", ""):
                st = stem_of(path)
                screens.append({"file": path, "used_by": sorted(importers.get(st, []))[:5], "route": page_routes.get(st, "")})
        linked = {"funcs": sorted(ent_funcs.values(), key=lambda f: f["name"]), "routes": ent_routes, "screens": screens}
        linked["status_flow"] = status_flow_lines(linked["funcs"], entity_aliases_by_file, model["name"])
        curated = load_curated_fields(fields_dir, app, key) if fields_dir else {}
        text = render_entity(label, model, linked, refs_in.get(model["name"].lower(), []), field_labels, curated)
        (app_dir / f"{key}.md").write_text(text, encoding="utf-8")
        written.append((model["name"], len(model["fields"]), len(ent_routes), len(screens)))

    ui_written, used_names = 0, set()
    for path in sorted(screens_info):
        info = screens_info[path]
        worthwhile = any(b["apis"] or b["navigate"] or b["confirm"] for b in info["buttons"]) or len(info["fields"]) >= 3
        if not worthwhile:
            continue
        st = stem_of(path)
        name = slug(st)
        if name in used_names:
            name = slug(f"{Path(path).parent.name}_{st}")
        if name in used_names:
            continue
        used_names.add(name)
        ents = sorted({e for b in info["buttons"] for a in b["apis"] if a["effects"]
                       for e in a["effects"]["writes"] + a["effects"]["deletes"] + a["effects"]["reads"]})
        text = pack_ui.render_screen(label, path, info, sorted(importers.get(st, []))[:5], page_routes.get(st, ""), ents)
        (app_dir / f"ui_{name}.md").write_text(text, encoding="utf-8")
        ui_written += 1
    print(f"  {app}: {ui_written} UI screen sheets")

    overview = [f"# {label} - overview", "", f"## {label} - entity index", "",
                "| Entity | Fields | API endpoints | UI files |", "| --- | --- | --- | --- |"]
    overview += [f"| {n} | {f} | {r} | {s} |" for n, f, r, s in written]
    if page_routes:
        overview += ["", f"## {label} - pages", ""]
        overview += [f"- `{p}` -> {c}" for c, p in sorted(page_routes.items(), key=lambda kv: kv[1])[:150]]
    (app_dir / "_overview.md").write_text("\n".join(overview) + "\n", encoding="utf-8")
    return len(written)


def extract_funcs_safe(path: str, text: str) -> List[Dict]:
    return extract_functions(path, text)


# ---------------------------------------------------------------- driver
def discover(workspace: Path, overrides: Dict[str, Path]) -> Dict[str, Path]:
    found: Dict[str, Path] = dict(overrides)
    for child in workspace.iterdir() if workspace.is_dir() else []:
        if child.is_dir() and not child.name.startswith("."):
            found.setdefault(_repo_key(child.name), child)
    return found


def collect(repos: Dict[str, Path], spec: List[Tuple[str, str]]) -> Dict[str, str]:
    files: Dict[str, str] = {}
    for key, sub in spec:
        root = repos.get(key)
        if root is not None:
            files.update(read_files(root / sub if sub else root))
    return files


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--workspace", default=str(SERVICE_DIR.parent))
    ap.add_argument("--root", action="append", default=[], help="alias=path, e.g. make-backend=/opt/...")
    ap.add_argument("--curated", default=str(SERVICE_DIR.parent / "knowledge-base" / "modules"))
    ap.add_argument("--out", default=str(SERVICE_DIR / "knowledge" / "generated"))
    ap.add_argument("--fields", default=str(SERVICE_DIR / "knowledge" / "curated" / "fields"),
                    help="folder with reviewed per-entity field JSON files (never wiped)")
    args = ap.parse_args()

    overrides = {_repo_key(a.split("=", 1)[0]): Path(a.split("=", 1)[1]) for a in args.root}
    repos = discover(Path(args.workspace), overrides)
    out_dir = Path(args.out)
    kept_curated = None
    if out_dir.exists():
        # Curated docs come from the workspace's knowledge-base folder; in CI that folder is absent, so keep the last copy.
        if (out_dir / "curated").is_dir() and not Path(args.curated).is_dir():
            kept_curated = out_dir.parent / f".{out_dir.name}_curated_keep"
            shutil.rmtree(kept_curated, ignore_errors=True)
            shutil.copytree(out_dir / "curated", kept_curated)
        shutil.rmtree(out_dir)
    out_dir.mkdir(parents=True)

    # No timestamp: identical sources must give byte-identical output so CI opens a PR only for real changes.
    manifest = {"apps": {}}
    for app, (label, be_spec, fe_spec) in APPS.items():
        be, fe = collect(repos, be_spec), collect(repos, fe_spec)
        n = build_app(app, label, be, fe, out_dir, Path(args.fields)) if be else 0
        sheets = list((out_dir / app).glob("*.md")) if (out_dir / app).is_dir() else []
        manifest["apps"][app] = {"entities": n, "ui_sheets": sum(1 for f in sheets if f.name.startswith("ui_")),
                                 "sheets": len(sheets), "backend_files": len(be), "frontend_files": len(fe)}
        print(f"{app}: {n} entities ({len(be)} backend / {len(fe)} frontend files)")

    curated = Path(args.curated)
    if curated.is_dir():
        (out_dir / "curated").mkdir()
        for md in sorted(curated.glob("*.md")):
            shutil.copy(md, out_dir / "curated" / md.name)
        manifest["curated_docs"] = len(list((out_dir / "curated").glob("*.md")))
    if kept_curated is not None:
        shutil.copytree(kept_curated, out_dir / "curated")
        shutil.rmtree(kept_curated, ignore_errors=True)
        manifest["curated_docs"] = len(list((out_dir / "curated").glob("*.md")))
    mes_arch = repos.get("precilayer-mes-system")
    if mes_arch and (mes_arch / "docs" / "architecture.md").is_file():
        shutil.copy(mes_arch / "docs" / "architecture.md", out_dir / "mes" / "architecture.md")
    (out_dir / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
