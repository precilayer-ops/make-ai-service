"""Ranked code search and bounded file reading over the allowlisted application repos (read-only).

`find_in_code` answers "which files implement X?" by ranking whole files (path matches count most,
rare words count more than common ones). `read_code_file` then opens a chosen file with line numbers.
Both reuse the allowlist, blocked names and secret redaction from `services.codebase_tools`.
"""

from __future__ import annotations

import math
import os
import re
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from services.codebase_tools import (
    _BLOCKED_DIR_NAMES,
    _MAX_FILE_BYTES,
    _discover_allowed_repos,
    _is_safe_code_file,
    _redact_secrets,
    _repo_key,
)

_STOP = {
    "the", "and", "for", "with", "what", "are", "how", "can", "our", "from", "into", "this", "that", "does",
    "work", "works", "page", "module", "details", "detail", "about", "which", "where", "when", "show", "list",
    "explain", "tell", "get", "use", "used", "code", "file", "files",
}
_MAX_FILES_SCANNED = 6000
_SCAN_BUDGET_S = 8.0
_MAX_READ_LINES = 250
_MAX_READ_CHARS = 16000
_LINE_CHARS = 220


def _stem(tok: str) -> str:
    return tok[:-1] if len(tok) > 4 and tok.endswith("s") else tok


def _query_tokens(query: str) -> List[str]:
    """Lowercased query words; camelCase identifiers also contribute their parts."""
    words: List[str] = []
    for w in re.findall(r"[A-Za-z][A-Za-z0-9]+", query or ""):
        parts = re.findall(r"[A-Z]?[a-z0-9]+|[A-Z]+(?![a-z])", w)
        for p in ([w] + parts if len(parts) > 1 else [w]):
            low = _stem(p.lower())
            if len(low) >= 3 and low not in _STOP and low not in words:
                words.append(low)
    return words


def _iter_repo_files(repos: Dict[str, Path]):
    for repo_name, root in sorted(repos.items()):
        for dirpath, dirnames, filenames in os.walk(root):
            dirnames[:] = sorted(d for d in dirnames if d.lower() not in _BLOCKED_DIR_NAMES and not d.startswith("."))
            for fname in sorted(filenames):
                p = Path(dirpath) / fname
                if not _is_safe_code_file(p) or p.relative_to(root).as_posix().startswith("knowledge/generated/"):
                    continue
                try:
                    if p.stat().st_size > _MAX_FILE_BYTES:
                        continue
                except OSError:
                    continue
                yield repo_name, p.relative_to(root).as_posix(), p


def _select_repos(repo: Optional[str]) -> Tuple[Dict[str, Path], Optional[Dict[str, Any]]]:
    repos = _discover_allowed_repos()
    if not repos:
        return {}, {"status": "error", "error": "No allowlisted codebase roots found."}
    if repo and repo.strip():
        rf = _repo_key(repo)
        chosen = {k: v for k, v in repos.items() if rf in _repo_key(k) or _repo_key(k) in rf}
        if not chosen:
            return {}, {"status": "error", "error": f"Repository '{repo}' not found.", "available_repos": sorted(repos)}
        return chosen, None
    return repos, None


def _snippets(text: str, tokens: List[str], max_snippets: int = 3) -> List[Dict[str, Any]]:
    lines = text.splitlines()
    scored: List[Tuple[int, int]] = []
    for i, line in enumerate(lines):
        low = line.lower()
        hits = sum(1 for t in tokens if t in low)
        if hits:
            scored.append((hits, i))
    scored.sort(key=lambda x: (-x[0], x[1]))
    chosen: List[int] = []
    for _hits, i in scored:
        if all(abs(i - j) > 6 for j in chosen):
            chosen.append(i)
        if len(chosen) >= max_snippets:
            break
    out = []
    for i in sorted(chosen):
        start, end = max(0, i - 2), min(len(lines), i + 5)
        block = "\n".join(f"{n + 1}: {lines[n][:_LINE_CHARS]}" for n in range(start, end))
        out.append({"start_line": start + 1, "snippet": _redact_secrets(block)})
    return out


