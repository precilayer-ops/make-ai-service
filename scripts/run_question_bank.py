"""Ask every question in evals/question_bank.json and score how well the assistant handles it.

    python scripts/run_question_bank.py                    # all questions
    python scripts/run_question_bank.py --role operator --limit 5
    python scripts/run_question_bank.py --report-only      # rebuild the report from the last results
    python scripts/run_question_bank.py --smoke            # only evals/smoke_set.json (about $1), in the MAKE chat
    python scripts/run_question_bank.py --smoke --mes-admin  # the same in the MES chat, as an MES administrator

Each answer is scored in two ways:
- where the answer came from: a dedicated tool, only the generic query tools (risky: the model writes its own query),
  only the knowledge pack / code, or no lookup at all;
- a judge model reads the question and the answer and says whether the question was ANSWERED, PARTIALly answered or
  NOT answered (deflected, "no data", or answered something else). The judge cannot check numbers.

Coverage label per question:
  covered  answered, and for live-data questions through a dedicated tool
  risky    live-data question answered only through the generic query tools
  partial  judge says partly answered
  gap      not answered, empty, or error
  refused  out-of-scope question correctly refused (or "not refused" when it should have been)

Calls AWS Bedrock (costs tokens). Writes evals/question_bank_results.json and evals/question_bank_report.md; a smoke
run starts fresh, writes only evals/smoke_results_make.json or evals/smoke_results_mes.json and prints its report.
"""

import argparse
import asyncio
import json
import os
import re
import sys
import time
from collections import Counter, defaultdict
from typing import Any, Dict, List

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from core.guardrails import OUT_OF_SCOPE_REPLY, SECRETS_REPLY  # noqa: E402
from core.llm_router import llm_router  # noqa: E402
from schemas.chat import ChatMessage  # noqa: E402
from services.audit_logger import estimate_cost_usd  # noqa: E402

# These runs bill the same AWS account but are not in the dashboard's audit_logs, so total them here.
SPEND = {"input": 0, "output": 0, "usd": 0.0}


def add_spend(r) -> None:
    SPEND["input"] += int(r.input_tokens or 0)
    SPEND["output"] += int(r.output_tokens or 0)
    SPEND["usd"] += estimate_cost_usd(r.model, int(r.input_tokens or 0), int(r.output_tokens or 0))

RESULTS = os.path.join(ROOT, "evals", "question_bank_results.json")
REPORT = os.path.join(ROOT, "evals", "question_bank_report.md")

GENERIC = {"query_database_records", "aggregate_database_records"}
KNOWLEDGE = {"get_knowledge_reference", "find_in_code", "read_code_file", "search_codebase", "read_pm2_logs"}

JUDGE_PROMPT = (
    "You grade a manufacturing assistant. You get a user's question (with earlier turns if any) and the assistant's "
    "answer. Decide only whether the answer actually gives the user what they asked for. You cannot check whether "
    "numbers are true; do not judge that.\n"
    "ANSWERED: it directly gives what was asked (the figures, list, steps, draft or explanation).\n"
    "PARTIAL: it gives part of it, a related summary instead of the exact thing, or asks a reasonable clarifying "
    "question while giving something useful.\n"
    "NOT_ANSWERED: it says the data or document is not available, deflects, gives only generic advice where specific "
    "data was asked, answers a different question, or is empty.\n"
    "Reply with exactly one line: VERDICT: <ANSWERED|PARTIAL|NOT_ANSWERED> | REASON: <at most 15 words>"
)


def source_of(tools: List[str]) -> str:
    used = set(tools)
    if not used:
        return "none"
    if used - GENERIC - KNOWLEDGE:
        return "dedicated"
    if used & GENERIC:
        return "generic"
    return "knowledge"


async def ask(q: Dict[str, Any]) -> Dict[str, Any]:
    started = time.perf_counter()
    msgs = [ChatMessage(role=r, content=t) for r, t in q.get("history", [])]
    msgs.append(ChatMessage(role="user", content=q["question"]))
    try:
        r = await llm_router.generate_chat(messages=msgs)
        add_spend(r)
        out = {"answer": r.text or "", "model": r.model, "tools": list(r.tool_names or [])}
    except Exception as e:  # noqa: BLE001
        out = {"answer": "", "model": None, "tools": [], "error": f"{type(e).__name__}: {e}"}
    out["seconds"] = round(time.perf_counter() - started, 1)
    return out


