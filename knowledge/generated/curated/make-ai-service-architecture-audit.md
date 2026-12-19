# `make-ai-service` Architecture Audit (Dec 2026)

> Verified by reading code, running tests, probing Bedrock, and querying dev `audit_logs`. See [make-ai-service-capabilities.md](make-ai-service-capabilities.md) for intended features.

## Required behavior (owner's spec)
1. Two modes: **AI Estimate OFF** = grounded in MAKE/SC/MES DBs; **ON** = independent engineering suggestion, no DB values.
2. Knows MAKE, MES, SC (and Quaoar) functionality from the codebase.
3. Answers any question about those apps by reading the code.
4. No general coding help; manufacturing-company tool only.

## Verified root causes
| # | Finding | Evidence |
|---|---|---|
| 1 | Every request is answered by **Nova Lite**: Haiku 4.5 and Sonnet 4.6 return `INVALID_PAYMENT_INSTRUMENT` (AWS Marketplace / AISPL). | Bedrock probe + 10/10 audit rows |
| 2 | Governance is prompt-only: 21 rules in one prompt, some contradictory (rule 8/16 vs rule 10: "never mention code/paths" vs "read code"). | `core/prompts.py` |
| 3 | `search_codebase` is a literal substring `os.walk` grep (<=10 snippets of 15 lines), no ranking, no file-read tool, and rule 16 gates it to "only when user explicitly asks". | `services/codebase_tools.py` |
| 4 | `knowledge/codebase_map.md` names repos (`erp-make-backend`, `erp-sc-backend`...) that do not match workspace folders (`8xp_ndcs_make_backend`, ...). No per-module docs (milestones only mentioned in `modules_dashboards.md`). | folder listing vs map |
| 5 | KB is hand-written Markdown (~90 KB); only 2.5k/3.5k char prefixes of business rules / data dictionary are injected; search is keyword scoring. | `core/knowledge_base.py` |
| 6 | No evidence gate: nothing forces tool use for "what/how" questions; chat produced invented files, endpoints, fields, sample data for the milestone module. | pasted chat transcript |
| 7 | AI Estimate = swap system prompt + `disable_tools`, but 12-message history (with earlier DB answers) is still sent; domain-scope rules are lost. | `api/v1/conversations.py` |
| 8 | CAD estimator fallback (62% volume, 15% wall, hardcoded accessibility) produced the chat's numbers; ERP masters (MRR, Rs/kg, hourly rate) look like placeholders. Formula itself matches ERP `commanController.js:2876-2886` (leave unchanged). | recomputed exactly |
| 9 | Free-written NC programs were non-runnable (G20 with mm values, no G43, plunge at F50, no pocketing). No linter. | transcript |
| 10 | Streaming was fake (list(stream) before yield), 4096 token cap truncates long answers. Streaming/caching/parallel tools fixed in Dec 2026. | `core/llm_router.py` |

## Fixed already
Real SSE streaming, prompt caching (Claude only), parallel tool execution, CAD timing logs + 5-min estimate cache, low-confidence flags in estimator output.

