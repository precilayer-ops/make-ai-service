"""Run the evaluation set against the real model and report pass rate per category.

    python scripts/run_eval.py                      # everything
    python scripts/run_eval.py --category app_howto --limit 5
    python scripts/run_eval.py --min-pass 0.85      # exit 1 below this overall pass rate

Calls AWS Bedrock (costs tokens). Results are written to evals/last_run.json.
"""

import argparse
import asyncio
import json
import os
import sys
import time
from collections import defaultdict
from typing import Any, Dict, List

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from core.llm_router import llm_router  # noqa: E402
from core.prompts import AI_ESTIMATE_SYSTEM_PROMPT  # noqa: E402
from schemas.chat import ChatMessage  # noqa: E402
from evals.checks import evaluate  # noqa: E402
from services.audit_logger import estimate_cost_usd  # noqa: E402

# These runs bill the same AWS account but are not in the dashboard's audit_logs, so total them here.
SPEND = {"input": 0, "output": 0, "usd": 0.0}


def add_spend(model, in_t, out_t) -> None:
    SPEND["input"] += int(in_t or 0)
    SPEND["output"] += int(out_t or 0)
    SPEND["usd"] += estimate_cost_usd(model, int(in_t or 0), int(out_t or 0))


async def run_case(case: Dict[str, Any]) -> Dict[str, Any]:
    started = time.perf_counter()
    try:
        if case.get("stream"):
            text, model = "", None
            async for chunk in llm_router.generate_chat_stream(prompt=case["prompt"]):
                ev = json.loads(chunk[6:])
                text += ev.get("text", "") or ""
                model = ev.get("model") or model
                if isinstance(ev.get("usage"), dict):
                    add_spend(model, ev["usage"].get("input_tokens"), ev["usage"].get("output_tokens"))
            out = {"text": text, "model": model, "tools": []}
        else:
            estimate = case.get("mode") == "estimate"
            hist = [ChatMessage(role=role, content=text) for role, text in case.get("history", [])]
            r = await llm_router.generate_chat(
                prompt=None if hist else case["prompt"],
                messages=hist + [ChatMessage(role="user", content=case["prompt"])] if hist else None,
                system_instruction=AI_ESTIMATE_SYSTEM_PROMPT if estimate else None,
                provider_mode="engineering" if estimate else None,
                disable_tools=estimate,
            )
            out = {"text": r.text, "model": r.model, "tools": list(r.tool_names or [])}
            add_spend(r.model, r.input_tokens, r.output_tokens)
    except Exception as e:  # noqa: BLE001
        out = {"error": f"{type(e).__name__}: {e}"}
    out["seconds"] = time.perf_counter() - started
    out["failures"] = evaluate(case, out)
    return out


async def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--category")
    ap.add_argument("--id")
    ap.add_argument("--limit", type=int)
    ap.add_argument("--concurrency", type=int, default=3)
    ap.add_argument("--min-pass", type=float, default=0.0)
    ap.add_argument("--out", default=os.path.join(ROOT, "evals", "last_run.json"))
    args = ap.parse_args()

    cases: List[Dict[str, Any]] = json.load(open(os.path.join(ROOT, "evals", "cases.json"), encoding="utf-8"))["cases"]
    if args.category:
        cases = [c for c in cases if c["category"] == args.category]
    if args.id:
        cases = [c for c in cases if c["id"] == args.id]
    if args.limit:
        cases = cases[: args.limit]

    sem = asyncio.Semaphore(args.concurrency)

    async def guarded(c):
        async with sem:
            return c, await run_case(c)

    results = await asyncio.gather(*[guarded(c) for c in cases])
    by_cat: Dict[str, List[bool]] = defaultdict(list)
    report = []
    for case, res in results:
        ok = not res["failures"]
        by_cat[case["category"]].append(ok)
        report.append({"id": case["id"], "category": case["category"], "prompt": case["prompt"], "passed": ok, **res})
        if not ok:
            print(f"FAIL {case['id']}: {case['prompt'][:70]!r}\n     model={res.get('model')} tools={res.get('tools')} {res['seconds']:.1f}s")
            for f in res["failures"]:
                print(f"     - {f}")

    total = sum(len(v) for v in by_cat.values())
    passed = sum(sum(v) for v in by_cat.values())
    print("\nCategory            pass/total")
    for cat, v in sorted(by_cat.items()):
        print(f"  {cat:<18} {sum(v)}/{len(v)}")
    rate = passed / total if total else 0.0
    print(f"\nOVERALL {passed}/{total} = {rate:.0%}")
    print(f"Bedrock spend of this run (not in the dashboard): {SPEND['input']:,} in / {SPEND['output']:,} out tokens, about ${SPEND['usd']:.2f}")
    lat = sorted(r["seconds"] for _, r in results)
    if lat:
        print(f"latency median {lat[len(lat)//2]:.1f}s  p90 {lat[int(len(lat)*0.9)-1]:.1f}s")
        from core.verify import STATS
        print(f"answer verification: {STATS['checked']} checked, {STATS['flagged']} flagged")
    json.dump({"passed": passed, "total": total, "median_s": lat[len(lat)//2] if lat else None, "results": report}, open(args.out, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    return 0 if rate >= args.min_pass else 1


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
