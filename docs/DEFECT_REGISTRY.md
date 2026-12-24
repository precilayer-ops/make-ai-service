# Make AI Service: Production Defect Registry & Technical Debt Backlog

> **Status:** Active Tracking Document — Waves 1–5 Completed & Verified  
> **Origin:** Exhaustive Line-by-Line Codebase Audit (November 2026)  
> **Target:** Enterprise-Grade Production MVP for PIPL & NDCS

---

## 1. Defect Master Tracker by Waves

| ID | File / Subsystem | Issue Description | Severity | Status |
| :--- | :--- | :--- | :---: | :---: |
| **SEC-01** | `api/v1/conversations.py` | BOLA/IDOR: `get_conversation` missing auth; `rename`, `delete`, and `list/create ?user_id=` overrides not strictly scoped. | Critical (P0) | **DONE (Verified)** |
| **SEC-02** | `api/v1/chat.py` | Zero authentication on `/chat` and `/chat/stream`; open public `/stream/test`; unprotected `/knowledge` routes. The `/chat` endpoints were later removed (PLSW-139). | Critical (P0) | **DONE (Verified)** |
| **SEC-03** | `services/analytics_tools.py` | Potential credential leakage (`password`, `salt`, `resetPasswordToken`) in `query_database_records`. | Critical (P0) | **DONE (Verified)** |
| **SEC-04** | `server.py` | CORS wildcard `allow_origins=["*"]` with `allow_credentials=True`. | Critical (P0) | **DONE (Verified)** |
| **SEC-05** | `api/deps.py`, `config.py` | Unverified JWT HMAC signature, missing role default elevation, hardcoded `GEMINI_API_KEY` default, `exp` validation. | Critical (P0) | **DONE (Verified)** |
| **SEC-06** | `AiChatAssistant.jsx` | Rendered `marked.parse(...)` HTML passed into `dangerouslySetInnerHTML` without `DOMPurify` XSS sanitization. | High (P1) | **DONE (Verified)** |
| **DEV-01** | `dev_reloader.py`, `run.js`, `server.py` | `uvicorn --reload` sent console-wide `CTRL_C_EVENT` on Windows, crashing `run.js` and sibling dev servers and leaving orphans on port 4006. | High (P1) | **DONE (Verified)** |
| **PERF-01**| `services/analytics_tools.py`, `services/cad_estimator.py` | In-memory full collection scans replaced with MongoDB `$group` / `$facet` / `$elemMatch` pipelines and 60s currency cache. | Critical (P0) | **DONE (Verified)** |
| **PERF-02**| `core/db.py` | Added startup compound indexes on `conversations` & `messages` and centralized synchronous `ReadOnlyDatabaseProxy`. | High (P1) | **DONE (Verified)** |
| **PERF-03**| `api/v1/conversations.py` | Disabled split-brain `_mem_conversations` fallback in non-development (returns HTTP `503`); batched `list_conversations` counts. | Medium (P2) | **DONE (Verified)** |
| **S3-01**  | `services/s3_storage.py`, `api/v1/conversations.py` | Migrated `/upload` to AWS S3 (`boto3`, 15-min presigned URLs), bounded reads with 50MB CAD / 20MB PDF/image limits & extension allowlist. | High (P1) | **DONE (Verified)** |
| **S3-02**  | `services/cad_estimator.py`, `core/gemini_client.py` | Added S3 fetch for STEP models & PDF/image vision attachments plus explicit `volume_calculation_method` / `wall_thickness_method` flags. | High (P1) | **DONE (Verified)** |
| **CTX-01** | `api/v1/conversations.py` | Bounded Gemini chat history context to latest 12 messages (`CONTEXT_WINDOW_SIZE = 12`). | High (P1) | **DONE (Verified)** |
| **FE-01**  | `AiChatAssistant.jsx` | Added `sseBuffer` across TCP chunks and EOF tail flush to prevent split JSON token drops. | High (P1) | **DONE (Verified)** |
| **FE-02**  | `AiChatAssistant.jsx` | Guarded auto-scroll to within `100px` of bottom using instant scroll during streaming. | Medium (P2) | **DONE (Verified)** |
| **FE-03**  | `AiChatAssistant.jsx` | Added `AbortController` and "Stop Generating" button to cancel active streams cleanly. | Medium (P2) | **DONE (Verified)** |
| **SCH-01** | `knowledge/data_dictionary.md` | Reconciled real Atlas schema (`quotes.partsData`, `staging_part_datas`, `organizationsetups`, `cnc_materials`). | High (P1) | **DONE (Verified)** |
| **TEST-01**| `tests/` | Added regression suite: `test_auth_and_security.py`, `test_golden_parts.py`, `test_analytics_aggregations.py`. | High (P1) | **DONE (Verified)** |

---

## 2. Production Operational Notes

* **JWT Key Strength:** Local backend `.env` uses a 21-byte (PIPL) / 24-byte (NDCS) `JWT_KEY` (`InsecureKeyLengthWarning`). Before production deployment, rotate `JWT_KEY` on both Node backends and `make-ai-service` to a cryptographically random secret of $\ge 32$ bytes.
* **Legacy Non-Expiring Admin Tokens:** `8xp_ndcs_make_backend/controllers/admin/index.js` signs admin login tokens without an `exp` claim. Cryptographic `HS256` signature verification is strictly enforced; consider adding token TTLs on the backend auth controller in a future auth hardening sprint.
* **Non-Blocking Gemini Sync Tools:** `get_org_currency()` / `prepare_history_and_query()` are offloaded via `asyncio.to_thread` on async boundaries, and analytical queries now aggregate server-side in MongoDB; long-term, migrating `ERP_ANALYTICS_TOOLS` to pure Motor async or dedicated threadpool executors will further improve high-concurrency throughput.