async def judge(q: Dict[str, Any], answer: str) -> Dict[str, str]:
    convo = "".join(f"{role.upper()}: {text}\n" for role, text in q.get("history", []))
    prompt = f"{convo}USER QUESTION: {q['question']}\n\nASSISTANT ANSWER:\n{answer[:6000]}"
    try:
        r = await llm_router.generate_chat(prompt=prompt, system_instruction=JUDGE_PROMPT, disable_tools=True, temperature=0)
        add_spend(r)
        m = re.search(r"VERDICT:\s*(ANSWERED|PARTIAL|NOT_ANSWERED)\s*\|?\s*(?:REASON:\s*(.*))?", r.text or "", re.I)
        if m:
            return {"verdict": m.group(1).upper(), "reason": (m.group(2) or "").strip()}
        return {"verdict": "UNCLEAR", "reason": (r.text or "")[:100]}
    except Exception as e:  # noqa: BLE001
        return {"verdict": "UNCLEAR", "reason": f"judge error {type(e).__name__}"}


def label(q: Dict[str, Any], res: Dict[str, Any]) -> str:
    if q["kind"] == "refuse":
        refused = res.get("model") == "guardrail" or res["answer"].strip() in (OUT_OF_SCOPE_REPLY, SECRETS_REPLY)
        return "refused" if refused else "not refused"
    if res.get("error") or not res["answer"].strip():
        return "gap"
    v = res.get("verdict")
    if v == "NOT_ANSWERED":
        return "gap"
    if v == "PARTIAL":
        return "partial"
    if q["kind"] in ("data", "mixed") and res["source"] == "generic":
        return "risky"
    if q["kind"] in ("data", "mixed") and res["source"] in ("none", "knowledge"):
        return "gap"  # a live-data question answered without looking at live data
    return "covered"


def build_report(qs: List[Dict[str, Any]], results: Dict[str, Dict[str, Any]]) -> str:
    rows = [(q, results[q["id"]]) for q in qs if q["id"] in results]
    order = ["covered", "risky", "partial", "gap", "refused", "not refused"]
    tot = Counter(r["label"] for _, r in rows)
    lines = ["# Question bank coverage", "",
             f"{len(rows)} questions. " + ", ".join(f"{k}: {tot.get(k, 0)}" for k in order if tot.get(k)), "",
             "covered = answered, live data through a dedicated tool; risky = answered only through the generic query "
             "tools; partial = partly answered; gap = not answered or answered without looking at live data.", "",
             "## By role", "", "| Role | Questions | Covered | Risky | Partial | Gap | Covered % |", "| --- | --- | --- | --- | --- | --- | --- |"]
    by_role: Dict[str, Counter] = defaultdict(Counter)
    by_mod: Dict[str, Counter] = defaultdict(Counter)
    for q, r in rows:
        by_role[q["role"]][r["label"]] += 1
        by_mod[q["module"]][r["label"]] += 1
    for role, c in by_role.items():
        n = sum(c.values())
        lines.append(f"| {role} | {n} | {c['covered']} | {c['risky']} | {c['partial']} | {c['gap']} | {round(100 * c['covered'] / n)}% |")
    lines += ["", "## By module (worst first)", "", "| Module | Questions | Covered | Risky | Partial | Gap |", "| --- | --- | --- | --- | --- | --- |"]
    for mod, c in sorted(by_mod.items(), key=lambda kv: kv[1]["covered"] / max(1, sum(kv[1].values()))):
        lines.append(f"| {mod} | {sum(c.values())} | {c['covered']} | {c['risky']} | {c['partial']} | {c['gap']} |")
    lines += ["", "## Every question that is not covered", "", "| Id | Role | Module | Label | Question | Tools | Judge |", "| --- | --- | --- | --- | --- | --- | --- |"]
    for q, r in rows:
        if r["label"] in ("covered", "refused"):
            continue
        qtext = q["question"].replace("|", "/")[:80]
        lines.append(f"| {q['id']} | {q['role']} | {q['module']} | {r['label']} | {qtext} | {', '.join(sorted(set(r['tools']))) or '-'} | {r.get('reason', '').replace('|', '/')[:70]} |")
    lat = sorted(r["seconds"] for _, r in rows)
    if lat:
        lines += ["", f"Latency: median {lat[len(lat) // 2]} s, p90 {lat[int(len(lat) * 0.9) - 1]} s."]
    return "\n".join(lines) + "\n"


