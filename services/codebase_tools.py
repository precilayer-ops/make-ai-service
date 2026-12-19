"""Strictly allowlisted read-only codebase search & PM2 log tail tools.

Security guardrails:
1. `search_codebase`:
   - Searches ONLY allowlisted repo directories (`/opt/erp-application/*`,
     `/opt/precilayer-mes-system`, `/opt/quaoar-app`, `/opt/make-ai-service` on EC2;
     or workspace root locally).
   - Allows ONLY `.js`, `.jsx`, `.ts`, `.tsx`, `.py`, `.md` files.
   - Hard-blocks `.env*`, `node_modules`, `.git`, `.venv`, `dist`, `build`, `uploads`,
     `*.pem`, `*.key`, `*secret*`, `*credential*`, and path traversal (`..`).
   - Returns bounded snippets (<= 15 lines per match, max 10 matches) and redacts secrets.
2. `read_pm2_logs`:
   - Reads ONLY `.log` files inside `/home/ubuntu/.pm2/logs` (or `PM2_LOG_DIR`).
   - Tail-only (max 100 lines) with automatic redaction of Mongo URIs, AWS keys,
     JWT/Bearer tokens, and password/secret values.
"""

from __future__ import annotations

import os
import re
from pathlib import Path
from typing import Any, Dict, List, Optional

_ALLOWED_EXTENSIONS = {".js", ".jsx", ".ts", ".tsx", ".py", ".md"}
_BLOCKED_DIR_NAMES = {
    ".git",
    ".venv",
    "venv",
    "node_modules",
    "dist",
    "build",
    "__pycache__",
    "uploads",
    ".next",
    "coverage",
}
_BLOCKED_FILE_PATTERNS = (
    ".env",
    ".pem",
    ".key",
    ".p12",
    ".pfx",
    "id_rsa",
    "authorized_keys",
    "secret",
    "credential",
)
_MAX_FILE_BYTES = 512 * 1024  # Skip >512 KB minified/generated files
_MAX_MATCHES = 10
_MAX_PM2_LINES = 100

_SECRET_REDACTION_PATTERNS = [
    (re.compile(r"mongodb(?:\+srv)?://[^\s'\"`]+", re.IGNORECASE), "mongodb://<REDACTED>"),
    (re.compile(r"(?:AKIA|ASIA)[0-9A-Z]{16}"), "<AWS_KEY_REDACTED>"),
    (re.compile(r"Bearer\s+[A-Za-z0-9\-_\.]+", re.IGNORECASE), "Bearer <REDACTED>"),
    (
        re.compile(r"((?:password|passwd|secret|api_key|jwt_key|token)\s*[:=]\s*)['\"]?[^\s'\";,]+['\"]?", re.IGNORECASE),
        r"\1<REDACTED>",
    ),
]


def _redact_secrets(text: str) -> str:
    cleaned = text
    for rx, repl in _SECRET_REDACTION_PATTERNS:
        cleaned = rx.sub(repl, cleaned)
    return cleaned


_CODE_MARKERS = ("package.json", "server.js", "index.js", "src", "controllers", "models", "routes", "server", "client")


def _resolve_branch_dir(repo_dir: Path) -> Path:
    """If a repo folder only holds per-branch deploy folders (dev-*/prod-*), read the one for this environment.

    Avoids searching duplicate or wrong-environment copies. Returns the folder unchanged when it holds code itself.
    """
    try:
        if any((repo_dir / m).exists() for m in _CODE_MARKERS):
            return repo_dir
        branches = [c for c in repo_dir.iterdir() if c.is_dir() and re.match(r"^(dev|prod)[-_]", c.name)]
    except OSError:
        return repo_dir
    if not branches:
        return repo_dir
    from config import settings

    want = "prod" if (settings.ENVIRONMENT or "").strip().lower() in ("production", "prod") else "dev"
    matching = sorted((b for b in branches if b.name.startswith(want)), key=lambda b: (not b.name.endswith("-deploy"), b.name))
    return matching[0] if matching else repo_dir


