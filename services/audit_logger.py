import asyncio
from datetime import datetime
import json
import logging
import time
from typing import Any, AsyncGenerator, Awaitable, Callable, Dict, Optional
import uuid

from config import settings
from core.db import db_manager

logger = logging.getLogger("make_ai_service.audit")


# USD per 1M tokens (input, output). Bedrock Mumbai (ap-south-1) list prices from the AWS Pricing API.
# Where two standard rows were listed (tier not labelled) the higher one is used, so cost is never under-estimated.
# More specific keys must come first: the first key found inside the model id wins.
_MODEL_PRICING_PER_1M: Dict[str, tuple] = {
    "mistral-large-3": (0.59, 1.76),
    "qwen3-vl": (0.62, 3.13),
    "qwen3-235b": (0.26, 1.04),
    "qwen3-next": (0.18, 1.44),
    "qwen3-32b": (0.18, 0.71),
    "qwen3-coder-480b": (0.53, 2.12),
    "qwen3-coder-30b": (0.18, 0.71),
    "kimi-k3": (3.30, 16.50),
    "kimi-k2": (0.72, 3.60),
    "deepseek": (0.74, 2.22),
    "gpt-oss-120b": (0.18, 0.71),
    "nova-2-pro": (1.48, 11.80),
    "nova-2-lite": (0.35, 2.95),
    "nova-lite": (0.071, 0.284),
    "nova-micro": (0.041, 0.164),
    "nova-pro": (0.94, 3.76),
    "haiku": (1.00, 5.00),
    "sonnet": (3.00, 15.00),
    "opus": (15.00, 75.00),
    "gemini": (0.10, 0.40),
}


_warned_models: set = set()


def _pricing_overrides() -> Dict[str, tuple]:
    raw = (settings.MODEL_PRICING_JSON or "").strip()
    if not raw:
        return {}
    try:
        return {str(k).lower(): (float(v[0]), float(v[1])) for k, v in json.loads(raw).items()}
    except (ValueError, TypeError, IndexError, AttributeError):
        logger.warning("MODEL_PRICING_JSON is not valid; ignoring it.")
        return {}


def estimate_cost_usd(model: Optional[str], input_tokens: int, output_tokens: int) -> float:
    """Estimate USD inference cost from model family and token counts."""
    m = (model or "").lower()
    in_rate, out_rate = (0.10, 0.40)
    for table in (_pricing_overrides(), _MODEL_PRICING_PER_1M):
        match = next((rates for key, rates in table.items() if key in m), None)
        if match:
            in_rate, out_rate = match
            break
    else:
        if m and m not in _warned_models:
            _warned_models.add(m)
            logger.warning(f"No price known for model '{m}'; using default {in_rate}/{out_rate} per 1M tokens. Set MODEL_PRICING_JSON.")
    cost = (max(0, input_tokens) * in_rate + max(0, output_tokens) * out_rate) / 1_000_000.0
    return round(cost, 6)


async def record_audit_log(
    *,
    user: Optional[Dict[str, Any]],
    endpoint: str,
    model: Optional[str],
    status: str,
    latency_ms: float,
    conversation_id: Optional[str] = None,
    response_chars: int = 0,
    input_tokens: int = 0,
    output_tokens: int = 0,
    total_tokens: int = 0,
    tool_calls_count: int = 0,
    tool_names: Optional[list] = None,
    error: Optional[str] = None,
) -> None:
    """Persist structured AI telemetry & token usage strictly in ai_db['audit_logs'] without impacting callers."""
    if db_manager.ai_db is None:
        return

    in_t = int(input_tokens or 0)
    out_t = int(output_tokens or 0)
    tot_t = int(total_tokens or (in_t + out_t))

    doc = {
        "_id": str(uuid.uuid4()),
        "user_id": (user or {}).get("id", "unknown"),
        "user_email": (user or {}).get("email", ""),
        "endpoint": endpoint,
        "conversation_id": conversation_id,
        "model": model,
        "status": status,
        "latency_ms": round(latency_ms, 2),
        "response_chars": int(response_chars),
        "input_tokens": in_t,
        "output_tokens": out_t,
        "total_tokens": tot_t,
        "tool_calls_count": int(tool_calls_count or 0),
        "tool_names": [str(t) for t in (tool_names or []) if t][:20],
        "estimated_cost_usd": estimate_cost_usd(model, in_t, out_t),
        "error": str(error)[:500] if error else None,
        "instance": settings.INSTANCE_NAME,
        "created_at": datetime.utcnow().isoformat(),
    }
    try:
        await db_manager.ai_db["audit_logs"].insert_one(doc)
    except Exception as e:
        logger.warning(f"Failed recording AI audit telemetry: {e}")


