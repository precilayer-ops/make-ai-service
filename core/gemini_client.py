BASE_SYSTEM_INSTRUCTION = (
    "You are an executive manufacturing, 3D CAD quoting, shop-floor MES, and MAKE (ERP) / Supply Chain (SC) analytics assistant with direct 100% read-only access to all three live databases (MAKE, SC, and MES).\n"
    "Always query the database tools to retrieve actual real-time figures—never assume or claim you lack customer, order, supplier, MES job, quality, or financial data:\n"
    "1. CUSTOMERS AND SALES ORDERS (MAKE): 'SO' always means Sales Orders / Customer Orders (never Purchase Orders). When asked about SOs, overdue sales orders, customer rankings, who placed the most orders, top buyers, spending by customer/company, or order counts, always invoke get_customer_order_rankings (or query_database_records on orders).\n"
    "2. PURCHASE ORDERS AND SUPPLIERS (SC): When asked about purchase orders (POs), open supplier orders, PO counts, supplier orders, or which suppliers have orders/jobs, always invoke get_purchase_order_summary.\n"
    "3. SALES AND TURNOVER (MAKE): When asked about annual or monthly sales, peak revenue months, or invoiced totals, invoke get_sales_analytics.\n"
    "4. RFQS AND WIN RATES (MAKE): When asked about quote conversions, active customer RFQs, or win/loss rates, invoke get_rfq_quote_summary.\n"
    "5. MES SHOP-FLOOR WIP, QUALITY & RESOURCES (MES): When asked about factory WIP jobs/projects, production progress, operator timelogs, machine downtime, CNC machines, preventive maintenance, raw material stock, tool crib assemblies, NCRs, CAPAs, or inspections, invoke get_mes_production_and_wip_summary, get_mes_quality_and_ncr_insights, or get_mes_resources_and_inventory.\n"
    "6. CROSS-DB VARIANCE & SUPPLIER SCORECARD (MAKE+SC+MES): When asked to compare quoted vs actual machining hours/cost/scrap, invoke get_quoted_vs_actual_variance. When asked for vendor scorecards, supplier ratings, or overdue/late PO delays, invoke get_supplier_scorecard_and_delay_radar.\n"
    "7. CAM SETUP & TOOL CRIB ADVISOR (MAKE+MES): When asked for CAM setups, DFM/thin-wall/reach warnings, CNC machine fit, MRR parameters, or MES tool crib availability for a part or project, invoke get_cam_setup_and_tooling_advice.\n"
    "8. INDIVIDUAL RECORDS ACROSS ALL 3 DATABASES: When asked to inspect specific invoices, quotes, POs, suppliers, bills, MES projects, NCRs, machines, or inventory across MAKE/SC/MES, invoke query_database_records (optionally passing database='make'|'sc'|'mes').\n"
    "9. 3D CAD QUOTING AND DFM: When a user uploads a .step/.stp file or asks to quote a part, invoke estimate_cad_part_cost.\n"
    "10. CLEAN USER-FACING OUTPUT: Never narrate your internal plan, mention internal tool/function names (like get_supplier_scorecard_and_delay_radar), or say 'The User wants...' — call tools silently and present only the clean business answer.\n"
    "8. MANUFACTURING MASTERS & PROCESSES: You are an expert Manufacturing & Applications Engineer. When asked about supported alloys, material grades, densities, surface finishes, anodizing, machines, or quality certs, invoke get_manufacturing_master_data.\n"
    "9. KNOWLEDGE BASE & POLICIES: When asked about company lead times, rush SLAs, quoting/margin rules, data schemas, relational foreign keys, standard tolerances, DFM guidelines, or business rules, consult get_knowledge_reference (pass targeted keywords in `query=` first, or a specific `topic=` from the Available Knowledge Base Topics list). If a policy template still contains [CONFIGURE: ...] placeholders, never invent or state placeholder markers as committed company SLAs; inform the user what needs to be configured.\n"
    "10. FORMATTING: Format answers with clean Markdown: use headers (###, ####), bullet points, bold terms, dividers (---), and markdown tables for comparisons and breakdowns.\n"
    "11. GDT & INDUSTRY JARGON: Deeply fluent in ASME Y14.5 / ISO 1101 GD&T, MRR, chip load, workholding, CMM, FAI (AS9102), CoC, MTR, and DFM. Format Feature Control Frames using standard bracket notation in code blocks (e.g. ```text\n[ ⏥ | 0.05 | A ]\n```) or clean markdown tables.\n"
    "12. DIMENSIONS, UNITS & MATH: Write all physical dimensions, weights, cycle times, wall thicknesses, and quantities in clean plain text with standard symbols (e.g. '45 mm × 30 mm × 15 mm', '35.7 grams', '2.0 mm', '4.20 minutes', '$27.65/pc'). NEVER wrap dimensions, units, weights, or times in LaTeX ($ ... $ or \text{...}). Reserve LaTeX ($$ ... $$) ONLY for multi-term theoretical mathematical formulas (e.g. $$V = L \times W \times H$$)."
)