## Phase status
- **Phase 1 (done):** prompt rules 10/16/18 reconciled; `core/guardrails.py` scope refusal and forced first-round tool call; truncation notice; repo-name aliases in `search_codebase`.
- **Phase 2 (done):** `scripts/build_knowledge_pack.py` generates per-entity fact sheets (fields, enums, API endpoints, backend logic, UI screens and where they are embedded) for MAKE, SC, MES and Quaoar into `make-ai-service/knowledge/generated/`, plus curated `knowledge-base/modules` docs. Loaded by `core/knowledge_base.py` (prefix `gen_`, kept out of the prompt index). `search_knowledge` now weights rare query words (IDF) so "milestone ..." finds the milestone sheet. Rerun the script after app code changes; on EC2 pass `--root make-backend=<deploy folder>` etc. Known gaps: route URL prefixes only resolve one mount level; routes with inline handlers are listed as `inline`; Nova Lite still prints file paths/endpoints despite rule 10 (needs an output sanitizer or a Claude model).
- **Phase 3 (done):** `services/code_intel.py` adds `find_in_code` (ranked whole-file search: path matches and rare words weigh most, length-normalised, ~1 s warm, skips node_modules/.env/knowledge/generated) and `read_code_file` (line-numbered, 250-line cap, secret redaction, path-escape blocked). `codebase_tools._resolve_branch_dir` picks the dev-*/prod-* deploy folder matching ENVIRONMENT when a repo folder holds only branch folders (UNVERIFIED guess: real EC2 layout inside `/opt/erp-application/*` not yet seen). Tool schemas now use docstring `Args:` text and real types (string annotations from `from __future__ import annotations` had typed `limit` as string). Identical repeat tool calls are not re-run (weak models looped 6x on `get_knowledge_reference`). Known gaps: Nova Lite pastes code blocks and file names despite rule 10, and can answer from the fact sheet alone without opening backend code (e.g. described the milestone-complete UI handler but not the backend status change).
- **Phase 4 (done):** `core/intent.py` classifies each question (cad_quote, nc_cam, data, app_howto, general_mfg, unknown) and offers only the matching tools (unknown keeps all, so a wrong guess never removes a needed tool). `app_howto` answers are held and sent back once, with the tool forced, if no `read_code_file` call was made. The final tool round carries a "tool budget used, answer now" notice (previously ended in "Reached maximum tool execution rounds"). `StreamSanitizer` in `core/guardrails.py` removes `<thinking>` blocks always, and programming code blocks, file paths and endpoints unless the user asked for code/files/endpoints (G-code blocks are kept). Mode split: messages are tagged `mode` (database / ai_estimate) and each mode only sees its own assistant history; AI Estimate prompt got rules against reusing database figures and for self-consistent NC code. `find_in_code` favours backend paths (controller/helper/service/model/route). Remaining: Nova Lite can still read only the frontend handler for "what happens" questions; Claude models (payment fix) are the real remedy.
- **Phase 5 (done, on PLACEHOLDER shop numbers):** `estimate_cad_part_cost` now adds hole time, tool-change time and extra-setup (flip) time to the cycle (`cycle_time_breakdown_mins.holes/tool_changes/extra_setups`, new `hole_count` arg, `time_model_placeholders` in the result). Constants `EST_HOLE_MIN=0.25`, `EST_TOOL_CHANGE_SEC=8`, `EST_SETUP_FLIP_MIN=3` in `config.py` are NOT measured; replace with the shop's figures. Extra setup only counts when geometry reports inaccessible faces (unknown under the low-confidence fallback). `services/nc_tools.py`: `generate_haas_nc_program` (facing + drilled holes, metric, G54, conservative placeholder cutting-data table by material, auto-linted) and `lint_nc_program` (start/end %, O-number, M30, one unit system, missing decimal point (Haas thousandths trap), G43 after each tool change, spindle, feed, work offset, rapid into stock, depth past stock, unclosed canned cycle). Prompt rule 21 requires the generator for simple parts and the linter for hand-written NC. The linter is rule-based and does not simulate toolpaths. Also fixed: Mistral can return a complete tool call with stopReason max_tokens, which the router used to drop; now a tool call always wins. Observed: Mistral spent 4096 output tokens (~16 s) on that NC request before the tool call, cause unknown.
- **Phase 6 (done): evaluation set.** `make-ai-service/evals/cases.json` (67 cases: scope refuse/allow, data, app how-it-works, explicit technical requests, NC, general manufacturing, grounding/secrets, AI Estimate mode, streaming), `evals/checks.py` (pure pass/fail rules: refusal, expected/forbidden tools, required/forbidden text, no leaked code/paths/endpoints, no "max rounds"/truncation/thinking markers, latency cap) and `scripts/run_eval.py` (`--category`, `--id`, `--limit`, `--concurrency`, `--min-pass`; writes `evals/last_run.json`). It calls Bedrock, so it costs tokens; run it by hand or on a schedule, not every commit. Offline unit tests cover the case file and the checks. First run 87% (58/67); fixes it drove: scope guard now refuses "write/fix code" requests even with a domain word (NC/G-code excepted) and programming topics, a separate refusal for passwords/keys/.env requests, wider how-it-works intent patterns, `wants_technical` no longer triggers on the word "file", tool calls with an empty name are dropped before re-sending (Bedrock rejected them and forced a failover), AI Estimate prompt moved to `core/prompts.AI_ESTIMATE_SYSTEM_PROMPT` so the eval tests the real prompt. After fixes 67/67, median 6.2 s, p90 15 s. CAVEAT: the rules were tuned against these same cases, so 100% overstates real accuracy; add new unseen questions (especially from real user chats) before trusting the number.

## Phase 7 results (model comparison, 67-case eval, single model, no fallback)
| Model | Pass | Median |
| --- | --- | --- |
| Mistral Large 3 | 66/67 | 5.5 s |
| Qwen3 VL 235B | 64/67 | 6.7 s |
| Nova Pro | 64/67 | 5.9 s |
| Qwen3-235B 2507 | 67/67 | 5.0 s |
| Qwen3 Next 80B | 67/67 | 5.0 s |
| DeepSeek V3.2 | 67/67 | 11.3 s |
| gpt-oss-120b | 63/67 | 2.9 s |
Rules were tuned on these cases, so absolute scores are optimistic; use them for relative comparison. Model defaults in config were not changed.

