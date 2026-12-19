import logging
import math
import re
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from config import settings

logger = logging.getLogger("make_ai_service.knowledge")

_KNOWLEDGE_DIR = Path(__file__).resolve().parent.parent / "knowledge"
_KNOWLEDGE_CACHE: Dict[str, str] = {}
_CACHE_INSTANCE: Optional[str] = None
_CACHE_DIR: Optional[Path] = None
_HEADING_RE = re.compile(r"^(#{1,3})\s+(.+?)\s*$")
GENERATED_PREFIX = "gen_"


def _get_instance_subdir() -> Optional[str]:
    """Resolve optional instance-specific subfolder ('pipl' or 'ndcs') from active config."""
    inst = (settings.INSTANCE_NAME or "").strip().lower()
    if "pipl" in inst:
        return "pipl"
    if "ndcs" in inst:
        return "ndcs"
    return None


def _load_dir_markdown(directory: Path, quiet: bool = False) -> Dict[str, str]:
    """Read all UTF-8 Markdown files from a directory sorted deterministically by filename."""
    docs: Dict[str, str] = {}
    if not directory.exists() or not directory.is_dir():
        return docs

    for md_file in sorted(directory.glob("*.md")):
        try:
            docs[md_file.stem] = md_file.read_text(encoding="utf-8").strip()
            if not quiet:
                logger.info(f"Loaded knowledge document: {md_file.name} ({len(docs[md_file.stem])} chars)")
        except Exception as e:
            logger.error(f"Failed loading knowledge file {md_file}: {e}")
    return docs


def load_knowledge_base(knowledge_dir: Optional[Path] = None) -> Dict[str, str]:
    """
    Load shared Markdown knowledge files and merge any active instance overrides
    from `knowledge/pipl/*.md` or `knowledge/ndcs/*.md`.
    """
    global _KNOWLEDGE_CACHE, _CACHE_INSTANCE, _CACHE_DIR
    base_dir = knowledge_dir or _KNOWLEDGE_DIR
    cache: Dict[str, str] = {}

    if not base_dir.exists():
        logger.warning(f"Knowledge directory not found at {base_dir}")
        _KNOWLEDGE_CACHE = cache
        _CACHE_INSTANCE = _get_instance_subdir()
        _CACHE_DIR = base_dir
        return cache

    cache.update(_load_dir_markdown(base_dir))

    inst_subdir = _get_instance_subdir()
    if inst_subdir:
        inst_docs = _load_dir_markdown(base_dir / inst_subdir)
        for topic, content in inst_docs.items():
            if not content:
                continue
            if topic in cache and cache[topic]:
                cache[topic] = f"{cache[topic]}\n\n---\n\n### Instance Policy ({inst_subdir.upper()})\n\n{content}"
            else:
                cache[topic] = content

    # Generated app fact sheets (scripts/build_knowledge_pack.py): knowledge/generated/<app>/<entity>.md
    generated_dir = base_dir / "generated"
    if generated_dir.is_dir():
        for app_dir in sorted(p for p in generated_dir.iterdir() if p.is_dir()):
            for topic, content in _load_dir_markdown(app_dir, quiet=True).items():
                if content:
                    cache[f"{GENERATED_PREFIX}{app_dir.name}_{topic}"] = content

    _KNOWLEDGE_CACHE = cache
    _CACHE_INSTANCE = inst_subdir
    _CACHE_DIR = base_dir
    return _KNOWLEDGE_CACHE


def get_knowledge_cache() -> Dict[str, str]:
    """Retrieve the cached knowledge base, reloading if empty or active instance/dir changed."""
    if not _KNOWLEDGE_CACHE or _CACHE_INSTANCE != _get_instance_subdir() or _CACHE_DIR != _KNOWLEDGE_DIR:
        load_knowledge_base()
    return _KNOWLEDGE_CACHE


def reload_knowledge() -> Dict[str, str]:
    """Reload all knowledge files from disk."""
    return load_knowledge_base()


def _extract_headings(markdown_text: str, max_headings: int = 8) -> List[str]:
    """Extract top-level headings outside fenced code blocks for compact prompt discovery."""
    headings: List[str] = []
    in_code_block = False
    for line in markdown_text.splitlines():
        stripped = line.strip()
        if stripped.startswith("```"):
            in_code_block = not in_code_block
            continue
        if in_code_block:
            continue
        match = _HEADING_RE.match(stripped)
        if match:
            title = match.group(2).strip()
            if title not in headings:
                headings.append(title)
                if len(headings) >= max_headings:
                    break
    return headings


def _split_sections(topic: str, markdown_text: str) -> List[Tuple[str, str, str]]:
    """Split a Markdown document into (topic, section_heading, section_body) tuples."""
    sections: List[Tuple[str, str, str]] = []
    current_heading = topic.replace("_", " ").title()
    current_lines: List[str] = []
    in_code_block = False

    for line in markdown_text.splitlines():
        stripped = line.strip()
        if stripped.startswith("```"):
            in_code_block = not in_code_block
        elif not in_code_block:
            match = _HEADING_RE.match(stripped)
            if match:
                if current_lines:
                    body = "\n".join(current_lines).strip()
                    if body:
                        sections.append((topic, current_heading, body))
                current_heading = match.group(2).strip()
                current_lines = [line]
                continue
        current_lines.append(line)

    if current_lines:
        body = "\n".join(current_lines).strip()
        if body:
            sections.append((topic, current_heading, body))

    return sections