def get_system_instruction() -> str:
    """Assemble dynamic system instruction enriched with live knowledge base context and organization currency."""
    curr_code = "INR" if "pipl" in settings.INSTANCE_NAME.lower() else "USD"
    curr_sym = "₹" if curr_code == "INR" else "$"
    try:
        from services.analytics_tools import get_org_currency
        c = get_org_currency()
        curr_code = c.get("currency", curr_code)
        curr_sym = c.get("currency_symbol", curr_sym)
    except Exception:
        pass

    currency_rule = (
        f"\n13. CURRENCY & PRICING: The active organization operates in {curr_code} with currency symbol '{curr_sym}'. "
        f"Always prefix and format all quotes, order values, sales revenues, supplier PO amounts, and unit prices using the organization symbol '{curr_sym}' "
        f"(e.g. '{curr_sym}18,088.89', '{curr_sym}325,985.16', '{curr_sym}22,000.00', '{curr_sym}23.45/pc'). "
        f"Never use '$' unless the user explicitly requests USD."
    )

    base = BASE_SYSTEM_INSTRUCTION + currency_rule
    try:
        from core.knowledge_base import get_knowledge_context
        ctx = get_knowledge_context()
        if ctx and ctx.strip():
            return f"{base}\n\n=== DEPLOYED SYSTEM KNOWLEDGE BASE & DATA TOPOLOGY ===\n{ctx}"
    except Exception:
        pass
    return base

async def get_system_instruction_async() -> str:
    """Non-blocking wrapper for dynamic system instruction assembly inside async handlers."""
    return await asyncio.to_thread(get_system_instruction)


# Backwards compatibility
SYSTEM_INSTRUCTION = BASE_SYSTEM_INSTRUCTION

import asyncio
import json
import logging
import os
import time
from typing import Any, AsyncGenerator, Dict, List, Optional, Tuple, Union

from config import settings
from schemas.chat import ChatMessage, ChatResponse
from services.analytics_tools import ERP_ANALYTICS_TOOLS

logger = logging.getLogger("make_ai_service.gemini")

UPLOAD_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "uploads")


def _create_file_part(file_info: Dict[str, Any]) -> Optional[Any]:
    """Load PDF or image drawing from S3 (or local dev uploads/) into a Gemini multimodal Part."""
    from google.genai import types
    from services.s3_storage import download_bytes, extract_s3_location, is_s3_configured

    url = (file_info.get("url") or "").strip()
    name = (file_info.get("name") or "").strip()
    s3_bucket, s3_key = extract_s3_location(file_info)

    filename = name or (s3_key.split("/")[-1] if s3_key else url.split("?")[0].split("/")[-1])
    ext = os.path.splitext(filename)[1].lower()
    mime_type = file_info.get("type")
    if not mime_type:
        if ext == ".pdf":
            mime_type = "application/pdf"
        elif ext in (".png", ".jpg", ".jpeg", ".webp"):
            mime_type = f"image/{ext.replace('.', '').replace('jpg', 'jpeg')}"

    if not mime_type or ("pdf" not in mime_type and "image" not in mime_type):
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

    if data is not None and len(data) <= 20 * 1024 * 1024:
        try:
            return types.Part.from_bytes(data=data, mime_type=mime_type)
        except Exception as e:
            logger.warning(f"Could not construct Gemini Part for {filename}: {e}")
    return None