def find_in_code(query: str, repo: Optional[str] = None, limit: int = 6) -> Dict[str, Any]:
    """Find the source files that implement a feature, ranked by relevance (read-only).

    Use this to locate WHERE something is implemented in the MAKE, SC, MES or Quaoar code
    (e.g. 'milestone completion', 'quote pricing margin', 'NCR status change'), then call
    read_code_file on the best file to read the actual logic before explaining it.

    Args:
        query: Feature or concept words (e.g. 'milestone complete', 'supplier rfq offer accept').
        repo: Optional app filter: 'make-backend', 'make-frontend', 'sc-backend', 'sc-frontend', 'precilayer-mes-system', 'quaoar-app'.
        limit: Max files to return (1-10, default 6).
    """
    tokens = _query_tokens(query)
    if not tokens:
        return {"status": "error", "error": "Give at least one specific word (3+ letters) to search for."}
    repos, err = _select_repos(repo)
    if err:
        return err

    started = time.monotonic()
    rows: List[Tuple[str, str, Path, str, List[int], int]] = []
    for repo_name, rel, path in _iter_repo_files(repos):
        if len(rows) >= _MAX_FILES_SCANNED or time.monotonic() - started > _SCAN_BUDGET_S:
            break
        try:
            low = path.read_text(encoding="utf-8", errors="ignore").lower()
        except OSError:
            continue
        counts = [low.count(t) for t in tokens]
        if any(counts):
            rows.append((repo_name, rel, path, rel.lower(), counts, len(low)))

    if not rows:
        return {"status": "ok", "query": query, "results": [], "note": "No files matched. Try different or fewer words."}

    n = len(rows)
    idf = [math.log((n + 1) / (1 + sum(1 for r in rows if r[4][i]))) + 0.5 for i in range(len(tokens))]
    avg_len = sum(r[5] for r in rows) / n
    ranked = []
    for repo_name, rel, path, rel_low, counts, length in rows:
        score = 0.0
        matched = 0
        norm = 0.4 + 0.6 * (length / avg_len)  # long files must earn their matches
        for i, t in enumerate(tokens):
            if counts[i]:
                matched += 1
                tf = counts[i] / (counts[i] + 1.5 * norm)
                score += idf[i] * (tf + (2.0 if t in rel_low else 0.0))
        backend = 1.25 if any(k in rel_low for k in ("controller", "helper", "service", "model", "route", "/api/")) else 1.0
        ranked.append((score * (0.5 + matched / len(tokens)) * backend, repo_name, rel, path))
    ranked.sort(key=lambda r: (-r[0], r[2]))

    results = []
    for score, repo_name, rel, path in ranked[: max(1, min(int(limit or 6), 10))]:
        try:
            text = path.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
        results.append({"repo": repo_name, "file": rel, "score": round(score, 2), "matches": _snippets(text, tokens)})
    return {
        "status": "ok",
        "query": query,
        "results": results,
        "tip": "Call read_code_file(repo, file_path, start_line) on the best file to read the surrounding logic.",
    }


def read_code_file(file_path: str, repo: Optional[str] = None, start_line: int = 1, max_lines: int = 150) -> Dict[str, Any]:
    """Read part of one source file from the MAKE, SC, MES or Quaoar code (read-only, line-numbered).

    Use after find_in_code to read the real logic. Explain what you read in plain business
    language; do not paste the code into the answer.

    Args:
        file_path: Path relative to the repo, exactly as returned by find_in_code (e.g. 'controllers/admin/salesOrderController.js').
        repo: Repo name as returned by find_in_code; required if the same path exists in several repos.
        start_line: First line to return (default 1).
        max_lines: Number of lines to return (1-250, default 150).
    """
    rel = (file_path or "").strip().replace("\\", "/").lstrip("/")
    if not rel or ".." in rel.split("/"):
        return {"status": "error", "error": "Invalid file_path."}
    repos, err = _select_repos(repo)
    if err:
        return err

    candidates: List[Tuple[str, Path]] = []
    for name, root in repos.items():
        target = (root / rel).resolve()
        try:
            target.relative_to(root.resolve())
        except ValueError:
            continue
        if target.is_file() and _is_safe_code_file(target):
            candidates.append((name, target))
    if not candidates:
        return {"status": "error", "error": f"File '{rel}' not found in the allowlisted repos (or it is not readable)."}
    if len(candidates) > 1:
        return {"status": "error", "error": "Path exists in several repos; pass repo.", "repos": [c[0] for c in candidates]}

    name, target = candidates[0]
    if target.stat().st_size > _MAX_FILE_BYTES:
        return {"status": "error", "error": "File is too large to read."}
    lines = target.read_text(encoding="utf-8", errors="ignore").splitlines()
    first = max(1, int(start_line or 1))
    count = max(1, min(int(max_lines or 150), _MAX_READ_LINES))
    chunk = lines[first - 1:first - 1 + count]
    body = _redact_secrets("\n".join(f"{first + i}: {ln[:_LINE_CHARS]}" for i, ln in enumerate(chunk)))
    if len(body) > _MAX_READ_CHARS:
        body = body[:_MAX_READ_CHARS] + "\n... [truncated]"
    next_line = first + len(chunk)
    return {
        "status": "ok",
        "repo": name,
        "file": rel,
        "total_lines": len(lines),
        "start_line": first,
        "content": body,
        "next_start_line": next_line if next_line <= len(lines) else None,
    }


CODE_INTEL_TOOLS = [find_in_code, read_code_file]
