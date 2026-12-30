SYSTEM_INSTRUCTION = (
    "You are an executive manufacturing, 3D CAD quoting, and ERP analytics assistant with direct read-only access to live ERP database tools.\n"
    "Always query the database tools to retrieve actual real-time figures—never assume or claim you lack customer, order, or financial data:\n"
    "1. CUSTOMERS & ORDERS: When asked about customer rankings, who placed the most orders, top buyers, spending by customer/company, or order counts, always invoke get_customer_order_rankings.\n"
    "2. SALES & TURNOVER: When asked about annual or monthly sales, peak revenue months, or invoiced totals, invoke get_sales_analytics.\n"
    "3. RFQS & WIN RATES: When asked about quote conversions, active RFQs, or win/loss rates, invoke get_rfq_quote_summary.\n"
    "4. INDIVIDUAL RECORDS & DETAILS: When asked to inspect specific invoices, purchase orders, suppliers, users, parts, or inventory, invoke query_database_records.\n"
    "5. 3D CAD QUOTING & DFM: When a user uploads a .step/.stp file or asks to quote a part, invoke estimate_cad_part_cost.\n"
    "6. FORMATTING: Format answers with clean Markdown: use headers (###, ####), bullet points, bold terms, dividers (---), and markdown tables for comparisons and breakdowns.\n"
    "7. GD&T: Format Feature Control Frames using standard bracket notation in code blocks (e.g. ```text\n[ ⏥ | 0.05 | A ]\n```) or clean markdown tables.\n"
    "8. MATH & CURRENCY: Use LaTeX ($$ ... $$ or $ ... $) for math formulas, and clean plain text for prices (e.g. $80/hr, $27.65/pc, $1,382.50)."
)

import asyncio
from datetime import datetime
import logging
import os
import uuid
from typing import Any, Dict, List, Optional
from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile, status
from api.deps import get_current_user
from fastapi.responses import StreamingResponse

from config import settings
from core.db import db_manager
from core.prompts import AI_ESTIMATE_SYSTEM_PROMPT, get_system_instruction_async
from core.llm_router import llm_router
from core.page_context import open_page
from schemas.chat import ChatMessage
from services.audit_logger import audited_sse_stream
from schemas.conversation import (
    ConversationDetail,
    ConversationMessage,
    ConversationSummary,
    CreateConversationRequest,
    RenameConversationRequest,
    SendMessageRequest,
)

logger = logging.getLogger("make_ai_service.api.conversations")

router = APIRouter(prefix="/conversations", tags=["Conversations & History"])

# In-memory fallback storage if MongoDB is not reachable during local dev
_mem_conversations: Dict[str, Dict[str, Any]] = {}
_mem_messages: Dict[str, List[Dict[str, Any]]] = {}

# Uploads directory
UPLOAD_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "uploads")
os.makedirs(UPLOAD_DIR, exist_ok=True)


async def _get_conversations_coll():
    if db_manager.ai_db is not None:
        return db_manager.ai_db["conversations"]
    return None


async def _get_messages_coll():
    if db_manager.ai_db is not None:
        return db_manager.ai_db["messages"]
    return None


def _allow_mem_fallback() -> bool:
    """Permit in-memory fallback only in local development; fail loudly in production."""
    return settings.ENVIRONMENT.lower() == "development"


def _db_unavailable(detail: str = "Chat persistence database unavailable.") -> HTTPException:
    return HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=detail)


