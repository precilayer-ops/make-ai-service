import asyncio
import inspect
import json
import logging
import os
import re
import time
from typing import Any, AsyncGenerator, Callable, Dict, List, Optional, Tuple, Union, get_args, get_origin

import boto3
from botocore.exceptions import BotoCoreError, ClientError

from config import settings
from core.prompts import UPLOAD_DIR, get_system_instruction_async
from schemas.chat import ChatMessage, ChatResponse
from services.analytics_tools import ERP_ANALYTICS_TOOLS

logger = logging.getLogger("make_ai_service.llm_router")

_MAX_TOOL_ROUNDS = 6
_BEDROCK_MAX_DOC_BYTES = 4_500_000
_ENGINEERING_KEYWORDS = (
    "gd&t", "gdt", "tolerance", "blueprint", "2d drawing", "cam", "fixture",
    "feeds and speeds", "feed rate", "rpm", "chatter", "dfm", "thin wall",
    "ncr", "capa", "root cause", "surface finish", "ra ", "anodiz", "heat treat",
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


def build_bedrock_tool_config(tools: List[Callable[..., Any]]) -> Tuple[Dict[str, Any], Dict[str, Callable[..., Any]]]:
    """Convert Python tool callables into AWS Bedrock Converse toolConfig specs + lookup map."""
    tool_specs: List[Dict[str, Any]] = []
    registry: Dict[str, Callable[..., Any]] = {}

    for fn in tools:
        sig = inspect.signature(fn)
        properties: Dict[str, Any] = {}
        required: List[str] = []

        for param_name, param in sig.parameters.items():
            json_type = _json_type_for_annotation(param.annotation)
            properties[param_name] = {"type": json_type, "description": param_name.replace("_", " ")}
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
        candidates = [settings.BEDROCK_FAST_MODEL, settings.BEDROCK_FALLBACK_MODEL, settings.BEDROCK_ENG_MODEL]

    return "bedrock", list(dict.fromkeys(c for c in candidates if c))


def _execute_tool(registry: Dict[str, Callable[..., Any]], name: str, tool_input: Dict[str, Any]) -> str:
    """Run a registered read-only Python tool safely and serialize JSON result for Bedrock."""
    fn = registry.get(name)
    if fn is None:
        return json.dumps({"error": f"Unknown tool '{name}'"})
    try:
        res = fn(**(tool_input or {}))
        out = json.dumps(res, default=str)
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
    ) -> Tuple[str, str, Dict[str, Any]]:
        """Execute multi-round Bedrock Converse tool-calling loop and accumulate token usage."""
        client = self.bedrock_client
        working_msgs = list(messages)
        infer_cfg = {"temperature": temperature, "maxTokens": 4096}
        usage_totals: Dict[str, Any] = {
            "input_tokens": 0,
            "output_tokens": 0,
            "total_tokens": 0,
            "tool_calls_count": 0,
            "tool_names": [],
        }

        for _ in range(_MAX_TOOL_ROUNDS):
            converse_kwargs: Dict[str, Any] = {
                "modelId": model_id,
                "messages": working_msgs,
                "system": [{"text": system_prompt}],
                "inferenceConfig": infer_cfg,
            }
            if tool_config is not None:
                converse_kwargs["toolConfig"] = tool_config
            resp = await asyncio.to_thread(client.converse, **converse_kwargs)
            u = resp.get("usage") or {}
            in_t = int(u.get("inputTokens") or 0)
            out_t = int(u.get("outputTokens") or 0)
            tot_t = int(u.get("totalTokens") or (in_t + out_t))
            usage_totals["input_tokens"] += in_t
            usage_totals["output_tokens"] += out_t
            usage_totals["total_tokens"] += tot_t

            out_msg = resp.get("output", {}).get("message", {})
            stop_reason = resp.get("stopReason", "end_turn")
            working_msgs.append(out_msg)

            if stop_reason != "tool_use":
                texts = [b["text"] for b in out_msg.get("content", []) if "text" in b]
                raw_text = "\n".join(texts).strip()
                clean_text = re.sub(r"<thinking>.*?</thinking>\s*", "", raw_text, flags=re.DOTALL).strip()
                return clean_text, stop_reason, usage_totals

            tool_results = []
            for block in out_msg.get("content", []):
                if "toolUse" not in block:
                    continue
                tu = block["toolUse"]
                usage_totals["tool_calls_count"] += 1
                usage_totals["tool_names"].append(tu["name"])
                result_str = await asyncio.to_thread(
                    _execute_tool, registry, tu["name"], tu.get("input") or {}
                )
                tool_results.append({
                    "toolResult": {
                        "toolUseId": tu["toolUseId"],
                        "content": [{"text": result_str}],
                    }
                })
            working_msgs.append({"role": "user", "content": tool_results})

        return "Reached maximum tool execution rounds without a final response.", "max_tokens", usage_totals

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
        converse_msgs, has_media = await asyncio.to_thread(_normalize_bedrock_messages, prompt, messages)
        provider, candidates = select_bedrock_models(
            prompt=prompt,
            messages=messages,
            model_override=model,
            provider_mode=provider_mode,
            has_media=has_media,
        )

        if provider == "bedrock" and self.is_bedrock_configured():
            sys_prompt = system_instruction or await get_system_instruction_async()
            if disable_tools:
                tool_config, registry = None, {}
            else:
                tool_config, registry = build_bedrock_tool_config(ERP_ANALYTICS_TOOLS)
            temp_val = float(temperature if temperature is not None else 0.2)
            last_err: Optional[Exception] = None

            for m_id in candidates:
                try:
                    text, stop_reason, usage_totals = await self._run_bedrock_converse(
                        m_id, converse_msgs, sys_prompt, temp_val, tool_config, registry
                    )
                    return ChatResponse(
                        text=text,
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
                    logger.warning(f"Bedrock profile '{m_id}' failed ({e}); trying next candidate...")

            if last_err is not None:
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
    ) -> AsyncGenerator[str, None]:
        """Stream SSE chunks from Amazon Bedrock ConverseStream with automatic tool execution & Gemini fallback."""
        converse_msgs, has_media = await asyncio.to_thread(_normalize_bedrock_messages, prompt, messages)
        provider, candidates = select_bedrock_models(
            prompt=prompt,
            messages=messages,
            model_override=model,
            provider_mode=provider_mode,
            has_media=has_media,
        )

        if provider == "bedrock" and self.is_bedrock_configured():
            sys_prompt = system_instruction or await get_system_instruction_async()
            if disable_tools:
                tool_config, registry = None, {}
            else:
                tool_config, registry = build_bedrock_tool_config(ERP_ANALYTICS_TOOLS)
            temp_val = float(temperature if temperature is not None else 0.2)
            client = self.bedrock_client

            for m_id in candidates:
                yielded_any = False
                working_msgs = list(converse_msgs)
                usage_totals: Dict[str, Any] = {
                    "input_tokens": 0,
                    "output_tokens": 0,
                    "total_tokens": 0,
                    "tool_calls_count": 0,
                    "tool_names": [],
                }
                try:
                    for _ in range(_MAX_TOOL_ROUNDS):
                        stream_kwargs: Dict[str, Any] = {
                            "modelId": m_id,
                            "messages": working_msgs,
                            "system": [{"text": sys_prompt}],
                            "inferenceConfig": {"temperature": temp_val, "maxTokens": 4096},
                        }
                        if tool_config is not None:
                            stream_kwargs["toolConfig"] = tool_config
                        resp = await asyncio.to_thread(client.converse_stream, **stream_kwargs)
                        stream_events = await asyncio.to_thread(lambda r=resp: list(r.get("stream", [])))
                        assistant_blocks: List[Dict[str, Any]] = []
                        active_blocks: Dict[int, Dict[str, Any]] = {}
                        round_text_chunks: List[str] = []
                        stop_reason = "end_turn"

                        for ev in stream_events:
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
                                    round_text_chunks.append(txt)
                                elif "toolUse" in delta:
                                    active_blocks.setdefault(idx, {"type": "toolUse", "input_str": ""})["input_str"] += delta["toolUse"].get("input", "")
                            elif "contentBlockStop" in ev:
                                idx = ev["contentBlockStop"]["contentBlockIndex"]
                                blk = active_blocks.pop(idx, None)
                                if blk:
                                    if blk["type"] == "text" and blk["text"]:
                                        assistant_blocks.append({"text": blk["text"]})
                                    elif blk["type"] == "toolUse":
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
                                u = (ev["metadata"] or {}).get("usage") or {}
                                in_t = int(u.get("inputTokens") or 0)
                                out_t = int(u.get("outputTokens") or 0)
                                tot_t = int(u.get("totalTokens") or (in_t + out_t))
                                usage_totals["input_tokens"] += in_t
                                usage_totals["output_tokens"] += out_t
                                usage_totals["total_tokens"] += tot_t

                        if assistant_blocks:
                            working_msgs.append({"role": "assistant", "content": assistant_blocks})

                        if stop_reason != "tool_use":
                            # Only stream text to the user on the final answer round (drops pre-tool internal narration).
                            for txt in round_text_chunks:
                                yielded_any = True
                                yield f"data: {json.dumps({'text': txt, 'done': False})}\n\n"
                            yield f"data: {json.dumps({'text': '', 'done': True, 'model': m_id, 'usage': usage_totals})}\n\n"
                            return

                        tool_results = []
                        for blk in assistant_blocks:
                            if "toolUse" not in blk:
                                continue
                            tu = blk["toolUse"]
                            usage_totals["tool_calls_count"] += 1
                            usage_totals["tool_names"].append(tu["name"])
                            result_str = await asyncio.to_thread(
                                _execute_tool, registry, tu["name"], tu.get("input") or {}
                            )
                            tool_results.append({
                                "toolResult": {
                                    "toolUseId": tu["toolUseId"],
                                    "content": [{"text": result_str}],
                                }
                            })
                        working_msgs.append({"role": "user", "content": tool_results})

                    yield f"data: {json.dumps({'text': '', 'done': True, 'model': m_id, 'usage': usage_totals})}\n\n"
                    return

                except Exception as e:
                    if yielded_any:
                        logger.error(f"Bedrock mid-stream error on {m_id}: {e}")
                        yield f"data: {json.dumps({'error': str(e), 'done': True, 'model': m_id})}\n\n"
                        return
                    logger.warning(f"Bedrock stream profile '{m_id}' failed ({e}); failing over...")

        yield f"data: {json.dumps({'error': 'AWS Bedrock is not configured or all model profiles failed.', 'done': True})}\n\n"


llm_router = LLMRouter()
