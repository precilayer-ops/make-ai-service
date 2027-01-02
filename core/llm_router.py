import asyncio
import threading
import inspect
import json
import logging
import os
import re
import time
import typing
from typing import Any, AsyncGenerator, Callable, Dict, List, Optional, Tuple, Union, get_args, get_origin

import boto3
from botocore.config import Config as BotoConfig
from botocore.exceptions import BotoCoreError, ClientError

from config import settings
from core.guardrails import (
    refusal_reply,
    StreamSanitizer,
    is_out_of_scope,
    latest_user_text,
    sanitize_text,
    earlier_user_texts,
    should_force_tool,
    wants_technical,
)
from core.intent import callable_tools, challenge_note, draft_note, followup_note, names_period, nc_context, outside_letter, resolve_intent, select_tools, supplier_letter
from core.progress import BACKUP_MODEL, CORRECTING, READING, START, StatusTracker, tool_status
from core.numfmt import indian_grouping
from core.timefmt import india_times
from core.verify import check_answer, checks_apply, closing_note, repair_figures, repair_notice
from core.prompts import UPLOAD_DIR, get_system_instruction_async, today_note
from schemas.chat import ChatMessage, ChatResponse
from core.tool_topics import narrow_to_topics, show_more_tools
from core.access import denied_tool_reply, filter_tools, without_internal_notes
from services.action_cards import ASK_COMMENT, card_request, cards_from, cards_text, comment_without_text, not_saved_note, without_card_turns
from services.nc_tools import add_source, start_sources
from services.analytics_tools import ERP_ANALYTICS_TOOLS

logger = logging.getLogger("make_ai_service.llm_router")

_MAX_TOOL_ROUNDS = 6
_BEDROCK_MAX_DOC_BYTES = 4_500_000
_ENGINEERING_KEYWORDS = (
    "gd&t", "gdt", "tolerance", "blueprint", "2d drawing", "cam", "fixture",
    "feeds and speeds", "feed rate", "rpm", "chatter", "dfm", "thin wall",
    "surface finish", "ra ", "anodiz", "heat treat",
    "passivat", "milling setup", "turning setup", "workholding", "step ", ".stp",
)


def _json_type_for_annotation(annotation: Any) -> str:
    """Map a Python type annotation (including Optional[T]) to a JSON Schema primitive type."""
    origin = get_origin(annotation)
    if origin is Union:
        non_none = [a for a in get_args(annotation) if a is not type(None)]
        if non_none:
            return _json_type_for_annotation(non_none[0])
    if annotation is int:
        return "integer"
    if annotation is float:
        return "number"
    if annotation is bool:
        return "boolean"
    return "string"


def _param_docs(fn: Callable[..., Any]) -> Dict[str, str]:
    """Parameter descriptions from the 'Args:' block of a tool's docstring."""
    doc = inspect.getdoc(fn) or ""
    m = re.search(r"^Args:\s*$", doc, re.M)
    if not m:
        return {}
    out: Dict[str, str] = {}
    current = None
    for line in doc[m.end():].splitlines():
        if re.match(r"^(Returns|Raises|Example)", line):
            break
        pm = re.match(r"^\s+(\w+)(?:\s*\([^)]*\))?:\s*(.*)$", line)
        if pm:
            current = pm.group(1)
            out[current] = pm.group(2).strip()
        elif current and line.strip():
            out[current] += " " + line.strip()
    return {k: v[:300] for k, v in out.items()}


def build_bedrock_tool_config(tools: List[Callable[..., Any]]) -> Tuple[Dict[str, Any], Dict[str, Callable[..., Any]]]:
    """Convert Python tool callables into AWS Bedrock Converse toolConfig specs + lookup map."""
    tool_specs: List[Dict[str, Any]] = []
    registry: Dict[str, Callable[..., Any]] = {}

    for fn in tools:
        sig = inspect.signature(fn)
        properties: Dict[str, Any] = {}
        required: List[str] = []

        param_docs = _param_docs(fn)
        try:
            hints = typing.get_type_hints(fn)  # resolves string annotations from `from __future__ import annotations`
        except Exception:
            hints = {}
        for param_name, param in sig.parameters.items():
            json_type = _json_type_for_annotation(hints.get(param_name, param.annotation))
            properties[param_name] = {"type": json_type, "description": param_docs.get(param_name) or param_name.replace("_", " ")}
            if param.default is inspect.Parameter.empty:
                required.append(param_name)

        doc = (inspect.getdoc(fn) or fn.__name__).strip()
        description = doc[:1000] if len(doc) > 1000 else doc

        tool_specs.append({
            "toolSpec": {
                "name": fn.__name__,
                "description": description,
                "inputSchema": {
                    "json": {
                        "type": "object",
                        "properties": properties,
                        "required": required,
                    }
                },
            }
        })
        registry[fn.__name__] = fn

    return {"tools": tool_specs}, registry


def _sanitize_doc_name(filename: str) -> str:
    """Sanitize filename for Bedrock Converse document.name constraints."""
    stem = os.path.splitext(filename)[0] or "attachment"
    cleaned = re.sub(r"[^a-zA-Z0-9\s\-\(\)\[\]]+", "_", stem).strip()
    return (cleaned or "attachment")[:80]