def get_knowledge_context() -> str:
    """
    Generate a condensed system instruction context with a dynamic index of all
    loaded knowledge documents/headings plus core business rules and schema overview.
    """
    cache = get_knowledge_cache()
    sections = []

    if cache:
        index_lines = [
            "### Available Knowledge Base Topics (query via get_knowledge_reference)",
        ]
        for topic in sorted(k for k in cache if not k.startswith(GENERATED_PREFIX)):
            headings = _extract_headings(cache[topic])
            heading_summary = " | ".join(headings) if headings else "General reference"
            index_lines.append(f"- `{topic}` ({len(cache[topic])} chars): {heading_summary}")
        generated = [k for k in cache if k.startswith(GENERATED_PREFIX)]
        if generated:
            apps = sorted({k.split("_")[1] for k in generated})
            index_lines.append(
                f"- Generated code-derived fact sheets ({len(generated)} topics) for apps: {', '.join(apps)}. "
                "Each entity (e.g. milestone, quotes, capa) has fields, statuses, API endpoints, backend logic and UI screens. "
                "Find them with get_knowledge_reference(query=<entity or feature name>); `gen_<app>__overview` lists every entity and page."
            )
        sections.append("\n".join(index_lines))

    # Include core business rules overview
    if "business_rules" in cache:
        sections.append("### Business Rules & Operational Workflows\n" + cache["business_rules"][:2500])

    # Include data dictionary overview
    if "data_dictionary" in cache:
        sections.append("### Database Architecture & Key Collections\n" + cache["data_dictionary"][:3500])

    return "\n\n".join(sections)


def search_knowledge(
    query: str,
    topic: Optional[str] = None,
    max_sections: int = 5,
    max_chars: int = 8000,
) -> str:
    """
    Search loaded knowledge documents by section headings and body keywords.
    Returns only the highest-scoring Markdown sections rather than full files.
    """
    cache = get_knowledge_cache()
    if not cache:
        return "No knowledge base documents are currently loaded."

    clean_query = (query or "").strip().lower()
    if not clean_query:
        return get_full_knowledge(topic)

    raw_tokens = re.findall(r"[a-z0-9_+-]{2,}", clean_query)
    stop_words = {
        "the", "and", "for", "with", "what", "are", "how", "can", "our", "from", "into", "this", "that",
        "module", "page", "details", "detail", "about", "does", "work", "works", "which", "where", "when",
        "explain", "tell", "show", "list", "give",
    }
    tokens = [t for t in dict.fromkeys(raw_tokens) if t not in stop_words] or raw_tokens
    if not tokens:
        return get_full_knowledge(topic)

    target_topics = list(cache.keys())
    if topic and topic.strip().lower() not in ("", "all", "*"):
        key = topic.strip().lower().replace(".md", "")
        matched_keys = [k for k in cache.keys() if key == k.lower() or key in k.lower()]
        if not matched_keys:
            available = ", ".join(sorted(cache.keys()))
            return f"Knowledge topic '{topic}' not found. Available topics: {available}"
        target_topics = matched_keys

    all_sections: List[Tuple[str, str, str]] = []
    for t_key in target_topics:
        all_sections.extend(_split_sections(t_key, cache[t_key]))

    def _stem(tok: str) -> str:
        return tok[:-1] if len(tok) > 4 and tok.endswith("s") else tok

    # Rare query words matter most: weight each by how few sections mention it.
    stems = [_stem(t) for t in tokens]
    haystacks = [(h.lower(), b.lower()) for _t, h, b in all_sections]
    n_sections = max(1, len(all_sections))
    idf = {
        st: math.log((n_sections + 1) / (1 + sum(1 for h, b in haystacks if st in h or st in b))) + 0.5
        for st in stems
    }

    scored: List[Tuple[float, str, str, str]] = []
    for (sec_topic, heading, body), (h_lower, b_lower) in zip(all_sections, haystacks):
        t_lower = sec_topic.lower()
        score = 0.0
        if clean_query in h_lower:
            score += 12
        elif clean_query in b_lower:
            score += 6

        for st in stems:
            w = idf[st]
            if st in t_lower:
                score += 4 * w
            if st in h_lower:
                score += 5 * w
            if st in b_lower:
                score += min(3, b_lower.count(st)) * w

        if score > 0:
            scored.append((score, sec_topic, heading, body))

    if not scored:
        available = ", ".join(sorted(cache.keys()))
        return f"No exact knowledge sections matched query '{query}'. Available topics: {available}"

    scored.sort(key=lambda item: (-item[0], item[1]))
    rendered: List[str] = []
    total_chars = 0
    for _score, sec_topic, _heading, body in scored[:max_sections]:
        block = f"<!-- topic: {sec_topic} -->\n{body}"
        if total_chars + len(block) > max_chars and rendered:
            break
        rendered.append(block)
        total_chars += len(block)

    return "\n\n---\n\n".join(rendered)


def get_full_knowledge(topic: Optional[str] = None) -> str:
    """
    Retrieve full text of a knowledge topic (any loaded filename stem in knowledge/, or 'all').
    """
    cache = get_knowledge_cache()
    if not cache:
        return "No knowledge base documents are currently loaded."

    if not topic or topic.strip().lower() in ("all", "*"):
        return "\n\n---\n\n".join([f"## {k.upper()}\n{cache[k]}" for k in sorted(cache.keys())])

    key = topic.strip().lower().replace(".md", "")
    if key in cache:
        return cache[key]

    for k in sorted(cache.keys()):
        if key in k.lower():
            return cache[k]

    available = ", ".join(sorted(cache.keys()))
    return f"Knowledge topic '{topic}' not found. Available topics: {available}"
