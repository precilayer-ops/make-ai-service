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


async def record_audit_log(
    *,
    user: Optional[Dict[str, Any]],
    endpoint: str,
    model: Optional[str],
    status: str,
    latency_ms: float,
    conversation_id: Optional[str] = None,
    response_chars: int = 0,
    error: Optional[str] = None,
) -> None:
    """Persist structured AI telemetry strictly in ai_db['audit_logs'] without impacting callers."""
    if db_manager.ai_db is None:
        return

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
) -> AsyncGenerator[str, None]:
    """Stream SSE chunks while capturing completion text, model metadata, and audit telemetry."""
    start_time = time.perf_counter()
    reply_parts = []
    resolved_model = requested_model
    stream_error: Optional[str] = None
    status_label = "success"
    cancelled = False

    try:
        async for sse_chunk in generator:
            if sse_chunk.startswith("data: "):
                try:
                    payload = json.loads(sse_chunk[6:].strip())
                    if payload.get("text"):
                        reply_parts.append(payload["text"])
                    if payload.get("model"):
                        resolved_model = payload["model"]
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
            model=resolved_model or settings.GEMINI_FLASH_MODEL,
            status=status_label,
            latency_ms=latency_ms,
            response_chars=response_chars,
            error=stream_error,
        )
        if cancelled:
            try:
                asyncio.get_running_loop().create_task(record_audit_log(**audit_kwargs))
            except RuntimeError:
                pass
        else:
            await record_audit_log(**audit_kwargs)