def _load_bedrock_media_block(file_info: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    """Load an S3 or local PDF/image attachment as a Bedrock Converse document/image content block."""
    from services.s3_storage import download_bytes, extract_s3_location, is_s3_configured

    url = (file_info.get("url") or "").strip()
    name = (file_info.get("name") or "").strip()
    s3_bucket, s3_key = extract_s3_location(file_info)
    filename = name or (s3_key.split("/")[-1] if s3_key else url.split("?")[0].split("/")[-1])
    ext = os.path.splitext(filename)[1].lower()
    mime_type = (file_info.get("type") or "").lower()

    is_pdf = "pdf" in mime_type or ext == ".pdf"
    is_nc = ext in (".nc", ".gcode")
    img_fmt = None
    if not is_pdf and not is_nc:
        if "png" in mime_type or ext == ".png":
            img_fmt = "png"
        elif "jpeg" in mime_type or "jpg" in mime_type or ext in (".jpg", ".jpeg"):
            img_fmt = "jpeg"
        elif "webp" in mime_type or ext == ".webp":
            img_fmt = "webp"
        else:
            return None

    data: Optional[bytes] = None
    if s3_key and is_s3_configured():
        try:
            data = download_bytes(s3_key, bucket=s3_bucket)
        except Exception as e:
            logger.warning(f"Could not download attachment from S3 ({s3_bucket}/{s3_key}): {e}")

    if data is None and url:
        local_name = os.path.basename(url.split("?")[0])
        filepath = os.path.join(UPLOAD_DIR, local_name)
        if os.path.exists(filepath):
            try:
                with open(filepath, "rb") as f:
                    data = f.read()
            except Exception as e:
                logger.warning(f"Could not read local attachment {filepath}: {e}")

    if data is None or len(data) > _BEDROCK_MAX_DOC_BYTES:
        return None

    if is_nc:
        nc_text = data.decode("utf-8", errors="replace")
        if len(nc_text) > 32000:
            nc_text = nc_text[:32000] + "\n... [truncated at 32000 chars]"
        return {"text": f"[Attached CNC Program: {filename}]\n```gcode\n{nc_text}\n```"}
    if is_pdf:
        return {"document": {"format": "pdf", "name": _sanitize_doc_name(filename), "source": {"bytes": data}}}
    return {"image": {"format": img_fmt, "source": {"bytes": data}}}


def _normalize_bedrock_messages(
    prompt: Optional[str],
    messages: Optional[List[ChatMessage]],
) -> Tuple[List[Dict[str, Any]], bool]:
    """Build alternating Bedrock Converse messages and detect whether visual/PDF attachments exist."""
    raw_items: List[Tuple[str, str, Optional[List[Dict[str, Any]]]]] = []
    has_media = False

    if messages:
        for m in messages:
            role = "assistant" if m.role in ("assistant", "model") else "user"
            raw_items.append((role, (m.content or "").strip(), getattr(m, "files", None)))
    if prompt and prompt.strip():
        raw_items.append(("user", prompt.strip(), None))

    if not raw_items:
        raise ValueError("Either 'prompt' or 'messages' must be provided.")

    # Bound history to the latest 16 turns and only attach heavy media from the last 2 user turns.
    if len(raw_items) > 16:
        raw_items = raw_items[-16:]
    user_indices = [i for i, (r, _, _) in enumerate(raw_items) if r == "user"]
    media_cutoff_idx = user_indices[-2] if len(user_indices) >= 2 else 0

    converse_msgs: List[Dict[str, Any]] = []
    for idx, (role, text, files) in enumerate(raw_items):
        blocks: List[Dict[str, Any]] = []
        if text:
            blocks.append({"text": text})
        if files and idx >= media_cutoff_idx:
            for f in files:
                media = _load_bedrock_media_block(f)
                if media is not None:
                    has_media = True
                    blocks.append(media)
        if not blocks:
            continue

        if converse_msgs and converse_msgs[-1]["role"] == role:
            converse_msgs[-1]["content"].extend(blocks)
        else:
            converse_msgs.append({"role": role, "content": blocks})

    if not converse_msgs or converse_msgs[0]["role"] != "user":
        converse_msgs.insert(0, {"role": "user", "content": [{"text": "Hello."}]})

    return converse_msgs, has_media


def select_bedrock_models(
    prompt: Optional[str],
    messages: Optional[List[ChatMessage]],
    model_override: Optional[str],
    provider_mode: Optional[str],
    has_media: bool = False,
) -> Tuple[str, List[str]]:
    """
    Decide ordered AWS Bedrock inference profile IDs for the request.
    """
    mode = (provider_mode or settings.AI_PROVIDER_MODE or "auto").strip().lower()
    override = (model_override or "").strip()

    if override and any(override.startswith(p) for p in ("global.", "in.", "apac.", "us.", "eu.", "anthropic.", "amazon.")):
        candidates = [override, settings.BEDROCK_FAST_MODEL, settings.BEDROCK_FALLBACK_MODEL]
        return "bedrock", list(dict.fromkeys(c for c in candidates if c))

    combined_text = " ".join(
        [prompt or ""] + [m.content for m in (messages or []) if m.content]
    ).lower()
    needs_engineering = (
        mode == "engineering"
        or has_media
        or any(kw in combined_text for kw in _ENGINEERING_KEYWORDS)
    )

    if needs_engineering:
        candidates = [settings.BEDROCK_ENG_MODEL, settings.BEDROCK_FAST_MODEL, settings.BEDROCK_FALLBACK_MODEL]
    else:
        candidates = [settings.BEDROCK_FAST_MODEL, settings.BEDROCK_ENG_MODEL, settings.BEDROCK_FALLBACK_MODEL]

    return "bedrock", list(dict.fromkeys(c for c in candidates if c))


def _execute_tool(registry: Dict[str, Callable[..., Any]], name: str, tool_input: Dict[str, Any]) -> str:
    """Run a registered read-only Python tool safely and serialize JSON result for Bedrock."""
    fn = registry.get(name)
    if fn is None:
        return json.dumps(denied_tool_reply(name) or {"error": f"Unknown tool '{name}'"})
    try:
        res = fn(**(tool_input or {}))
        out = json.dumps(india_times(json.loads(json.dumps(res, default=str))))
        add_source(out)
        if len(out) > 32000:
            return json.dumps({
                "truncated": True,
                "note": "Tool result exceeded 32000 chars and was truncated; narrow your filter or limit.",
                "preview": out[:31500],
            })
        return out
    except Exception as e:
        logger.warning(f"Tool '{name}' failed: {e}")
        return json.dumps({"error": str(e)})


def _tool_setup(
    intent: str, permitted: List[Callable[..., Any]], user_text: str, earlier: List[str], page_note: str = "",
    card_tools: Optional[List[Callable[..., Any]]] = None,
) -> Tuple[Dict[str, Any], Dict[str, Any], Dict[str, Callable[..., Any]]]:
    """The tools offered at first (those for the question's subject), the full list for when they turn out not to be
    enough, and the functions a call may run."""
    cards = card_tools or []
    full = select_tools(intent, permitted, nc_context(user_text, earlier))
    offered = narrow_to_topics(full, intent, user_text, earlier, page_note)
    registry = {**callable_tools(full + cards, permitted + cards), show_more_tools.__name__: show_more_tools}
    configs = [build_bedrock_tool_config(tools + cards)[0] for tools in (offered, full)]
    if not names_period(user_text, earlier):
        for config in configs:
            _without_year(config)
    return configs[0], configs[1], registry


def _without_year(tool_config: Dict[str, Any]) -> None:
    """Take the optional year filter off the tools. The model filled in the current year by itself for questions that
    named no period, and in January answered that there were no records. The ERP dashboard keeps it: without a year it
    shows the current one, not all time."""
    for tool in tool_config["tools"]:
        spec = tool["toolSpec"]
        if spec["name"] != "get_erp_dashboard_summary":
            spec["inputSchema"]["json"]["properties"].pop("year", None)


def _needs_more_tools(tool_uses: List[Dict[str, Any]], tool_config: Dict[str, Any]) -> bool:
    """True when the model asked for the remaining tools, or called one it was not offered."""
    offered = {t["toolSpec"]["name"] for t in tool_config["tools"]} - {show_more_tools.__name__}
    return any(tu["name"] not in offered for tu in tool_uses)


_CACHE_POINT = {"cachePoint": {"type": "default"}}


def _new_usage() -> Dict[str, Any]:
    return {"input_tokens": 0, "output_tokens": 0, "total_tokens": 0, "tool_calls_count": 0, "tool_names": []}


def _carry_usage(carry: Dict[str, int], attempt: Dict[str, Any]) -> None:
    """Keep the tokens of a failed model attempt: Bedrock billed them even though the answer came from another model."""
    for k in ("input_tokens", "output_tokens", "total_tokens"):
        carry[k] += attempt[k]


def _add_usage(totals: Dict[str, Any], u: Dict[str, Any]) -> None:
    """Add one Bedrock `usage` block to running totals. Prompt-cache reads/writes are billed but reported
    separately from inputTokens, so they are counted as input (at the full rate: never under-estimates)."""
    in_t = int(u.get("inputTokens") or 0) + int(u.get("cacheReadInputTokens") or 0) + int(u.get("cacheWriteInputTokens") or 0)
    out_t = int(u.get("outputTokens") or 0)
    totals["input_tokens"] += in_t
    totals["output_tokens"] += out_t
    totals["total_tokens"] += in_t + out_t



def _supports_prompt_cache(model_id: str) -> bool:
    """Only Claude profiles get cachePoint blocks; others may reject them and trigger failover."""
    return "anthropic" in (model_id or "").lower()


def _system_blocks(sys_prompt: str, model_id: str) -> List[Dict[str, Any]]:
    blocks: List[Dict[str, Any]] = [{"text": sys_prompt}]
    if _supports_prompt_cache(model_id):
        blocks.append(_CACHE_POINT)
    return blocks


def _tool_config_for(
    tool_config: Optional[Dict[str, Any]], model_id: str, force_tool: bool = False
) -> Optional[Dict[str, Any]]:
    """Per-model tool config: cache marker on Claude, and optionally force a tool call this round."""
    if tool_config is None:
        return None
    cfg = tool_config
    if _supports_prompt_cache(model_id):
        cfg = {**cfg, "tools": [*cfg["tools"], _CACHE_POINT]}
    if force_tool:
        cfg = {**cfg, "toolChoice": {"any": {}}}
    return cfg


def _max_tokens_for(model_id: str) -> int:
    """Claude profiles allow longer answers; Nova stays at the 4096 limit it is known to accept."""
    return 8192 if _supports_prompt_cache(model_id) else 4096


def _round_max_tokens(model_id: str, forced: bool, user_text: str) -> int:
    """Length limit of one model round. A forced round only writes a tool call: room for the call plus a copy of what
    the user pasted (an NC program to lint). Qwen sometimes spends a forced round's whole limit without writing anything
    (about 35 s at 4096 tokens); the short limit lets the empty-reply retry start within seconds."""
    if not forced:
        return _max_tokens_for(model_id)
    return min(_max_tokens_for(model_id), 1024 + len(user_text))


_SHORT_RETRY = (
    "Your last reply used up the length limit without giving an answer. Answer the question now in a short, direct "
    "reply (a few lines or a short list), without repeating yourself."
)
# The same when nothing has been looked up yet: a forced first round can run out of room without any tool call, and the
# retry must not become an answer that skipped the lookup (a draft email with every detail left as a placeholder).
_LOOKUP_RETRY = (
    "Your last reply used up the length limit before calling any tool. If the question needs records, call the tool that "
    "holds them first, with short arguments; then answer in a short, direct reply."
)
_CODE_NUDGE = (
    "You have not read the source code for this yet. Call find_in_code for this feature, then read_code_file on the "
    "best matching backend file, and answer only from what you read. If nothing relevant is found, say you could not verify it."
)
_CODE_READ_TOOLS = {"read_code_file"}
_EMPTY_ANSWER = "I couldn't produce an answer to that. Please rephrase the question or add a little more detail."


def _turn_notes(intent: str, user_text: str, msgs: List[Dict[str, Any]]) -> str:
    """The notes for the end of the latest message: draft or analysis rules, and the rule for a challenged answer."""
    answered_before = any(m.get("role") == "assistant" for m in msgs)
    return "\n\n".join(n for n in (draft_note(intent, user_text), challenge_note(user_text, answered_before)) if n)


def _with_tail_note(msgs: List[Dict[str, Any]], note: str) -> List[Dict[str, Any]]:
    """The messages with a note at the end of the latest one (always the user's), for one round only: never stored, so
    the note is never repeated."""
    if not note:
        return msgs
    return [*msgs[:-1], {**msgs[-1], "content": [*msgs[-1]["content"], {"text": note}]}]


def _add_user_text(msgs: List[Dict[str, Any]], text: str) -> None:
    """Add user text without breaking role alternation or leaving an empty message.

    If the last message is already from the user (the model's reply was empty and was not stored),
    the text is merged into it instead of creating a second consecutive user message.
    """
    if msgs and msgs[-1].get("role") == "user":
        msgs[-1] = {**msgs[-1], "content": list(msgs[-1].get("content") or []) + [{"text": text}]}
    else:
        msgs.append({"role": "user", "content": [{"text": text}]})


def _valid_blocks(content: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Drop tool calls with no name: Bedrock rejects them when they are sent back in the history."""
    return [b for b in content if "toolUse" not in b or (b["toolUse"].get("name") or "").strip()]
_BUDGET_NOTICE = "Your tool budget is used up. Do not call any more tools: answer the user now, in plain business language, from what you have read. Say what you could not verify."


def _with_budget_notice(tool_results: List[Dict[str, Any]], round_idx: int) -> List[Dict[str, Any]]:
    """Before the final model round, tell the model to stop calling tools and answer."""
    if round_idx >= _MAX_TOOL_ROUNDS - 2:
        return tool_results + [{"text": _BUDGET_NOTICE}]
    return tool_results


def _needs_code_read(require_code: bool, nudged: bool, tool_names: List[str], round_idx: int) -> bool:
    """True when a how-it-works answer is about to be given without any source file having been read."""
    return require_code and not nudged and round_idx < _MAX_TOOL_ROUNDS - 1 and not (_CODE_READ_TOOLS & set(tool_names))


_TRUNCATION_NOTICE = "\n\n_⚠️ This answer hit the length limit and was cut off. Ask me to continue and I'll pick up where it stopped._"


async def _execute_tool_uses(
    registry: Dict[str, Callable[..., Any]],
    tool_uses: List[Dict[str, Any]],
    usage_totals: Dict[str, Any],
    seen_calls: Optional[set] = None,
) -> List[Dict[str, Any]]:
    """Run all tool calls requested in one model turn concurrently and build toolResult blocks.

    An identical repeat of an earlier call (same tool and input) is not re-run: weak models sometimes
    loop on the same lookup, so they get a note to answer from the result they already have.
    """
    seen = seen_calls if seen_calls is not None else set()

    async def _run(tu: Dict[str, Any]) -> str:
        key = (tu["name"], json.dumps(tu.get("input") or {}, sort_keys=True, default=str))
        if key in seen:
            return json.dumps({"note": "You already made this exact call; its result is earlier in the conversation. "
                                       "Answer the user now using that result, or state what could not be found."})
        seen.add(key)
        if tu["name"] == show_more_tools.__name__:  # not a lookup: an answer after it alone still has no data behind it
            logger.info("The model asked for the tools left out for this question")
            return show_more_tools()
        usage_totals["tool_calls_count"] += 1
        usage_totals["tool_names"].append(tu["name"])
        return await asyncio.to_thread(_execute_tool, registry, tu["name"], tu.get("input") or {})

    results = await asyncio.gather(*[_run(tu) for tu in tool_uses])
    return [
        {"toolResult": {"toolUseId": tu["toolUseId"], "content": [{"text": res}]}}
        for tu, res in zip(tool_uses, results)
    ]


async def _iter_bedrock_stream(client: Any, stream_kwargs: Dict[str, Any]) -> AsyncGenerator[Dict[str, Any], None]:
    """Yield ConverseStream events as they arrive instead of waiting for the whole response.

    If the consumer stops (user pressed Stop, page closed) the reader thread is told to quit, so the model stops
    generating and no more tokens are billed.
    """
    loop = asyncio.get_running_loop()
    queue: asyncio.Queue = asyncio.Queue()
    end = object()
    stop = threading.Event()

    def pump() -> None:
        resp = None
        try:
            resp = client.converse_stream(**stream_kwargs)
            for ev in resp.get("stream", []):
                if stop.is_set():
                    break
                loop.call_soon_threadsafe(queue.put_nowait, ev)
        except Exception as e:  # surfaced to the consumer below
            loop.call_soon_threadsafe(queue.put_nowait, e)
        finally:
            closer = getattr(resp.get("stream"), "close", None) if isinstance(resp, dict) else None
            if stop.is_set() and callable(closer):
                try:
                    closer()
                except Exception:  # noqa: BLE001
                    pass
            loop.call_soon_threadsafe(queue.put_nowait, end)

    loop.run_in_executor(None, pump)
    try:
        while True:
            item = await queue.get()
            if item is end:
                return
            if isinstance(item, Exception):
                raise item
            yield item
    finally:
        stop.set()


class LLMRouter:
    """Unified AWS Bedrock (Nova / Claude) router."""

    def __init__(self):
        self._bedrock_client = None

    def is_bedrock_configured(self) -> bool:
        """
        Return True when dedicated BEDROCK_AWS_* keys are set, or EC2 IAM Role mode is active.
        Prevents accidentally calling Bedrock with S3-only dev credentials in another AWS account.
        """
        key = (settings.BEDROCK_AWS_ACCESS_KEY_ID or "").strip()
        secret = (settings.BEDROCK_AWS_SECRET_ACCESS_KEY or "").strip()
        if key and secret and not key.startswith("your_") and not secret.startswith("your_"):
            return True
        if settings.BEDROCK_USE_IAM_ROLE:
            return True
        return False

    @property
    def bedrock_client(self):
        if self._bedrock_client is None and self.is_bedrock_configured():
            kwargs: Dict[str, Any] = {"region_name": settings.BEDROCK_AWS_REGION}
            if settings.BEDROCK_AWS_ACCESS_KEY_ID and settings.BEDROCK_AWS_SECRET_ACCESS_KEY:
                kwargs["aws_access_key_id"] = settings.BEDROCK_AWS_ACCESS_KEY_ID
                kwargs["aws_secret_access_key"] = settings.BEDROCK_AWS_SECRET_ACCESS_KEY
            kwargs["config"] = BotoConfig(
                read_timeout=settings.BEDROCK_READ_TIMEOUT_S,
                connect_timeout=settings.BEDROCK_CONNECT_TIMEOUT_S,
                retries={"max_attempts": settings.BEDROCK_MAX_ATTEMPTS, "mode": "adaptive"},
            )
            self._bedrock_client = boto3.client("bedrock-runtime", **kwargs)
        return self._bedrock_client

    async def _run_bedrock_converse(
        self,
        model_id: str,
        messages: List[Dict[str, Any]],
        system_prompt: str,
        temperature: float,
        tool_config: Dict[str, Any],
        registry: Dict[str, Callable[..., Any]],
        force_tool: bool = False,
        require_code: bool = False,
        intent: str = "unknown",
        usage_totals: Optional[Dict[str, Any]] = None,
        user_text: str = "",
        full_tool_config: Optional[Dict[str, Any]] = None,
    ) -> Tuple[str, str, Dict[str, Any]]:
        """Execute multi-round Bedrock Converse tool-calling loop and accumulate token usage."""
        client = self.bedrock_client
        working_msgs = list(messages)
        tail_note = _turn_notes(intent, user_text, messages)
        if usage_totals is None:
            usage_totals = _new_usage()

        seen_calls: set = set()
        nudged = False
        repaired = False
        retried_empty_cut = False
        force_next = False
        for round_idx in range(_MAX_TOOL_ROUNDS):
            forced = tool_config is not None and ((force_tool and round_idx == 0) or force_next)
            converse_kwargs: Dict[str, Any] = {
                "modelId": model_id,
                "messages": _with_tail_note(working_msgs, tail_note),
                "system": _system_blocks(system_prompt, model_id),
                "inferenceConfig": {"temperature": temperature, "maxTokens": _round_max_tokens(model_id, forced, user_text)},
            }
            if tool_config is not None:
                converse_kwargs["toolConfig"] = _tool_config_for(tool_config, model_id, forced)
            force_next = False
            resp = await asyncio.to_thread(client.converse, **converse_kwargs)
            _add_usage(usage_totals, resp.get("usage") or {})

            out_msg = resp.get("output", {}).get("message", {})
            if out_msg.get("content"):
                out_msg = {**out_msg, "content": _valid_blocks(out_msg["content"])}
            stop_reason = resp.get("stopReason", "end_turn")
            if any("toolUse" in b for b in out_msg.get("content", [])):
                stop_reason = "tool_use"  # some models (Mistral) report max_tokens alongside a complete tool call
            elif stop_reason == "tool_use":
                stop_reason = "end_turn"  # the only tool call was invalid and dropped
            if out_msg.get("content"):
                working_msgs.append(out_msg)  # an empty reply is never stored: Bedrock rejects empty messages

            if stop_reason != "tool_use" and _needs_code_read(require_code, nudged, usage_totals["tool_names"], round_idx):
                nudged, force_next = True, True
                _add_user_text(working_msgs, _CODE_NUDGE)
                continue

            if stop_reason != "tool_use":
                texts = [b["text"] for b in out_msg.get("content", []) if "text" in b]
                raw_text = "\n".join(texts).strip()
                clean_text = re.sub(r"<thinking>.*?</thinking>\s*", "", raw_text, flags=re.DOTALL).strip()
                if stop_reason == "max_tokens" and not clean_text and not retried_empty_cut and round_idx < _MAX_TOOL_ROUNDS - 1:
                    retried_empty_cut = True  # ran out of room without saying anything: ask once for a short direct reply
                    logger.info("Model hit the length limit with no answer; retrying once with a short-answer request")
                    _add_user_text(working_msgs, _SHORT_RETRY if usage_totals["tool_names"] else _LOOKUP_RETRY)
                    continue
                if tool_config is not None:
                    clean_text = repair_figures(clean_text, working_msgs, len(messages), usage_totals["tool_names"], intent)
                refs, amounts = check_answer(clean_text, working_msgs, len(messages), usage_totals["tool_names"], intent) if tool_config is not None else ([], [])
                if (refs or amounts) and not repaired and round_idx < _MAX_TOOL_ROUNDS - 1:
                    repaired = True
                    usage_totals["verify_flags"] = refs + amounts
                    logger.info(f"Answer verification flagged {refs + amounts}; asking the model to correct it")
                    _add_user_text(working_msgs, repair_notice(refs, amounts))
                    force_next = not usage_totals["tool_names"]  # nothing was looked up: make the model look it up
                    continue
                # the note quotes figures as the draft wrote them: regroup them with the answer so they read the same
                clean_text = indian_grouping(clean_text + (closing_note(refs, amounts) if refs or amounts else ""))
                if stop_reason == "max_tokens":
                    clean_text += _TRUNCATION_NOTICE
                if not clean_text.strip() or clean_text.strip() == "(no content)":
                    clean_text = _EMPTY_ANSWER
                return clean_text, stop_reason, usage_totals

            tool_uses = [b["toolUse"] for b in out_msg.get("content", []) if "toolUse" in b]
            tool_results = await _execute_tool_uses(registry, tool_uses, usage_totals, seen_calls)
            if full_tool_config is not None and _needs_more_tools(tool_uses, tool_config):
                tool_config = full_tool_config
            working_msgs.append({"role": "user", "content": _with_budget_notice(tool_results, round_idx)})

        return _EMPTY_ANSWER, "max_tokens", usage_totals

    async def generate_chat(
        self,
        prompt: Optional[str] = None,
        messages: Optional[List[ChatMessage]] = None,
        system_instruction: Optional[str] = None,
        model: Optional[str] = None,
        temperature: Optional[float] = 0.2,
        provider_mode: Optional[str] = None,
        disable_tools: bool = False,
    ) -> ChatResponse:
        """Route a synchronous chat request to Amazon Bedrock (or Gemini fallback)."""
        start_time = time.perf_counter()
        user_text = latest_user_text(prompt, messages)
        if is_out_of_scope(user_text):
            return ChatResponse(
                text=refusal_reply(user_text),
                model="guardrail",
                finish_reason="GUARDRAIL",
                latency_ms=round((time.perf_counter() - start_time) * 1000, 2),
                instance=settings.INSTANCE_NAME,
            )
        intent = "unknown" if disable_tools else resolve_intent(user_text, earlier_user_texts(prompt, messages))
        force_tool = should_force_tool(user_text, intent)
        converse_msgs, has_media = await asyncio.to_thread(_normalize_bedrock_messages, prompt, messages)
        provider, candidates = select_bedrock_models(
            prompt=prompt,
            messages=messages,
            model_override=model,
            provider_mode=provider_mode,
            has_media=has_media,
        )

        if provider == "bedrock" and self.is_bedrock_configured():
            sys_prompt = (system_instruction or await get_system_instruction_async()) + today_note()
            if not disable_tools:
                sys_prompt += followup_note(user_text, earlier_user_texts(prompt, messages))
            if disable_tools:
                tool_config, full_tool_config, registry = None, None, {}
            else:
                logger.info(f"Chat intent={intent}")
                start_sources(earlier_user_texts(prompt, messages) + [user_text])
                permitted, access_note = filter_tools(ERP_ANALYTICS_TOOLS)
                sys_prompt += access_note
                tool_config, full_tool_config, registry = _tool_setup(intent, permitted, user_text, earlier_user_texts(prompt, messages))
            temp_val = float(temperature if temperature is not None else 0.2)
            last_err: Optional[Exception] = None
            carry = {"input_tokens": 0, "output_tokens": 0, "total_tokens": 0}

            for m_id in candidates:
                attempt = _new_usage()
                try:
                    text, stop_reason, usage_totals = await self._run_bedrock_converse(
                        m_id, converse_msgs, sys_prompt, temp_val, tool_config, registry,
                        force_tool=force_tool, require_code=(intent == "app_howto"), intent=intent,
                        usage_totals=attempt, user_text=user_text, full_tool_config=full_tool_config,
                    )
                    for k, v in carry.items():
                        usage_totals[k] += v
                    return ChatResponse(
                        text=sanitize_text(text, wants_technical(user_text)),
                        model=m_id,
                        finish_reason=stop_reason.upper(),
                        latency_ms=round((time.perf_counter() - start_time) * 1000, 2),
                        instance=settings.INSTANCE_NAME,
                        input_tokens=usage_totals["input_tokens"],
                        output_tokens=usage_totals["output_tokens"],
                        total_tokens=usage_totals["total_tokens"],
                        tool_calls_count=usage_totals["tool_calls_count"],
                        tool_names=usage_totals["tool_names"],
                    )
                except (ClientError, BotoCoreError, Exception) as e:
                    last_err = e
                    _carry_usage(carry, attempt)
                    logger.warning(f"Bedrock profile '{m_id}' failed ({type(e).__name__}: {e}); trying next candidate...")

            if last_err is not None:
                last_err.billed_usage = carry  # lets the caller audit tokens spent on attempts that all failed
                raise last_err

        raise RuntimeError("AWS Bedrock credentials are not configured.")

    async def generate_chat_stream(
        self,
        prompt: Optional[str] = None,
        messages: Optional[List[ChatMessage]] = None,
        system_instruction: Optional[str] = None,
        model: Optional[str] = None,
        temperature: Optional[float] = 0.2,
        provider_mode: Optional[str] = None,
        disable_tools: bool = False,
        page_note: str = "",
        actions: Optional[List[str]] = None,
    ) -> AsyncGenerator[str, None]:
        """Stream SSE chunks from Amazon Bedrock ConverseStream with automatic tool execution & Gemini fallback.
        page_note: what the person has open in the app (core/page_context.py).
        actions: the changes the app can save for this person from a card (services/action_cards.py)."""
        user_text = latest_user_text(prompt, messages)
        if is_out_of_scope(user_text):
            yield f"data: {json.dumps({'text': refusal_reply(user_text), 'done': False})}\n\n"
            yield f"data: {json.dumps({'text': '', 'done': True, 'model': 'guardrail'})}\n\n"
            return
        if not disable_tools and comment_without_text(user_text, actions):
            yield f"data: {json.dumps({'text': ASK_COMMENT, 'done': False})}\n\n"
            yield f"data: {json.dumps({'text': '', 'done': True, 'model': 'guardrail'})}\n\n"
            return
        carry = {"input_tokens": 0, "output_tokens": 0, "total_tokens": 0}  # tokens of failed attempts
        tracker = StatusTracker()
        yield tracker.next(START)  # first sign of life, before any setup work
        card_tools, card_rules = ([], "") if disable_tools else card_request(user_text, earlier_user_texts(prompt, messages), actions)
        intent = "unknown" if disable_tools else "data" if card_tools else resolve_intent(user_text, earlier_user_texts(prompt, messages))
        to_outsider = intent == "draft" and outside_letter(user_text)
        if to_outsider:
            messages = without_card_turns(messages or [])
        force_tool = should_force_tool(user_text, intent)
        converse_msgs, has_media = await asyncio.to_thread(_normalize_bedrock_messages, prompt, messages)
        provider, candidates = select_bedrock_models(
            prompt=prompt,
            messages=messages,
            model_override=model,
            provider_mode=provider_mode,
            has_media=has_media,
        )

        if provider == "bedrock" and self.is_bedrock_configured():
            sys_prompt = (system_instruction or await get_system_instruction_async()) + today_note()
            if not disable_tools:
                sys_prompt += followup_note(user_text, earlier_user_texts(prompt, messages))
            if disable_tools:
                tool_config, full_tool_config, registry = None, None, {}
            else:
                logger.info(f"Chat intent={intent}")
                start_sources(earlier_user_texts(prompt, messages) + [user_text])
                permitted, access_note = filter_tools(ERP_ANALYTICS_TOOLS)
                if to_outsider:
                    permitted = without_internal_notes(permitted, to_supplier=supplier_letter(user_text, page_note))
                sys_prompt += access_note
                tool_config, full_tool_config, registry = _tool_setup(
                    intent, permitted, user_text, earlier_user_texts(prompt, messages), page_note, card_tools)
            require_code = intent == "app_howto"
            tail_note = "\n\n".join(n for n in (page_note, _turn_notes(intent, user_text, converse_msgs), card_rules) if n)
            page_facts = [{"role": "user", "content": [{"text": page_note}]}] if page_note else []  # the answer may state them
            temp_val = float(temperature if temperature is not None else 0.2)
            client = self.bedrock_client
            allow_technical = wants_technical(user_text)

            def _reported(t: Dict[str, Any]) -> Dict[str, Any]:
                return {**t, **{k: t[k] + carry[k] for k in carry}}

            for m_id in candidates:
                yielded_any = False
                working_msgs = list(converse_msgs)
                usage_totals = _new_usage()
                seen_calls: set = set()
                sanitizer = StreamSanitizer(allow_technical)
                nudged = False
                repaired = False
                retried_empty_cut = False
                force_next = False
                try:
                    for round_idx in range(_MAX_TOOL_ROUNDS):
                        forced = tool_config is not None and ((force_tool and round_idx == 0) or force_next)
                        stream_kwargs: Dict[str, Any] = {
                            "modelId": m_id,
                            "messages": _with_tail_note(working_msgs, tail_note),
                            "system": _system_blocks(sys_prompt, m_id),
                            "inferenceConfig": {"temperature": temp_val, "maxTokens": _round_max_tokens(m_id, forced, user_text)},
                        }
                        if tool_config is not None:
                            stream_kwargs["toolConfig"] = _tool_config_for(tool_config, m_id, forced)
                        force_next = False
                        # How-it-works answers are held until we know source code was read (else we send the model back).
                        hold_code = require_code and not nudged and not (_CODE_READ_TOOLS & set(usage_totals["tool_names"]))
                        # Live-data answers are held until checked against the tool results (see core/verify.py).
                        verify_on = tool_config is not None and checks_apply(intent, usage_totals["tool_names"])
                        hold = hold_code or verify_on
                        held: List[str] = []
                        assistant_blocks: List[Dict[str, Any]] = []
                        active_blocks: Dict[int, Dict[str, Any]] = {}
                        stop_reason = "end_turn"

                        async for ev in _iter_bedrock_stream(client, stream_kwargs):
                            if "contentBlockStart" in ev:
                                idx = ev["contentBlockStart"]["contentBlockIndex"]
                                start_info = ev["contentBlockStart"].get("start", {})
                                if "toolUse" in start_info:
                                    active_blocks[idx] = {
                                        "type": "toolUse",
                                        "toolUseId": start_info["toolUse"]["toolUseId"],
                                        "name": start_info["toolUse"]["name"],
                                        "input_str": "",
                                    }
                                else:
                                    active_blocks[idx] = {"type": "text", "text": ""}
                            elif "contentBlockDelta" in ev:
                                idx = ev["contentBlockDelta"]["contentBlockIndex"]
                                delta = ev["contentBlockDelta"].get("delta", {})
                                if "text" in delta:
                                    txt = delta["text"]
                                    active_blocks.setdefault(idx, {"type": "text", "text": ""})["text"] += txt
                                    if hold:
                                        held.append(txt)
                                    else:
                                        safe = sanitizer.feed(txt)
                                        if safe:
                                            yielded_any = True
                                            yield f"data: {json.dumps({'text': safe, 'done': False})}\n\n"
                                elif "toolUse" in delta:
                                    active_blocks.setdefault(idx, {"type": "toolUse", "input_str": ""})["input_str"] += delta["toolUse"].get("input", "")
                            elif "contentBlockStop" in ev:
                                idx = ev["contentBlockStop"]["contentBlockIndex"]
                                blk = active_blocks.pop(idx, None)
                                if blk:
                                    if blk["type"] == "text" and blk["text"]:
                                        assistant_blocks.append({"text": blk["text"]})
                                    elif blk["type"] == "toolUse" and (blk.get("name") or "").strip():
                                        raw_in = blk.get("input_str", "").strip()
                                        parsed_in = json.loads(raw_in) if raw_in else {}
                                        assistant_blocks.append({
                                            "toolUse": {
                                                "toolUseId": blk["toolUseId"],
                                                "name": blk["name"],
                                                "input": parsed_in,
                                            }
                                        })
                            elif "messageStop" in ev:
                                stop_reason = ev["messageStop"].get("stopReason", "end_turn")
                            elif "metadata" in ev:
                                _add_usage(usage_totals, (ev["metadata"] or {}).get("usage") or {})
                                # running total, so a stop or error later in the answer still gets audited
                                yield f"data: {json.dumps({'text': '', 'done': False, 'usage_so_far': _reported(usage_totals)})}\n\n"

                        if assistant_blocks:
                            working_msgs.append({"role": "assistant", "content": assistant_blocks})
                            if any("toolUse" in b for b in assistant_blocks):
                                stop_reason = "tool_use"  # see converse path: tool call wins over a max_tokens report
                            elif stop_reason == "tool_use":
                                stop_reason = "end_turn"

                        if stop_reason != "tool_use" and hold_code and _needs_code_read(require_code, nudged, usage_totals["tool_names"], round_idx):
                            nudged, force_next = True, True
                            _add_user_text(working_msgs, _CODE_NUDGE)
                            if line := tracker.next(READING):
                                yield line
                            continue

                        if stop_reason == "max_tokens" and not "".join(held).strip() and not retried_empty_cut and round_idx < _MAX_TOOL_ROUNDS - 1:
                            retried_empty_cut = True  # ran out of room without saying anything: ask once for a short direct reply
                            logger.info("Model hit the length limit with no answer; retrying once with a short-answer request")
                            _add_user_text(working_msgs, _SHORT_RETRY if usage_totals["tool_names"] else _LOOKUP_RETRY)
                            continue

                        refs: List[str] = []
                        amounts: List[str] = []
                        if stop_reason != "tool_use" and verify_on:
                            held = [repair_figures("".join(held), page_facts + working_msgs, len(page_facts + converse_msgs), usage_totals["tool_names"], intent)]
                            refs, amounts = check_answer("".join(held), page_facts + working_msgs, len(page_facts + converse_msgs), usage_totals["tool_names"], intent)
                            if (refs or amounts) and not repaired and round_idx < _MAX_TOOL_ROUNDS - 1:
                                repaired = True
                                usage_totals["verify_flags"] = refs + amounts
                                logger.info(f"Answer verification flagged {refs + amounts}; asking the model to correct it")
                                _add_user_text(working_msgs, repair_notice(refs, amounts))
                                force_next = not usage_totals["tool_names"]
                                if line := tracker.next(CORRECTING):
                                    yield line
                                continue

                        if stop_reason != "tool_use":
                            for txt in ([indian_grouping("".join(held))] if held else []):
                                safe = sanitizer.feed(txt)
                                if safe:
                                    yielded_any = True
                                    yield f"data: {json.dumps({'text': safe, 'done': False})}\n\n"
                            tail = sanitizer.flush()
                            if tail:
                                yield f"data: {json.dumps({'text': tail, 'done': False})}\n\n"
                            if refs or amounts:
                                note = indian_grouping(closing_note(refs, amounts), rupee_answer="₹" in "".join(held))
                                yield f"data: {json.dumps({'text': note, 'done': False})}\n\n"
                            if card_rules and (note := not_saved_note("".join(b.get("text", "") for b in assistant_blocks))):
                                yield f"data: {json.dumps({'text': note, 'done': False})}\n\n"
                            if stop_reason == "max_tokens":
                                yield f"data: {json.dumps({'text': _TRUNCATION_NOTICE, 'done': False})}\n\n"
                            yield f"data: {json.dumps({'text': '', 'done': True, 'model': m_id, 'usage': _reported(usage_totals), 'truncated': stop_reason == 'max_tokens'})}\n\n"
                            return

                        tool_uses = [blk["toolUse"] for blk in assistant_blocks if "toolUse" in blk]
                        for label in dict.fromkeys(tool_status(tu["name"]) for tu in tool_uses):
                            if line := tracker.next(label):
                                yield line
                        tool_results = await _execute_tool_uses(registry, tool_uses, usage_totals, seen_calls)
                        if cards := cards_from(tool_results):  # the person decides now: no further model round
                            yield f"data: {json.dumps({'text': cards_text(cards), 'done': False})}\n\n"
                            for card in cards:
                                yield f"data: {json.dumps({'card': card, 'done': False})}\n\n"
                            yield f"data: {json.dumps({'text': '', 'done': True, 'model': m_id, 'usage': _reported(usage_totals)})}\n\n"
                            return
                        if full_tool_config is not None and _needs_more_tools(tool_uses, tool_config):
                            tool_config = full_tool_config
                        working_msgs.append({"role": "user", "content": _with_budget_notice(tool_results, round_idx)})

                    yield f"data: {json.dumps({'text': _EMPTY_ANSWER, 'done': False})}\n\n"
                    yield f"data: {json.dumps({'text': '', 'done': True, 'model': m_id, 'usage': _reported(usage_totals)})}\n\n"
                    return

                except Exception as e:
                    if yielded_any:
                        logger.error(f"Bedrock mid-stream error on {m_id}: {e}")
                        yield f"data: {json.dumps({'error': str(e), 'done': True, 'model': m_id, 'usage': _reported(usage_totals)})}\n\n"
                        return
                    _carry_usage(carry, usage_totals)
                    logger.warning(f"Bedrock stream profile '{m_id}' failed ({type(e).__name__}: {e}); failing over...")
                    if line := tracker.next(BACKUP_MODEL):
                        yield line

        yield f"data: {json.dumps({'error': 'AWS Bedrock is not configured or all model profiles failed.', 'done': True, 'usage': {**_new_usage(), **carry}})}\n\n"


llm_router = LLMRouter()