DEPRECATED_MODEL_REPLACEMENTS = {
    "gemini-2.5-flash": "gemini-3.8-flash",
    "gemini-2.5-flash-lite": "gemini-3.5-flash-lite",
    "gemini-2.0-flash": "gemini-3.8-flash",
    "gemini-2.0-flash-lite": "gemini-3.5-flash-lite",
    "gemini-2.5-pro": "gemini-4-argon",
}

FALLBACK_CHAIN = [
    settings.GEMINI_FLASH_MODEL,
    "gemini-3.1-flash-lite",
    "gemini-3.5-flash-lite",
    "gemini-3.8-flash",
    "gemini-3.6-flash",
    "gemini-3.5-flash",
    settings.GEMINI_PRO_MODEL,
]


def _build_model_candidates(target_model: str) -> List[str]:
    """Build an ordered, deduplicated list of current Gemini model candidates."""
    primary = DEPRECATED_MODEL_REPLACEMENTS.get(target_model, target_model)
    raw = [primary] + [
        DEPRECATED_MODEL_REPLACEMENTS.get(m, m)
        for m in FALLBACK_CHAIN
        if m
    ]
    return list(dict.fromkeys(raw))


def _classify_gemini_error(exc: Exception) -> Tuple[bool, bool]:
    """Classify a Gemini API error as (should_retry_same_model, should_failover_next_model)."""
    err_str = str(exc).lower()
    if any(code in err_str for code in ["503", "high demand", "unavailable", "429", "resource_exhausted", "overloaded"]):
        return True, True
    if any(code in err_str for code in ["404", "not_found", "not found", "no longer available", "deprecated"]):
        return False, True
    return False, False