def _discover_allowed_repos() -> Dict[str, Path]:
    """Return allowlisted {repo_name: Path} map for EC2 or local workspace."""
    candidates: List[Path] = []
    env_roots = os.getenv("CODEBASE_SEARCH_ROOTS", "").strip()
    if env_roots:
        for raw in env_roots.split(os.pathsep if os.name == "nt" else ":"):
            p = Path(raw.strip())
            if p.exists() and p.is_dir():
                candidates.append(p)
    else:
        ec2_roots = [
            Path("/opt/erp-application"),
            Path("/opt/precilayer-mes-system"),
            Path("/opt/quaoar-app"),
            Path("/opt/make-ai-service"),
        ]
        if any(p.exists() for p in ec2_roots):
            for root in ec2_roots:
                if not root.exists():
                    continue
                if root.name == "erp-application":
                    for child in root.iterdir():
                        if child.is_dir():
                            candidates.append(child)
                else:
                    candidates.append(root)
        else:
            ws_root = Path(__file__).resolve().parent.parent.parent
            if ws_root.exists():
                for child in ws_root.iterdir():
                    if child.is_dir() and not child.name.startswith("."):
                        candidates.append(child)

    repos: Dict[str, Path] = {}
    for c in candidates:
        if c.name not in _BLOCKED_DIR_NAMES:
            repos[c.name] = _resolve_branch_dir(c).resolve()
    return repos


def _repo_key(name: str) -> str:
    """Normalize repo names so 'erp-make-backend', '8xp_ndcs_make_backend' and 'make backend' all match."""
    key = re.sub(r"[^a-z0-9]+", "-", (name or "").strip().lower()).strip("-")
    return re.sub(r"^(8xp-ndcs-|8xp-|erp-)", "", key)


def _is_safe_code_file(path: Path) -> bool:
    name_low = path.name.lower()
    if path.suffix.lower() not in _ALLOWED_EXTENSIONS:
        return False
    if any(pat in name_low for pat in _BLOCKED_FILE_PATTERNS):
        return False
    for part in path.parts:
        if part.lower() in _BLOCKED_DIR_NAMES:
            return False
    return True


def search_codebase(
    query: str,
    repo: Optional[str] = None,
    file_path: Optional[str] = None,
    limit: int = 10,
    offset: int = 0,
) -> Dict[str, Any]:
    """Search allowlisted app source code (.js/.jsx/.py/.md) read-only with pagination.

    Args:
        query: Keyword or symbol to search for (e.g. 'isManualReviewRequired', 'seedRoles').
        repo: Optional repo folder filter (e.g. 'erp-make-backend', 'make-ai-service').
        file_path: Optional filename/path substring filter (e.g. 'commanController.js', 'seeder.js').
        limit: Max snippets per page (1-10, default 10).
        offset: Number of matching snippets to skip for deeper pagination (default 0).
    """
    q = (query or "").strip()
    if len(q) < 2:
        return {"status": "error", "error": "Query must be at least 2 characters."}
    if ".." in q and ("/" in q or "\\" in q):
        return {"status": "error", "error": "Invalid query."}

    max_results = max(1, min(int(limit or 10), _MAX_MATCHES))
    skip_count = max(0, int(offset or 0))
    fp_filter = (file_path or "").strip().lower().replace("\\", "/")
    if ".." in fp_filter:
        return {"status": "error", "error": "Invalid file_path."}
    repos = _discover_allowed_repos()
    if not repos:
        return {"status": "error", "error": "No allowlisted codebase roots found."}

    selected_repos: Dict[str, Path] = repos
    if repo and repo.strip():
        rf = _repo_key(repo)
        selected_repos = {k: v for k, v in repos.items() if rf in _repo_key(k) or _repo_key(k) in rf}
        if not selected_repos:
            return {
                "status": "error",
                "error": f"Repository '{repo}' not found in allowlisted roots.",
                "available_repos": sorted(repos.keys()),
            }

    rx = re.compile(re.escape(q), re.IGNORECASE)
    matches: List[Dict[str, Any]] = []
    seen_matches = 0
    has_more = False
    files_scanned = 0

    for repo_name, repo_root in sorted(selected_repos.items()):
        for root_dir, dirnames, filenames in os.walk(repo_root):
            dirnames[:] = [d for d in dirnames if d.lower() not in _BLOCKED_DIR_NAMES and not d.startswith(".")]
            for fname in filenames:
                fpath = Path(root_dir) / fname
                if fp_filter and fp_filter not in str(fpath).lower().replace("\\", "/"):
                    continue
                if not _is_safe_code_file(fpath):
                    continue
                try:
                    if fpath.stat().st_size > _MAX_FILE_BYTES:
                        continue
                    files_scanned += 1
                    content = fpath.read_text(encoding="utf-8", errors="ignore")
                except OSError:
                    continue

                lines = content.splitlines()
                for idx, line in enumerate(lines):
                    if rx.search(line):
                        if seen_matches < skip_count:
                            seen_matches += 1
                            break
                        if len(matches) >= max_results:
                            has_more = True
                            return {
                                "status": "ok",
                                "query": q,
                                "offset": skip_count,
                                "has_more": True,
                                "next_offset": skip_count + len(matches),
                                "available_repos": sorted(repos.keys()),
                                "files_scanned": files_scanned,
                                "match_count": len(matches),
                                "matches": matches,
                            }
                        start = max(0, idx - 3)
                        end = min(len(lines), idx + 8)
                        snippet = "\n".join(f"{ln + 1}: {lines[ln]}" for ln in range(start, end))
                        matches.append(
                            {
                                "repo": repo_name,
                                "file": str(fpath.relative_to(repo_root)).replace("\\", "/"),
                                "line": idx + 1,
                                "snippet": _redact_secrets(snippet[:1200]),
                            }
                        )
                        seen_matches += 1
                        break  # 1 snippet per file keeps results diverse

    return {
        "status": "ok",
        "query": q,
        "offset": skip_count,
        "has_more": has_more,
        "next_offset": (skip_count + len(matches)) if has_more else None,
        "available_repos": sorted(repos.keys()),
        "files_scanned": files_scanned,
        "match_count": len(matches),
        "matches": matches,
    }