async def audited_sse_stream(
    generator: AsyncGenerator[str, None],
    *,
    user: Optional[Dict[str, Any]],
    endpoint: str,
    conversation_id: Optional[str] = None,
    requested_model: Optional[str] = None,
    on_complete: Optional[Callable[[str], Awaitable[None]]] = None,
    on_cancel: Optional[Callable[[str], Awaitable[None]]] = None,
    run_info: Optional[Dict[str, Any]] = None,
) -> AsyncGenerator[str, None]:
    """Stream SSE chunks while capturing completion text, model metadata, and audit telemetry.

    `run_info` (optional) is filled as the stream runs with `steps` (progress phrases shown to the user) and
    `truncated` (the answer hit the length limit). `on_cancel` receives the partial text if the client goes away.
    """
    start_time = time.perf_counter()
    reply_parts = []
    resolved_model = requested_model
    stream_error: Optional[str] = None
    status_label = "success"
    cancelled = False
    usage_totals: Dict[str, Any] = {
        "input_tokens": 0,
        "output_tokens": 0,
        "total_tokens": 0,
        "tool_calls_count": 0,
        "tool_names": [],
    }

    try:
        async for sse_chunk in generator:
            if sse_chunk.startswith("data: "):
                try:
                    payload = json.loads(sse_chunk[6:].strip())
                    if payload.get("text"):
                        reply_parts.append(payload["text"])
                    if payload.get("status") and run_info is not None:
                        steps = run_info.setdefault("steps", [])
                        if not steps or steps[-1] != payload["status"]:
                            steps.append(str(payload["status"]))
                    if payload.get("truncated") and run_info is not None:
                        run_info["truncated"] = True
                    if payload.get("model"):
                        resolved_model = payload["model"]
                    if isinstance(payload.get("usage") or payload.get("usage_so_far"), dict):
                        u = payload.get("usage") or payload["usage_so_far"]
                        usage_totals["input_tokens"] = int(u.get("input_tokens") or 0)
                        usage_totals["output_tokens"] = int(u.get("output_tokens") or 0)
                        usage_totals["total_tokens"] = int(u.get("total_tokens") or 0)
                        usage_totals["tool_calls_count"] = int(u.get("tool_calls_count") or 0)
                        usage_totals["tool_names"] = list(u.get("tool_names") or [])
                    if payload.get("error"):
                        stream_error = str(payload["error"])
                        status_label = "error"
                except Exception:
                    pass
            yield sse_chunk

        complete_text = "".join(reply_parts).strip()
        if on_complete is not None:
            await on_complete(complete_text)
    except (asyncio.CancelledError, GeneratorExit):
        cancelled = True
        status_label = "cancelled"
        partial = "".join(reply_parts).strip()
        if on_cancel is not None and partial:
            try:
                asyncio.get_running_loop().create_task(on_cancel(partial))
            except RuntimeError:
                pass
        raise
    except Exception as e:
        logger.error(f"Error during SSE streaming ({endpoint}): {e}")
        stream_error = str(e)
        status_label = "error"
        yield f"data: {json.dumps({'error': str(e), 'done': True})}\n\n"
    finally:
        latency_ms = (time.perf_counter() - start_time) * 1000
        response_chars = sum(len(part) for part in reply_parts)
        audit_kwargs = dict(
            user=user,
            endpoint=endpoint,
            conversation_id=conversation_id,
            model=resolved_model or settings.BEDROCK_FAST_MODEL,
            status=status_label,
            latency_ms=latency_ms,
            response_chars=response_chars,
            input_tokens=usage_totals["input_tokens"],
            output_tokens=usage_totals["output_tokens"],
            total_tokens=usage_totals["total_tokens"],
            tool_calls_count=usage_totals["tool_calls_count"],
            tool_names=usage_totals["tool_names"],
            error=stream_error,
        )
        if cancelled:
            try:
                asyncio.get_running_loop().create_task(record_audit_log(**audit_kwargs))
            except RuntimeError:
                pass
        else:
            await record_audit_log(**audit_kwargs)