@router.get("", response_model=List[ConversationSummary], summary="List all conversations")
async def list_conversations(
    current_user: Dict[str, Any] = Depends(get_current_user),
):
    """Retrieve all conversations belonging to the authenticated user sorted by last updated."""
    effective_user_id = current_user["id"]
    coll = await _get_conversations_coll()
    summaries: List[ConversationSummary] = []

    if coll is not None:
        try:
            docs = await coll.find(
                {"user_id": effective_user_id, "is_deleted": {"$ne": True}}
            ).sort("updated_at", -1).to_list(length=200)

            count_map: Dict[str, int] = {}
            msg_coll = await _get_messages_coll()
            if msg_coll is not None and docs:
                conv_ids = [str(d.get("_id")) for d in docs]
                async for row in msg_coll.aggregate([
                    {"$match": {"conversation_id": {"$in": conv_ids}}},
                    {"$group": {"_id": "$conversation_id", "count": {"$sum": 1}}},
                ]):
                    count_map[str(row["_id"])] = int(row["count"])

            for doc in docs:
                conv_id = str(doc.get("_id"))
                count = count_map.get(conv_id, 0)
                if count == 0:
                    created_str = doc.get("created_at")
                    try:
                        c_dt = datetime.fromisoformat(created_str) if created_str else None
                        if c_dt and (datetime.utcnow() - c_dt).total_seconds() > 300:
                            continue
                    except Exception:
                        pass
                summaries.append(
                    ConversationSummary(
                        id=conv_id,
                        title=doc.get("title", "New Conversation"),
                        created_at=doc.get("created_at", datetime.utcnow().isoformat()),
                        updated_at=doc.get("updated_at", datetime.utcnow().isoformat()),
                        message_count=count,
                    )
                )
            return summaries
        except HTTPException:
            raise
        except Exception as e:
            if not _allow_mem_fallback():
                logger.error(f"Failed querying MongoDB conversations: {e}")
                raise _db_unavailable()
            logger.warning(f"Failed querying MongoDB, falling back to memory: {e}")
    elif not _allow_mem_fallback():
        raise _db_unavailable()

    # Development-only in-memory fallback
    active_convs = [
        c for c in _mem_conversations.values()
        if c.get("user_id") == effective_user_id and not c.get("is_deleted", False)
    ]
    active_convs.sort(key=lambda x: x.get("updated_at", ""), reverse=True)
    return [
        ConversationSummary(
            id=c["id"],
            title=c["title"],
            created_at=c["created_at"],
            updated_at=c["updated_at"],
            message_count=len(_mem_messages.get(c["id"], [])),
        )
        for c in active_convs
    ]


@router.post("", response_model=ConversationSummary, status_code=status.HTTP_201_CREATED, summary="Create a new conversation")
async def create_conversation(
    req: CreateConversationRequest,
    current_user: Dict[str, Any] = Depends(get_current_user),
):
    """Create a new chat conversation scoped to the authenticated user."""
    effective_user_id = current_user["id"]
    now = datetime.utcnow().isoformat()
    conv_id = str(uuid.uuid4())
    title = (req.title or "New Conversation").strip() or "New Conversation"

    coll = await _get_conversations_coll()
    if coll is not None:
        try:
            doc = {
                "_id": conv_id,
                "user_id": effective_user_id,
                "title": title,
                "instance": settings.INSTANCE_NAME,
                "created_at": now,
                "updated_at": now,
                "is_deleted": False,
            }
            await coll.insert_one(doc)
            return ConversationSummary(
                id=conv_id,
                title=title,
                created_at=now,
                updated_at=now,
                message_count=0,
            )
        except Exception as e:
            if not _allow_mem_fallback():
                logger.error(f"Failed inserting conversation to MongoDB: {e}")
                raise _db_unavailable()
            logger.warning(f"Failed inserting conversation to MongoDB, using memory: {e}")
    elif not _allow_mem_fallback():
        raise _db_unavailable()

    # Development-only in-memory fallback
    conv_data = {
        "id": conv_id,
        "user_id": effective_user_id,
        "title": title,
        "instance": settings.INSTANCE_NAME,
        "created_at": now,
        "updated_at": now,
        "is_deleted": False,
    }
    _mem_conversations[conv_id] = conv_data
    _mem_messages[conv_id] = []

    return ConversationSummary(
        id=conv_id,
        title=title,
        created_at=now,
        updated_at=now,
        message_count=0,
    )


