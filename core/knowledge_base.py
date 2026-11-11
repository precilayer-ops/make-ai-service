import logging
import os
from pathlib import Path
from typing import Dict, Optional

logger = logging.getLogger("make_ai_service.knowledge")

_KNOWLEDGE_DIR = Path(__file__).resolve().parent.parent / "knowledge"
_KNOWLEDGE_CACHE: Dict[str, str] = {}


def load_knowledge_base() -> Dict[str, str]:
    """
    Load all Markdown knowledge and schema files from the knowledge directory into memory.
    """
    global _KNOWLEDGE_CACHE
    cache: Dict[str, str] = {}

    if not _KNOWLEDGE_DIR.exists():
        logger.warning(f"Knowledge directory not found at {_KNOWLEDGE_DIR}")
        _KNOWLEDGE_CACHE = cache
        return cache

    for md_file in _KNOWLEDGE_DIR.glob("*.md"):
        try:
            with open(md_file, "r", encoding="utf-8") as f:
                cache[md_file.stem] = f.read().strip()
                logger.info(f"Loaded knowledge document: {md_file.name} ({len(cache[md_file.stem])} chars)")
        except Exception as e:
            logger.error(f"Failed loading knowledge file {md_file}: {e}")

    _KNOWLEDGE_CACHE = cache
    return _KNOWLEDGE_CACHE


def get_knowledge_cache() -> Dict[str, str]:
    """Retrieve the cached knowledge base, initializing if needed."""
    if not _KNOWLEDGE_CACHE:
        load_knowledge_base()
    return _KNOWLEDGE_CACHE


def reload_knowledge() -> Dict[str, str]:
    """Reload all knowledge files from disk."""
    return load_knowledge_base()


def get_knowledge_context() -> str:
    """
    Generate a condensed, high-density system instruction context
    summarizing multi-database topology, core business rules, and analytical guidelines.
    """
    cache = get_knowledge_cache()
    sections = []

    # Include business rules overview
    if "business_rules" in cache:
        sections.append("### Business Rules & Operational Workflows\n" + cache["business_rules"][:2500])

    # Include data dictionary overview
    if "data_dictionary" in cache:
        sections.append("### Database Architecture & Key Collections\n" + cache["data_dictionary"][:3500])

    return "\n\n".join(sections)


def get_full_knowledge(topic: Optional[str] = None) -> str:
    """
    Retrieve full text of a knowledge topic ('data_dictionary', 'business_rules', 'manufacturing_standards', or 'all').
    """
    cache = get_knowledge_cache()
    if not topic or topic.strip().lower() in ("all", "*"):
        return "\n\n---\n\n".join([f"## {k.upper()}\n{v}" for k, v in cache.items()])

    key = topic.strip().lower().replace(".md", "")
    if key in cache:
        return cache[key]

    for k, v in cache.items():
        if key in k.lower():
            return v

    available = ", ".join(cache.keys())
    return f"Knowledge topic '{topic}' not found. Available topics: {available}"
