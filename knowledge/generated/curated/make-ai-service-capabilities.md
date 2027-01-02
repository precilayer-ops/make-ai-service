# `make-ai-service` (Precibot) — Complete Capabilities Reference

> **Service:** `make-ai-service` (FastAPI, Python) | **UI Brand:** `Precibot` (`AiChatAssistant.jsx`)  
> **LLM Backend:** AWS Bedrock (`ap-south-1` — `apac.amazon.nova-lite-v1:0` fast tier, `apac.amazon.nova-pro-v1:0` engineering tier) via `core/llm_router.py`  
> **DB Policy:** Strictly **100% Read-Only** (`ReadOnlyDatabaseProxy`: `find`, `find_one`, `aggregate`, `count_documents` only) across MAKE, SC, and MES; Read-Write isolated to `AI_CHAT_MONGO_URI`.

---

## 1. 3D CAD Quoting, Geometry & DFM Analysis
* **Tool:** `estimate_cad_part_cost` (`services/cad_estimator.py`)
* **4-Tier Geometry Resolution:**
  1. `quotes.partsData` (existing ERP quote line items)
  2. `staging_part_datas` (cached Quaoar B-Rep JSON, with separator-flexible `-`/`_`/space matching and newest-first sort)
  3. Live Quaoar CAD Microservice (`QUAOAR_URL` `/api/v1/process` + `/api/v1/check-status/:jobId`, `150.0s` timeout)
  4. Fallback raw STEP Cartesian bounds (`_parse_step_content` — triggers explicit `⚠️ Low Dimension Confidence` advisory in `dfm_notes`)
* **Live ERP Rate Lookups:** Multi-token matching against `cnc_materials`, `cnc_machines` + `cnc_material_machine_mrrs`, `cnc_surface_finishes`, and `cnc_tolerances`, with quantity breaks (`1 / 10 / 50 / 100` pcs) and organization currency (`INR ₹` / `USD $`).
* **DFM Checks:** Machine envelope & weight limits, thin-wall `< 1.2 mm` chatter warning, inaccessible faces (4/5-axis advisory), high aspect ratio (`> 6:1`), and engineering review gates.
* **`AI Estimate` Mode (`ai_estimate: true`):** User-controlled **`AI Estimate: OFF / ON`** toggle in `Precibot` (`schemas/conversation.py`, `api/v1/conversations.py`) routing to `engineering` tier for first-principles AI cycle-time & cost estimation when rigid formulas fail.

## 2. 2D PDF Blueprint & Image Understanding
* **Multimodal Bedrock Converse (`core/llm_router.py`):** Reads uploaded `.pdf`, `.png`, `.jpg`, `.jpeg`, `.webp` attachments from S3 (`services/s3_storage.py`, 15-min presigned URLs, 20 MB limit for docs/images, 50 MB for `.step`/`.stp`) to extract GD&T callouts, tolerances, thread specs, surface finish notes, and DFM risks.

## 3. MAKE (ERP) Analytics & Overdue Sales Orders
* **`get_customer_order_rankings(year, top_n, sort_by)`** (`services/analytics_tools.py`):
  * Ranks top customers by order count, total spend, and AOV (sales orders not refunded or cancelled).
* **Overdue sales orders**: orders past their customer expected delivery date (CEDD), from `get_erp_dashboard_summary` (`services/erp_dashboard.py`), by the rules of the ERP admin Dashboard's CEDD Tracker but for orders created in any year (the Dashboard shows one year at a time).
* **Overdue invoices**: `get_customer_invoice_status_summary` gives outstanding invoices (Sent unpaid, plus Approved and Shipment notified not yet paid) and the overdue ones among them (due date passed).
* **`get_sales_analytics`**: Monthly/annual sales and invoiced turnover breakdowns.
* **`get_rfq_quote_summary`**: RFQ volume, quote conversions, and win/loss rates.
* **`get_manufacturing_master_data`**: Live lookup of supported alloys, material grades, densities, finishes, machines, and quality certs.