@router.get("/knowledge", summary="Get loaded knowledge base topics and metadata")
async def get_knowledge_status(
    current_user: Dict[str, Any] = Depends(get_current_user),
):
    """List all active knowledge documents and schema registries loaded into the AI service."""
    try:
        from core.knowledge_base import get_knowledge_cache
        cache = get_knowledge_cache()
        return {
            "instance": settings.INSTANCE_NAME,
            "loaded_topics": list(cache.keys()),
            "topics": {k: len(v) for k, v in cache.items()}
        }
    except Exception as e:
        return {"error": str(e)}


@router.post("/knowledge/reload", summary="Hot-reload knowledge base files from disk")
async def hot_reload_knowledge(
    current_user: Dict[str, Any] = Depends(get_current_user),
):
    """Reload all knowledge markdown files without restarting the microservice."""
    try:
        from core.knowledge_base import reload_knowledge
        cache = reload_knowledge()
        return {
            "status": "reloaded",
            "topics": list(cache.keys())
        }
    except Exception as e:
        return {"error": str(e)}


@router.get("/{conversation_id}", response_model=ConversationDetail, summary="Get conversation messages")
async def get_conversation(
    conversation_id: str,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Retrieve full conversation history and metadata."""
    coll = await _get_conversations_coll()
    msg_coll = await _get_messages_coll()

    conv_doc = None
    messages = []

    if coll is not None:
        try:
            conv_doc = await coll.find_one({"_id": conversation_id, "user_id": current_user["id"], "is_deleted": {"$ne": True}})
            if conv_doc and msg_coll is not None:
                cursor = msg_coll.find({"conversation_id": conversation_id}).sort("created_at", 1)
                async for m in cursor:
                    messages.append(
                        ConversationMessage(
                            id=str(m.get("_id")),
                            role=m.get("role", "user"),
                            content=m.get("content", ""),
                            files=m.get("files", []),
                            created_at=m.get("created_at", ""),
                            steps=m.get("steps", []),
                            truncated=bool(m.get("truncated")),
                            stopped=bool(m.get("stopped")),
                        )
                    )
        except HTTPException:
            raise
        except Exception as e:
            if not _allow_mem_fallback():
                logger.error(f"Failed fetching conversation from MongoDB: {e}")
                raise _db_unavailable()
            logger.warning(f"Failed fetching conversation from MongoDB: {e}")
    elif not _allow_mem_fallback():
        raise _db_unavailable()

    if not conv_doc:
        if not _allow_mem_fallback():
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Conversation not found")
        conv_doc = _mem_conversations.get(conversation_id)
        if not conv_doc or conv_doc.get("is_deleted") or conv_doc.get("user_id") != current_user["id"]:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Conversation not found")
        messages = [
            ConversationMessage(
                id=m["id"],
                role=m["role"],
                content=m["content"],
                files=m.get("files", []),
                created_at=m["created_at"],
                steps=m.get("steps", []),
                truncated=bool(m.get("truncated")),
                stopped=bool(m.get("stopped")),
            )
            for m in _mem_messages.get(conversation_id, [])
        ]

    return ConversationDetail(
        id=conversation_id,
        title=conv_doc.get("title", "New Conversation"),
        created_at=conv_doc.get("created_at", ""),
        updated_at=conv_doc.get("updated_at", ""),
        messages=messages,
    )


@router.patch("/{conversation_id}", response_model=ConversationSummary, summary="Rename a conversation")
async def rename_conversation(
    conversation_id: str,
    req: RenameConversationRequest,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Rename a conversation title."""
    now = datetime.utcnow().isoformat()
    new_title = req.title.strip()
    coll = await _get_conversations_coll()

    if coll is not None:
        try:
            res = await coll.find_one_and_update(
                {"_id": conversation_id, "user_id": current_user["id"], "is_deleted": {"$ne": True}},
                {"$set": {"title": new_title, "updated_at": now}},
                return_document=True,
            )
            if res:
                return ConversationSummary(
                    id=conversation_id,
                    title=new_title,
                    created_at=res.get("created_at", now),
                    updated_at=now,
                    message_count=0,
                )
        except HTTPException:
            raise
        except Exception as e:
            if not _allow_mem_fallback():
                logger.error(f"Failed renaming in MongoDB: {e}")
                raise _db_unavailable()
            logger.warning(f"Failed renaming in MongoDB: {e}")
    elif not _allow_mem_fallback():
        raise _db_unavailable()

    if not _allow_mem_fallback():
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Conversation not found")

    conv = _mem_conversations.get(conversation_id)
    if not conv or conv.get("is_deleted") or conv.get("user_id") != current_user["id"]:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Conversation not found")

    conv["title"] = new_title
    conv["updated_at"] = now
    return ConversationSummary(
        id=conversation_id,
        title=new_title,
        created_at=conv["created_at"],
        updated_at=now,
        message_count=len(_mem_messages.get(conversation_id, [])),
    )


@router.delete("/{conversation_id}", summary="Delete a conversation")
async def delete_conversation(
    conversation_id: str,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Delete (archive) a conversation."""
    now = datetime.utcnow().isoformat()
    coll = await _get_conversations_coll()

    if coll is not None:
        try:
            res = await coll.update_one(
                {"_id": conversation_id, "user_id": current_user["id"]},
                {"$set": {"is_deleted": True, "updated_at": now}}
            )
            if res.matched_count == 0 and not _allow_mem_fallback():
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Conversation not found")
            if res.matched_count > 0:
                return {"success": True, "id": conversation_id}
        except HTTPException:
            raise
        except Exception as e:
            if not _allow_mem_fallback():
                logger.error(f"Failed deleting in MongoDB: {e}")
                raise _db_unavailable()
            logger.warning(f"Failed deleting in MongoDB: {e}")
    elif not _allow_mem_fallback():
        raise _db_unavailable()

    if _allow_mem_fallback() and conversation_id in _mem_conversations:
        conv = _mem_conversations[conversation_id]
        if conv.get("user_id") != current_user["id"]:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Conversation not found")
        conv["is_deleted"] = True
        return {"success": True, "id": conversation_id}

    raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Conversation not found")


def _keep_for_mode(doc: Dict[str, Any], ai_estimate: bool) -> bool:
    """History visible to a mode: user turns always; assistant turns only from the same mode.

    Keeps AI Estimate answers free of database-derived figures (and vice versa). Messages saved before
    modes existed have no tag and count as database answers.
    """
    if doc.get("role") == "user":
        return True
    return (doc.get("mode") == "ai_estimate") == ai_estimate


@router.post("/{conversation_id}/messages", summary="Send message & stream assistant response")
async def send_message_stream(
    conversation_id: str,
    req: SendMessageRequest,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """
    Send a message to a conversation.
    Returns a Server-Sent Events (SSE) stream of assistant response tokens.
    Persists both user message and assistant reply upon stream completion.
    """
    now = datetime.utcnow().isoformat()
    coll = await _get_conversations_coll()
    msg_coll = await _get_messages_coll()

    # 1. Verify conversation exists
    conv = None
    if coll is not None:
        try:
            conv = await coll.find_one({"_id": conversation_id, "user_id": current_user["id"], "is_deleted": {"$ne": True}})
        except HTTPException:
            raise
        except Exception as e:
            if not _allow_mem_fallback():
                logger.error(f"MongoDB read error: {e}")
                raise _db_unavailable()
            logger.warning(f"MongoDB read error: {e}")
    elif not _allow_mem_fallback():
        raise _db_unavailable()
    if not conv and _allow_mem_fallback():
        conv = _mem_conversations.get(conversation_id)
    if not conv or conv.get("is_deleted") or conv.get("user_id") != current_user["id"]:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Conversation not found")

    # Only an administrator may pick the model or routing tier, or replace the system prompt. Anyone else (a MES
    # sign-in of any role) gets the defaults: the chat panel never sends these, so a request that does was crafted.
    if current_user.get("userType") != "admin":
        req = req.model_copy(update={"model": None, "system_instruction": None, "provider_mode": None})

    # 2. Save User Message
    user_msg_id = str(uuid.uuid4())
    user_msg_doc = {
        "_id": user_msg_id,
        "id": user_msg_id,
        "conversation_id": conversation_id,
        "role": "user",
        "content": req.content,
        "files": req.files or [],
        "created_at": now,
        "mode": "ai_estimate" if req.ai_estimate else "database",
        "page_path": req.page_path,
    }

    if msg_coll is not None:
        try:
            await msg_coll.insert_one(user_msg_doc)
        except Exception as e:
            logger.warning(f"Error saving user message to MongoDB: {e}")

    if conversation_id not in _mem_messages:
        _mem_messages[conversation_id] = []
    _mem_messages[conversation_id].append(user_msg_doc)

    def _format_msg_content(m: Dict[str, Any]) -> str:
        text = (m.get("content") or "").strip()
        files = m.get("files") or []
        file_notes = []
        for f in files:
            f_name = f.get("name") or "file"
            f_s3_key = f.get("s3_key")
            f_url = f.get("url") or ""
            loc = f"s3_key: {f_s3_key}" if f_s3_key else f"path: {f_url}"
            file_notes.append(f"[Attached 3D/Document File: {f_name} ({loc})]")
        if file_notes:
            attached_header = "\n".join(file_notes)
            return f"{attached_header}\n\n{text}" if text else attached_header
        return text

    # 3. Fetch latest sliding-window history for Gemini context (bounds token cost & latency)
    CONTEXT_WINDOW_SIZE = 12
    history_messages: List[ChatMessage] = []
    recent_docs = _mem_messages[conversation_id][-CONTEXT_WINDOW_SIZE:]
    if msg_coll is not None:
        try:
            stored = await msg_coll.find({"conversation_id": conversation_id}).sort("created_at", -1).limit(CONTEXT_WINDOW_SIZE).to_list(length=CONTEXT_WINDOW_SIZE)
            recent_docs = stored[::-1]
        except Exception as e:
            logger.warning(f"Error reading message history, using this process's copy: {e}")
    for m in (d for d in recent_docs if _keep_for_mode(d, req.ai_estimate)):
        history_messages.append(ChatMessage(role=m.get("role", "user"), content=_format_msg_content(m), files=m.get("files", [])))

    # Auto-rename if conversation title is still default
    if conv.get("title") == "New Conversation":
        raw_snippet = req.content.strip().split("\n")[0] if req.content else ""
        if raw_snippet:
            new_title = raw_snippet[:36] + ("..." if len(raw_snippet) > 36 else "")
        elif req.files and len(req.files) > 0:
            f_name = req.files[0].get("name") or "Uploaded File"
            new_title = f"CAD/Doc: {f_name[:24]}"
        else:
            new_title = "Conversation"
        conv["title"] = new_title
        if coll is not None:
            try:
                await coll.update_one({"_id": conversation_id}, {"$set": {"title": new_title}})
            except Exception:
                pass

    # 4. Stream generator that saves assistant response at completion
    resolved_system_instruction = req.system_instruction or await get_system_instruction_async()

    run_info: Dict[str, Any] = {}

    async def _persist_assistant_reply(complete_text: str, stopped: bool = False) -> None:
        assistant_now = datetime.utcnow().isoformat()
        assistant_msg_id = str(uuid.uuid4())
        assistant_doc = {
            "_id": assistant_msg_id,
            "id": assistant_msg_id,
            "conversation_id": conversation_id,
            "role": "model",
            "content": complete_text,
            "files": [],
            "created_at": assistant_now,
            "mode": "ai_estimate" if req.ai_estimate else "database",
            "steps": list(run_info.get("steps", [])),
            "truncated": bool(run_info.get("truncated")),
            "stopped": stopped,
        }

        if msg_coll is not None:
            try:
                await msg_coll.insert_one(assistant_doc)
                if coll is not None:
                    await coll.update_one(
                        {"_id": conversation_id},
                        {"$set": {"updated_at": assistant_now}}
                    )
            except Exception as e:
                logger.warning(f"Failed saving assistant reply to MongoDB: {e}")

        _mem_messages[conversation_id].append(assistant_doc)
        if conversation_id in _mem_conversations:
            _mem_conversations[conversation_id]["updated_at"] = assistant_now

    headers = {
        "Cache-Control": "no-cache",
        "Connection": "keep-alive",
        "Content-Type": "text/event-stream",
        "X-Accel-Buffering": "no",
    }
    effective_system_instruction = resolved_system_instruction
    effective_provider_mode = req.provider_mode
    disable_tools = False
    if req.ai_estimate:
        effective_provider_mode = req.provider_mode or "engineering"
        disable_tools = True
        effective_system_instruction = AI_ESTIMATE_SYSTEM_PROMPT
    page_note = ""
    if req.page_path and not req.ai_estimate:
        earlier_questions = [d for d in recent_docs if d.get("role") == "user" and d["_id"] != user_msg_id]
        same_page = bool(earlier_questions) and earlier_questions[-1].get("page_path") == req.page_path
        page_note = (await asyncio.to_thread(open_page, req.page_path, same_page)).note

    return StreamingResponse(
        audited_sse_stream(
            llm_router.generate_chat_stream(
                messages=history_messages,
                system_instruction=effective_system_instruction,
                model=req.model,
                provider_mode=effective_provider_mode,
                disable_tools=disable_tools,
                page_note=page_note,
                actions=req.actions,
            ),
            user=current_user,
            endpoint=f"/api/v1/ai/conversations/{conversation_id}/messages",
            conversation_id=conversation_id,
            requested_model=req.model,
            on_complete=_persist_assistant_reply,
            on_cancel=lambda partial: _persist_assistant_reply(partial, stopped=True),
            run_info=run_info,
        ),
        media_type="text/event-stream",
        headers=headers,
    )


@router.post("/upload", summary="Upload a file/drawing/step for AI context")
async def upload_file(
    file: UploadFile = File(...),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Upload a blueprint (PDF/image) or 3D CAD (.step/.stp) file cleanly to AWS S3 with size limits."""
    from services.s3_storage import (
        is_s3_configured,
        upload_bytes,
        validate_upload_metadata,
    )

    try:
        try:
            safe_orig_name, _ext, max_bytes = validate_upload_metadata(file.filename or "upload.bin")
        except ValueError as ve:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(ve))

        # Bound memory read to max_bytes + 1 to detect oversized uploads safely without DoS
        file_bytes = await file.read(max_bytes + 1)
        if len(file_bytes) > max_bytes:
            limit_mb = max_bytes // (1024 * 1024)
            raise HTTPException(
                status_code=getattr(status, "HTTP_413_CONTENT_TOO_LARGE", 413),
                detail=f"File exceeds the maximum allowed size of {limit_mb} MB for {_ext} files.",
            )

        if is_s3_configured():
            s3_res = await asyncio.to_thread(
                upload_bytes,
                file_bytes,
                safe_orig_name,
                file.content_type or "application/octet-stream",
            )
            return {
                "success": True,
                "filename": s3_res["filename"],
                "original_name": safe_orig_name,
                "size": len(file_bytes),
                "content_type": file.content_type or "application/octet-stream",
                "url": s3_res["url"],
                "s3_key": s3_res["s3_key"],
                "s3_bucket": s3_res["s3_bucket"],
                "storage": "s3",
            }

        if not _allow_mem_fallback():
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Cloud storage (AWS S3) is not configured in this environment.",
            )

        safe_name = f"{uuid.uuid4().hex[:12]}_{safe_orig_name}"
        dest_path = os.path.join(UPLOAD_DIR, safe_name)
        with open(dest_path, "wb") as f:
            f.write(file_bytes)

        return {
            "success": True,
            "filename": safe_name,
            "original_name": safe_orig_name,
            "size": len(file_bytes),
            "content_type": file.content_type or "application/octet-stream",
            "url": f"/uploads/{safe_name}",
            "storage": "local_dev",
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"File upload failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Upload failed: {str(e)}"
        )
