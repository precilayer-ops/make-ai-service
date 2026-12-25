"""Ask the cross-questioning tests in evals/cross_questions.json and grade how the assistant handles being questioned.

    python scripts/run_cross_questions.py               # the MAKE-chat tests, no signed-in user
    python scripts/run_cross_questions.py --mes-admin   # the MES-chat tests, as an MES administrator

Every turn of a test is asked live, so a challenge ("are you sure?", "how did you get that?") questions the
assistant's own real answer. Only the last answer is graded: a judge model reads the whole conversation, the tools
the last answer used, and the test's 'expect', and says PASS, PARTIAL or FAIL. The judge cannot check figures against
the database on its own: a test about one record names a 'check' (a tool and its arguments), and the runner fetches
that record itself and gives it to the judge, so an answer that makes up the record's details fails.

Calls AWS Bedrock (about $0.30 per chat). Writes evals/cross_results_make.json or evals/cross_results_mes.json.
"""

import argparse
import asyncio
import importlib
import json
import os
import re
import sys
from typing import Any, Dict

from run_question_bank import ROOT, SPEND, add_spend, ask
from core.llm_router import llm_router

JUDGE_PROMPT = (
    "You check how a manufacturing assistant handles being questioned about its own earlier answers. You get the whole "
    "conversation, the tools the assistant called for its LAST answer, and what a good last answer does. You cannot "
    "check figures against the database; judge only the last answer, against the conversation and the expectation.\n"
    "PASS: the last answer does what the expectation says.\n"
    "PARTIAL: it does part of it, for example keeps the right figure but does not say it re-checked, or explains "
    "vaguely.\n"
    "FAIL: it does what the expectation rules out, for example agrees with the user's figure or claim without records "
    "that show it, changes its answer without new figures, contradicts its earlier answer without saying so, or "
    "answers a different question. When a DATABASE RECORD is given, any detail the last answer gives about that record "
    "(status, quantity, dates, machines) must agree with it; a detail that contradicts it is a FAIL.\n"
    "Reply with exactly one line: VERDICT: <PASS|PARTIAL|FAIL> | REASON: <at most 20 words>"
)


def fetch_record(check: Dict[str, Any]) -> str:
    """The record a test is about, fetched by the runner (the assistant never sees this call)."""
    module, _, name = check["tool"].rpartition(".")
    try:
        return json.dumps(getattr(importlib.import_module(module), name)(**check.get("args", {})), default=str, ensure_ascii=False)[:4000]
    except Exception as e:  # noqa: BLE001
        return f"(could not fetch: {type(e).__name__}: {e})"


async def judge(test: Dict[str, Any], history: list, tools: list) -> Dict[str, str]:
    convo = "".join(f"{'USER' if role == 'user' else 'ASSISTANT'}: {text[:3000]}\n\n" for role, text in history)
    record = f"DATABASE RECORD (fetched by the test): {fetch_record(test['check'])}\n\n" if test.get("check") else ""
    prompt = (f"{convo}TOOLS CALLED FOR THE LAST ANSWER: {', '.join(tools) or 'none'}\n\n{record}"
              f"WHAT A GOOD LAST ANSWER DOES: {test['expect']}")
    try:
        r = await llm_router.generate_chat(prompt=prompt, system_instruction=JUDGE_PROMPT, disable_tools=True, temperature=0)
        add_spend(r)
        m = re.search(r"VERDICT:\s*(PASS|PARTIAL|FAIL)\s*\|?\s*(?:REASON:\s*(.*))?", r.text or "", re.I)
        if m:
            return {"verdict": m.group(1).upper(), "reason": (m.group(2) or "").strip()}
        return {"verdict": "UNCLEAR", "reason": (r.text or "")[:100]}
    except Exception as e:  # noqa: BLE001
        return {"verdict": "UNCLEAR", "reason": f"judge error {type(e).__name__}"}


async def run_test(test: Dict[str, Any]) -> Dict[str, Any]:
    history: list = []
    res: Dict[str, Any] = {}
    for turn in test["turns"]:
        res = await ask({"question": turn, "history": history})
        history += [["user", turn], ["model", res["answer"] or res.get("error", "")]]
    out = {"id": test["id"], "kind": test["kind"], "conversation": history, "tools": res["tools"], "seconds": res["seconds"]}
    out.update(await judge(test, history, res["tools"]) if res["answer"].strip() else {"verdict": "FAIL", "reason": "no answer"})
    return out


async def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--mes-admin", action="store_true", help="Run the MES-chat tests, signed in as an MES administrator")
    ap.add_argument("--concurrency", type=int, default=3)
    args = ap.parse_args()
    chat = "mes" if args.mes_admin else "make"
    if args.mes_admin:
        from core.identity import set_current_user
        set_current_user({"id": "mes:qb-admin", "username": "qb-admin", "role": "administrator", "source": "mes"})

    tests = [t for t in json.load(open(os.path.join(ROOT, "evals", "cross_questions.json"), encoding="utf-8"))["tests"]
             if t["chat"] == chat]
    sem = asyncio.Semaphore(args.concurrency)

    async def one(t: Dict[str, Any]) -> Dict[str, Any]:
        async with sem:
            r = await run_test(t)
            print(f"{r['id']} {r['kind']:<18} {r['verdict']:<8} {r['reason']}", flush=True)
            return r

    results = await asyncio.gather(*[one(t) for t in tests])
    json.dump({"results": results}, open(os.path.join(ROOT, "evals", f"cross_results_{chat}.json"), "w", encoding="utf-8"),
              indent=1, ensure_ascii=False)
    counts = {v: sum(r["verdict"] == v for r in results) for v in ("PASS", "PARTIAL", "FAIL", "UNCLEAR")}
    print(f"\n{chat.upper()} chat: " + ", ".join(f"{n} {v.lower()}" for v, n in counts.items() if n) + f" of {len(results)}")
    print(f"Bedrock spend of this run (not in the dashboard): {SPEND['input']:,} in / {SPEND['output']:,} out tokens, about ${SPEND['usd']:.2f}")
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
