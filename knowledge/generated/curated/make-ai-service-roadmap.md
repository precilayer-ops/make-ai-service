# make-ai-service roadmap: from "grounded chatbot" to a manufacturing agent

Status when written: Phases 1-6 of the rebuild are done (scope guard, generated knowledge pack, code search + file reading, intent routing, sanitizer, mode split, NC tools, 67-case eval). See `make-ai-service-architecture-audit.md`.

Target: answers about every screen, field and button of MAKE, SC, MES and Quaoar that are accurate, domain-worded (no URLs or APIs unless asked), backed by live database values when the question needs data, with visible progress for long answers, and a knowledge base that updates on every merged PR.

## Phase 7 - Reliability and model choice (small, do first)
- Read the new "Bedrock profile failed (ClassName: ...)" log lines from prod for a week; fix the real cause of Mistral failovers.
- Decide the main model by evidence: run `scripts/run_eval.py` with each candidate (Mistral Large 3, Qwen3-VL, Claude Sonnet/Haiku once the AWS payment is fixed) and compare pass rate, latency, cost. Keep one primary plus fallbacks.
- Add Mistral/Qwen prices to `services/audit_logger.py` so cost reports are true.
- Timeouts and retry with backoff for throttling; log which round/tool consumed the time.

## Phase 8 - Field-level knowledge ("what does each field and button mean")
Today the pack knows entities, fields, enums, routes and which screens embed them. Missing: meaning.
1. UI map per screen: page -> components -> button labels -> handler -> API call -> controller function -> model write. Extracted from the frontends (JSX text nodes, onClick handlers, api modules).
2. Field dictionary: for each field, a business definition, unit, who edits it, where it is shown, and derived rules (e.g. "overdue = dueDate < today and not shipped"). Draft with the model from the code, then a human owner reviews and commits `knowledge/curated/fields/*.yaml`; curated text always overrides generated text.
3. Status-flow sheets: every enum with allowed transitions and who triggers them, taken from controller code.
4. Metric catalog: one definition per KPI (overdue orders, on-time delivery, WIP, win rate, margin) used by the data tools, so the same question always gives the same number.

## Phase 9 - Knowledge base rebuilt on every merged PR
- Each app repo gets a small GitHub Action on merge to the deploy branches: run `scripts/build_knowledge_pack.py` against that repo, publish the sheets to S3 (or open an automated PR into make-ai-service), include a short "what changed" summary.
- make-ai-service reloads the pack without a restart (version file + reload endpoint) and records the pack version in every answer's log.
- The eval set runs automatically after a pack update and posts the pass rate; a drop blocks the update.
- Retrieval upgrade: add embeddings (Bedrock Titan or Cohere) alongside the current keyword scoring so questions worded differently from the code still find the right sheet.

## Phase 10 - Agent loop with self-checking
Replace "model calls tools until it stops" with explicit stages:
1. Plan: classify the question, list what must be fetched (knowledge sheet, code, live data).
2. Gather: run tools in parallel (already supported); the data tools are built on the metric catalog and field dictionary, not free-form queries.
3. Draft the answer.
4. Verify: a second, cheap pass checks every number, name, status and date in the draft against the tool outputs; unsupported claims are removed or marked "could not verify". Retry once if checks fail.
5. Answer in business wording, with a short "based on live data as of <time>" and the filters used.
Also: refuse to quote CAD cost from the low-confidence fallback without saying so (already flagged); require Quaoar geometry for firm quotes.

## Phase 11 - Progress and long answers in the UI
- Server sends typed events over the existing SSE stream: `status` ("Reading sales orders...", "Checking how milestones complete..."), `tool_start`/`tool_end` with friendly names, `partial` text, `final`. Needs matching changes in the MAKE and MES front ends (they are not part of this repo).
- Stop button, retry button, and "continue" for cut-off answers.
- Long reports (many orders, multi-part estimates) are built in sections and streamed.

## Phase 12 - Feedback and monitoring
- Thumbs up/down with a reason on every answer; a down-vote stores question, answer, tools used, pack version.
- A weekly review turns the worst down-votes into new eval cases (this is how the eval set stops overfitting to our own examples).
- Dashboard: pass rate, latency by round, tool errors, cost per model, refusals, most-asked unanswered topics.

## Phase 13 - Estimate accuracy
- Replace placeholder constants (`EST_*`, NC cutting data) with measured shop numbers.
- Calibrate against history: the quoted-vs-actual tool already exists; use it to adjust MRR, hole time and setup time per material and machine, and report the confidence band.
- Feature recognition (holes, pockets, threads) from Quaoar so hole count is not typed by the user.

## Cross-cutting
- Per-user data scope: the service reads all three databases read-only; add role-based filtering so a user only sees what their ERP role allows.
- Keep AI Estimate mode strictly separate (done at history level) and test it in the eval set.
- Never put secrets, URLs or API routes in business answers (done by sanitizer; keep the evals).

## Suggested order
7 -> 8 (UI map + metric catalog first) -> 9 -> 10 -> 11 -> 12, with 13 running alongside as soon as real shop numbers exist.