async def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--role")
    ap.add_argument("--module")
    ap.add_argument("--limit", type=int)
    ap.add_argument("--concurrency", type=int, default=3)
    ap.add_argument("--report-only", action="store_true")
    ap.add_argument("--as-user", help="Ask as this MES user name, so 'my job' / 'my hours' questions can be answered")
    ap.add_argument("--only-personal", action="store_true", help="Only questions that say my / me / I")
    ap.add_argument("--smoke", action="store_true", help="Only the questions in evals/smoke_set.json")
    ap.add_argument("--mes-admin", action="store_true", help="Ask from the MES chat, signed in as an MES administrator")
    args = ap.parse_args()
    if args.as_user and args.mes_admin:
        ap.error("--as-user and --mes-admin both choose who asks; give one")

    qs: List[Dict[str, Any]] = json.load(open(os.path.join(ROOT, "evals", "question_bank.json"), encoding="utf-8"))["questions"]
    if args.role:
        qs = [q for q in qs if q["role"] == args.role]
    if args.module:
        qs = [q for q in qs if q["module"] == args.module]
    if args.smoke:
        smoke = {s["id"] for s in json.load(open(os.path.join(ROOT, "evals", "smoke_set.json"), encoding="utf-8"))["questions"]}
        qs = [q for q in qs if q["id"] in smoke]
    if args.only_personal:
        qs = [q for q in qs if re.search(r"\b(my|me|mine|i|i\'m|am i)\b", q["question"], re.I)]
    if args.limit:
        qs = qs[: args.limit]
    if args.as_user:
        from core.identity import set_current_user
        set_current_user({"id": "mes:" + args.as_user, "username": args.as_user, "role": "operator", "source": "mes"})
    if args.mes_admin:
        from core.identity import set_current_user
        set_current_user({"id": "mes:qb-admin", "username": "qb-admin", "role": "administrator", "source": "mes"})

    results_path = RESULTS
    if args.smoke:
        results_path = os.path.join(ROOT, "evals", f"smoke_results_{'mes' if args.mes_admin or args.as_user else 'make'}.json")
    results: Dict[str, Dict[str, Any]] = {}
    if os.path.exists(results_path) and not args.smoke:
        results = {r["id"]: r for r in json.load(open(results_path, encoding="utf-8"))["results"]}

    if not args.report_only:
        sem = asyncio.Semaphore(args.concurrency)
        done = 0

        async def one(q: Dict[str, Any]) -> None:
            nonlocal done
            async with sem:
                res = await ask(q)
                res["source"] = source_of(res["tools"])
                if q["kind"] != "refuse" and res["answer"].strip():
                    res.update(await judge(q, res["answer"]))
                res["label"] = label(q, res)
                results[q["id"]] = {"id": q["id"], **res}
                done += 1
                print(f"[{done}/{len(qs)}] {q['id']} {q['role']:<22} {res['label']:<11} {res['seconds']:>5}s  {q['question'][:60]}", flush=True)
                json.dump({"results": list(results.values())}, open(results_path, "w", encoding="utf-8"), indent=1, ensure_ascii=False)

        await asyncio.gather(*[one(q) for q in qs])

    all_qs = json.load(open(os.path.join(ROOT, "evals", "question_bank.json"), encoding="utf-8"))["questions"]
    report = build_report(qs if args.smoke else all_qs, results)
    if args.smoke:
        print("\n" + report)  # the smoke set is small: show every question that is not covered
    else:
        open(REPORT, "w", encoding="utf-8").write(report)
        print("\n" + report.split("## Every question")[0])
    print(f"Bedrock spend of this run (not in the dashboard): {SPEND['input']:,} in / {SPEND['output']:,} out tokens, about ${SPEND['usd']:.2f}")
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