## 4. Supply Chain (SC) Analytics & Delay Radar
* **`get_purchase_order_summary`**: PO status breakdown, total PO spend, and supplier order counts.
* **`get_supplier_scorecard_and_delay_radar`** (`services/cross_db_tools.py`): Joins SC `suppliercompanies`, `purchaseorders`, `bills`, and `poissues` to rank vendors by PO volume/spend and surface `overdue_open` and `shipped_late` POs.

## 5. MES Shop-Floor, Quality & Inventory (`services/mes_tools.py`)
* **`get_mes_production_and_wip_summary`**: Live WIP projects (`pl_projects`), operation progress, operator timelogs (`timelogs`), and machine downtime (`downtimelogs`).
* **`get_mes_quality_and_ncr_insights`**: Non-Conformance Reports (`pl_ncrs`), CAPAs (`pl_capas`), and quality inspections (`qualityinspections`).
* **`get_mes_resources_and_inventory`**: CNC machine list/status (`pl_machines`), preventive maintenance, raw material stock (`pl_raw_materials`), and tool crib assemblies (`pl_tool_assemblies`).

## 6. Cross-DB Variance & CAM Setup Advisor (MAKE + SC + MES)
* **`get_quoted_vs_actual_variance`** (`services/cross_db_tools.py`): Joins MES `pl_projects` + `timelogs` (`totalHours`) against MAKE `master_part_data_cncs` quoted cycle times to flag hour overruns and scrap %.
* **`get_cam_setup_and_tooling_advice`** (`services/cam_advisor.py`): Combines `staging_part_datas` hole/bore/DFM features, `lookup_material` + `lookup_machine_and_mrr`, and MES `pl_machines` + `pl_tool_assemblies` for travel-envelope fit, thin-wall/L-D reach warnings, and crib tool matching.
* **`query_database_records(collection, ..., database='make'|'sc'|'mes')`** (`services/analytics_tools.py`): Safe read-only record lookup across all 3 DBs (`sessions` blocked, user credentials scrubbed).

## 7. Knowledge Base, Codebase & PM2 Log Inspection (`core/knowledge_base.py`, `services/codebase_tools.py`)
* **`get_knowledge_reference`**: Indexed lookup over `make-ai-service/knowledge/*.md` (+ `pipl/` and `ndcs/` instance overrides) covering SLAs, quoting/margin rules, data dictionary, and manufacturing standards.
* **`search_codebase(query, repo, limit)`**: Strictly allowlisted read-only search (`.js`, `.jsx`, `.ts`, `.tsx`, `.py`, `.md` only) across deployed app repositories, hard-blocking `.env*`, `node_modules`, `.git`, `*.pem`, `*.key`, and `*secret*` files with automatic secret redaction.
* **`read_pm2_logs(process_name, log_type, lines, filter_query)`**: Tail-only (max 100 lines) read-only inspection of `/home/ubuntu/.pm2/logs/*.log` with automatic redaction of MongoDB URIs, AWS keys, Bearer/JWT tokens, and passwords.

## 8. Chat UX, Security & Admin Token Analytics
* **Frontend Widget (`AiChatAssistant.jsx` / `.css`):** Drag-and-drop + file-picker upload, SSE real-time streaming (with pre-tool narration suppressed in `core/llm_router.py`), Stop Generating, Expand/Restore viewport-clamped sizing, Chat History sidebar, CSV/Markdown copy, contextual prompts, and `AI Estimate` toggle.
* **Auth & Security (`api/deps.py`, `server.py`, `core/db.py`):** `HS256` JWT validation, admin enforcement, BOLA/IDOR isolation, CORS allowlist, fail-closed production startup, and `ReadOnlyDatabaseProxy` write/DDL/`.command()` blocking.
* **Per-User Token & Cost Reporting (`services/audit_logger.py`, `api/v1/metrics.py`, `AiUsageMetricsPanel.jsx`):**
  * Captures `input_tokens`, `output_tokens`, `total_tokens`, `tool_calls_count`, `estimated_cost_usd`, and `latency_ms` per `user_email` and `model` in `ai_db["audit_logs"]`.
  * Admin endpoint `GET /api/v1/ai/metrics/usage?days=7|30|90` surfaced in **Organization Setup -> AI Usage & Metrics**.