def _get_pm2_log_dir() -> Path:
    custom = os.getenv("PM2_LOG_DIR", "").strip()
    if custom:
        return Path(custom).resolve()
    ec2_dir = Path("/home/ubuntu/.pm2/logs")
    if ec2_dir.exists():
        return ec2_dir.resolve()
    return (Path.home() / ".pm2" / "logs").resolve()


def read_pm2_logs(
    process_name: Optional[str] = None,
    log_type: str = "error",
    lines: int = 50,
    filter_query: Optional[str] = None,
) -> Dict[str, Any]:
    """Tail recent PM2 log lines from allowlisted `.pm2/logs/*.log` with secret redaction.

    Args:
        process_name: Optional PM2 app name filter (e.g. 'dev-make-ai-backend-pipl', 'dev-quaoar-backend-pipl').
        log_type: 'error', 'out', or 'all' (default 'error').
        lines: Number of trailing lines per matching log file (1-100, default 50).
        filter_query: Optional keyword filter inside log lines.
    """
    log_dir = _get_pm2_log_dir()
    if not log_dir.exists() or not log_dir.is_dir():
        return {"status": "error", "error": f"PM2 log directory not found: {log_dir}"}

    n_lines = max(1, min(int(lines or 50), _MAX_PM2_LINES))
    kind = (log_type or "error").strip().lower()
    if kind not in ("error", "out", "all"):
        kind = "error"

    proc_filter = (process_name or "").strip().lower()
    if ".." in proc_filter or "/" in proc_filter or "\\" in proc_filter:
        return {"status": "error", "error": "Invalid process_name."}

    available_logs = sorted(p for p in log_dir.iterdir() if p.is_file() and p.suffix.lower() == ".log")
    selected: List[Path] = []
    for p in available_logs:
        name_low = p.name.lower()
        if proc_filter and proc_filter not in name_low:
            continue
        if kind == "error" and not name_low.endswith("-error.log"):
            continue
        if kind == "out" and not name_low.endswith("-out.log"):
            continue
        selected.append(p)

    if not selected:
        return {
            "status": "ok",
            "log_dir": str(log_dir),
            "available_files": [p.name for p in available_logs],
            "matched_files": [],
            "entries": [],
        }

    fq = (filter_query or "").strip().lower()
    entries: List[Dict[str, Any]] = []
    for p in selected[:4]:
        try:
            # Read tail efficiently (last ~64 KB max per log file)
            size = p.stat().st_size
            with p.open("rb") as fh:
                if size > 65536:
                    fh.seek(size - 65536)
                raw = fh.read().decode("utf-8", errors="ignore")
            tail_lines = raw.splitlines()[-n_lines:]
            if fq:
                tail_lines = [ln for ln in tail_lines if fq in ln.lower()]
            redacted = [_redact_secrets(ln) for ln in tail_lines[-n_lines:]]
            entries.append(
                {
                    "file": p.name,
                    "line_count": len(redacted),
                    "lines": redacted,
                }
            )
        except OSError as exc:
            entries.append({"file": p.name, "error": str(exc)})

    return {
        "status": "ok",
        "log_dir": str(log_dir),
        "matched_files": [p.name for p in selected[:4]],
        "entries": entries,
    }


CODEBASE_TOOLS = [search_codebase, read_pm2_logs]