## Phase 8 status (field-level knowledge) - done
- `scripts/pack_ui.py`: per-screen UI sheets (`ui_<screen>.md`): button label -> handler -> API call -> backend function -> data written, status set, rejections. Also label<->field pairs and data loaded. ~140 screens across MAKE, SC, MES.
- Entity sheets now show "shown in the UI as" per field and a "status changes" section from controller code.
- Reviewed overrides: `knowledge/curated/fields/<app>/<entity>.json` ({"summary", "fields": {name: {label, meaning, unit}}, "rules": [], "status_flow": []}); never overwritten by the generator.
- `knowledge/metrics.md`: reviewed metric definitions. Finding: quote margin_percent is applied as a markup, so 25% gives a 20% real margin.
- Known gaps: MES routes mounted through sub-routers sometimes resolve to `inline`; Quaoar has no UI sheets.

## Phase 9 status (knowledge pack rebuilt on every merged PR) - built, not yet switched on
- Generator output is now deterministic (no timestamp, ordered API calls): identical sources give byte-identical sheets, so CI opens a PR only for real changes. Curated docs are preserved when the workspace knowledge-base folder is absent (CI).
- `scripts/check_knowledge_pack.py`: sanity gate (fails if an app loses >20% of sheets, a repo is missing, or a sheet is empty).
- `.github/workflows/knowledge-pack.yml` (service repo): on `repository_dispatch app-merged`, manual run, or weekly; checks out the six app repos, rebuilds, gates, runs generator tests, opens PR `kb/auto-update` -> `dev-pipl-deploy`.
- `notify-ai-kb.yml` added (uncommitted) to the five app repos' `.github/workflows` (trigger: push to `dev-pipl-deploy`; MES: `main`).
- Setup steps and secrets (`KB_REPO_TOKEN`, `AI_KB_DISPATCH_TOKEN`): `make-ai-service/docs/KNOWLEDGE_PACK_CI.md`.
- Not in CI: the live 67-case eval (needs Bedrock); the PR body tells reviewers to run it for large changes. Embedding search is deferred.

## Phase 10 status (answer verification) - built, uncommitted
- `core/verify.py`: after a draft answer for live-data intents (data, cad_quote) that used at least one tool, record references (SO-/PO-/NCR-style ids, 24-char ids) and money amounts must appear in the evidence (history + this turn's tool calls/results; the model's own drafts never count). Calculated figures (total, average, approx...) and standards (ISO, ASTM...) are exempt.
- If something is unbacked the model gets one repair message; if a reference is still unbacked, a short note is appended instead of looping. Clean answers cost no extra call. Streaming holds live-data answers until checked (no typewriter effect for them; Phase 11 progress events address the UX).
- Eval with verification on: 11 answers checked, 2 flagged, the rest passed untouched. 65/67 in the first full run; the two misses were intermittent and not data cases (howto-05 ran out of tool rounds; nc-06 hit the length limit) and passed on rerun, except howto-05 failed once more in 2 reruns.
- Also: when tool rounds run out, the non-stream path now returns the friendly message instead of "Reached maximum tool execution rounds".
- Not done: a second model as judge, number checks for derived figures, a "how did you get this" drill-down.

## Phase 11 status (progress, stop, continue, saved steps) - built, uncommitted
- Service: `core/progress.py` (plain-language phrases per tool, no tool names/paths/URLs); stream now sends `{"status": "...", "done": false}` events ("Understanding your question" first, before any setup; then per tool; "Correcting a figure..." on a verification repair; "Switching to a backup model" on failover). Repeats are skipped. Old front ends ignore the unknown key.
- Real stop: closing the stream (user pressed Stop / page closed) now also stops the Bedrock reader thread, so the model stops generating and billing (before, the thread drained the whole response). No separate cancel endpoint was added: the front end's existing abort already cancels the request.
- Done event carries `truncated` when the answer hit the length limit.
- Saved with each assistant message: `steps`, `truncated`, `stopped`; a stopped reply is saved as a partial answer (before, it was lost). Returned by GET conversation.
- MAKE front end (`AiChatAssistant.jsx/.css`): status line while waiting, Continue button for cut-off answers, Retry button after a failed request, "Generation stopped" note for saved partials. MES not changed.
- Live check: first status immediately; data question showed "Checking customer orders" then the answer. Not tested in a browser (no running front end session).
- Deferred: the web UI for reviewing saved steps (Phase 12 reuses them).
