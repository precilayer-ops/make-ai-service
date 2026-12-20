"""Read-only audit: find identifier-like fields whose values repeat across records of a collection.

A repeated reference usually means one real thing is stored as several records (for example a quotation with several
versions). Counting records then gives the wrong answer, so each hit needs a short reviewed definition in
knowledge/curated/fields. Run: python scripts/find_repeated_keys.py [--out report.md]
"""
import argparse
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from services.analytics_tools import get_analytics_db  # noqa: E402

_ID_HINTS = ("refid", "number", "no", "code", "sku")


def find_repeated(db, max_docs: int = 500000):
    hits = []
    for name in sorted(db.list_collection_names()):
        col = db[name]
        total = col.estimated_document_count()
        if total < 2 or total > max_docs:
            continue
        sample = col.find_one() or {}
        for field, value in sample.items():
            if not isinstance(value, str) or not field.lower().endswith(_ID_HINTS):
                continue
            rows = list(col.aggregate([
                {"$match": {field: {"$type": "string", "$ne": ""}}},
                {"$group": {"_id": "$" + field, "n": {"$sum": 1}}},
                {"$match": {"n": {"$gt": 1}}},
                {"$group": {"_id": None, "values": {"$sum": 1}, "records": {"$sum": "$n"}, "max": {"$max": "$n"}}},
            ]))
            if rows:
                hits.append({"collection": name, "field": field, "total": total, **{k: rows[0][k] for k in ("values", "records", "max")}})
    return hits


def render(hits) -> str:
    lines = ["# Repeated identifiers (review each: is this one thing stored as several records?)", "",
             "| Collection | Field | Records | Values repeated | Most copies of one value |", "| --- | --- | --- | --- | --- |"]
    lines += [f"| {h['collection']} | {h['field']} | {h['total']} | {h['values']} | {h['max']} |" for h in hits]
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--out")
    out = render(find_repeated(get_analytics_db()))
    args = ap.parse_args()
    if args.out:
        open(args.out, "w", encoding="utf-8").write(out)
    print(out)