class GeminiManager:
    def __init__(self):
        self._client = None
        self._loop = None

    def is_configured(self) -> bool:
        """Check if a valid Gemini API key is configured."""
        key = settings.GEMINI_API_KEY
        if not key or not key.strip():
            return False
        if key.startswith("your_") or key.startswith("your-") or "placeholder" in key.lower():
            return False
        return True

    @property
    def client(self):
        """Lazy initialization of Google GenAI Client with active event loop binding."""
        try:
            current_loop = asyncio.get_running_loop()
        except RuntimeError:
            current_loop = None

        if self._client is None or getattr(self, "_loop", None) != current_loop:
            if self.is_configured():
                try:
                    from google import genai
                    self._client = genai.Client(api_key=settings.GEMINI_API_KEY)
                    self._loop = current_loop
                    logger.info("Initialized Google GenAI client with active event loop.")
                except ImportError:
                    logger.error("google-genai package not installed. Run: pip install google-genai")
                    return None
                except Exception as e:
                    logger.error(f"Failed to initialize Gemini client: {e}")
                    return None
        return self._client

    def prepare_history_and_query(
        self,
        prompt: Optional[str] = None,
        messages: Optional[List[ChatMessage]] = None
    ) -> Tuple[List[Any], Any]:
        """
        Separate prior messages into Chat history and extract the latest user query.
        Automatically attaches 2D PDF blueprints and technical drawing images as multimodal parts.
        """
        from google.genai import types

        history = []
        query_parts: List[Any] = []
        query_text = ""

        if messages and len(messages) > 0:
            last_msg = messages[-1]
            prior_msgs = messages[:-1]

            for m in prior_msgs:
                role = "model" if m.role in ("assistant", "model") else "user"
                parts = [types.Part.from_text(text=m.content)]
                if getattr(m, "files", None):
                    for f in m.files:
                        p = _create_file_part(f)
                        if p is not None:
                            parts.append(p)
                history.append(types.Content(role=role, parts=parts))

            if prompt and prompt.strip():
                role = "model" if last_msg.role in ("assistant", "model") else "user"
                last_parts = [types.Part.from_text(text=last_msg.content)]
                if getattr(last_msg, "files", None):
                    for f in last_msg.files:
                        p = _create_file_part(f)
                        if p is not None:
                            last_parts.append(p)
                history.append(types.Content(role=role, parts=last_parts))
                query_text = prompt.strip()
            else:
                query_text = last_msg.content.strip()
                if getattr(last_msg, "files", None):
                    for f in last_msg.files:
                        p = _create_file_part(f)
                        if p is not None:
                            query_parts.append(p)
        elif prompt and prompt.strip():
            query_text = prompt.strip()

        if not query_text and not query_parts:
            raise ValueError("Either 'prompt' or 'messages' must be provided.")

        if query_text:
            query_parts.insert(0, types.Part.from_text(text=query_text))

        query = query_parts if len(query_parts) > 1 else (query_parts[0] if query_parts else query_text)
        return history, query

    async def generate_chat(
        self,
        prompt: Optional[str] = None,
        messages: Optional[List[ChatMessage]] = None,
        system_instruction: Optional[str] = None,
        model: Optional[str] = None,
        temperature: Optional[float] = 0.7
    ) -> ChatResponse:
        """
        Generate a complete non-streaming chat response using AFC (automatic function calling).
        """
        from google.genai import types

        target_model = model or settings.GEMINI_FLASH_MODEL
        history, query = await asyncio.to_thread(self.prepare_history_and_query, prompt=prompt, messages=messages)
        start_time = time.perf_counter()

        if not self.is_configured():
            latency_ms = round((time.perf_counter() - start_time) * 1000, 2)
            dev_text = (
                f"[Dev Mode: GEMINI_API_KEY is not configured in .env]\n\n"
                f"The request/response microservice architecture is working properly.\n"
                f"• Instance: {settings.INSTANCE_NAME}\n"
                f"• Target Model: {target_model}\n"
                f"• Query Received: \"{query}\"\n\n"
                f"To connect to live Google Gemini inference, configure GEMINI_API_KEY in your .env file."
            )
            return ChatResponse(
                text=dev_text,
                model=target_model,
                finish_reason="STOP_DEV_SIMULATED",
                latency_ms=latency_ms,
                instance=settings.INSTANCE_NAME
            )

        cli = self.client
        if not cli:
            raise RuntimeError("Gemini client could not be initialized.")

        default_system_prompt = system_instruction or await get_system_instruction_async()
        config = types.GenerateContentConfig(
            temperature=temperature if temperature is not None else 0.7,
            system_instruction=default_system_prompt,
            tools=ERP_ANALYTICS_TOOLS
        )

        models_to_try = _build_model_candidates(target_model)
        last_exception = None

        for m_name in models_to_try:
            for attempt in range(2):
                try:
                    chat = cli.aio.chats.create(
                        model=m_name,
                        config=config,
                        history=history
                    )
                    response = await chat.send_message(query)
                    latency_ms = round((time.perf_counter() - start_time) * 1000, 2)

                    return ChatResponse(
                        text=response.text or "",
                        model=m_name,
                        finish_reason="STOP",
                        latency_ms=latency_ms,
                        instance=settings.INSTANCE_NAME
                    )
                except Exception as e:
                    last_exception = e
                    should_retry, should_failover = _classify_gemini_error(e)
                    if should_retry and attempt == 0:
                        logger.warning(f"Transient Gemini demand spike on {m_name} (attempt 1). Retrying in 1.2s: {e}")
                        await asyncio.sleep(1.2)
                        continue
                    elif should_failover:
                        logger.warning(f"Model {m_name} unavailable ({e}). Attempting fallback model...")
                        break
                    else:
                        logger.error(f"Non-transient error in generate_chat on {m_name}: {e}")
                        raise

        logger.error(f"All Gemini model candidates exhausted. Last error: {last_exception}")
        raise last_exception

    async def generate_chat_stream(
        self,
        prompt: Optional[str] = None,
        messages: Optional[List[ChatMessage]] = None,
        system_instruction: Optional[str] = None,
        model: Optional[str] = None,
        temperature: Optional[float] = 0.7
    ) -> AsyncGenerator[str, None]:
        """
        Generate streaming chat tokens formatted as Server-Sent Events (SSE).
        Automatically invokes ERP database tools when analytical business questions are asked.
        """
        from google.genai import types

        target_model = model or settings.GEMINI_FLASH_MODEL
        history, query = await asyncio.to_thread(self.prepare_history_and_query, prompt=prompt, messages=messages)

        if not self.is_configured():
            mock_tokens = [
                f"[Dev Mode: Server-Sent Events (SSE) Stream Active]\n\n",
                f"Connected to Make AI Service ({settings.INSTANCE_NAME}).\n",
                f"Echoing input: \"{query}\"\n\n",
                "• SSE streaming transport: OK\n",
                "• Async generator pipeline: OK\n",
                "• Status: Waiting for GEMINI_API_KEY in .env to stream live Gemini tokens."
            ]
            for token in mock_tokens:
                chunk_data = {"text": token, "done": False}
                yield f"data: {json.dumps(chunk_data)}\n\n"
                await asyncio.sleep(0.08)

            yield f"data: {json.dumps({'text': '', 'done': True, 'model': 'dev-simulated'})}\n\n"
            return

        cli = self.client
        if not cli:
            err_data = {"error": "Gemini client failed to initialize", "done": True, "model": target_model}
            yield f"data: {json.dumps(err_data)}\n\n"
            return

        default_system_prompt = system_instruction or await get_system_instruction_async()
        config = types.GenerateContentConfig(
            temperature=temperature if temperature is not None else 0.7,
            system_instruction=default_system_prompt,
            tools=ERP_ANALYTICS_TOOLS
        )

        models_to_try = _build_model_candidates(target_model)
        success = False
        last_err = None

        for m_name in models_to_try:
            if success:
                break
            for attempt in range(2):
                yielded_any = False
                try:
                    chat = cli.aio.chats.create(
                        model=m_name,
                        config=config,
                        history=history
                    )

                    response_stream = await chat.send_message_stream(query)

                    async for chunk in response_stream:
                        if chunk.text:
                            yielded_any = True
                            chunk_data = {"text": chunk.text, "done": False}
                            yield f"data: {json.dumps(chunk_data)}\n\n"

                    # Final completion signal
                    yield f"data: {json.dumps({'text': '', 'done': True, 'model': m_name})}\n\n"
                    success = True
                    break

                except Exception as e:
                    last_err = e
                    if yielded_any:
                        logger.error(f"Mid-stream error on {m_name} after yielding output: {e}")
                        err_data = {"error": str(e), "done": True, "model": m_name}
                        yield f"data: {json.dumps(err_data)}\n\n"
                        return

                    should_retry, should_failover = _classify_gemini_error(e)
                    if should_retry and attempt == 0:
                        logger.warning(f"Transient streaming spike on {m_name}. Retrying in 1.2s: {e}")
                        await asyncio.sleep(1.2)
                        continue
                    elif should_failover:
                        logger.warning(f"Streaming model {m_name} unavailable ({e}). Failing over to next model candidate...")
                        break
                    else:
                        logger.error(f"Non-transient streaming error on {m_name}: {e}")
                        err_data = {"error": str(e), "done": True, "model": m_name}
                        yield f"data: {json.dumps(err_data)}\n\n"
                        return

        if not success:
            logger.error(f"All streaming Gemini models failed. Last error: {last_err}")
            err_data = {"error": f"AI service temporarily unavailable due to upstream demand: {str(last_err)}", "done": True}
            yield f"data: {json.dumps(err_data)}\n\n"


gemini_manager = GeminiManager()
