"""The assistant's order and quotation counts must equal what the admin pages count.

The page rules live in the ERP backend (fetchFilteredOrders and fetchFilteredQuotes). tests/page_parity/pages_rules.js
is that code copied verbatim; this test feeds the same database records to it and to the assistant's tool and compares
every card. Skipped when Node or the database is not available. Re-copy the JS when the backend rules change.
"""
import json
import shutil
import subprocess
import tempfile
import unittest
from datetime import datetime
from pathlib import Path

from bson import ObjectId

import random
from datetime import timedelta

try:
    from services.analytics_tools import (classify_quotations, classify_sales_orders, get_analytics_db,
                                          get_sales_order_status_summary)
    _DB = get_analytics_db()
    _DB["quotes"].estimated_document_count()
except Exception:  # noqa: BLE001
    _DB = None

_HARNESS = Path(__file__).parent / "page_parity" / "pages_rules.js"


def _json_default(o):
    if isinstance(o, ObjectId):
        return str(o)
    if isinstance(o, datetime):
        return o.isoformat() + "Z"
    raise TypeError(type(o))


def _run_page_rules(checkouts, quotes):
    with tempfile.TemporaryDirectory() as tmp:
        data = Path(tmp) / "data.json"
        data.write_text(json.dumps({"allCheckouts": checkouts, "allQuotes": quotes}, default=_json_default), encoding="utf-8")
        out = subprocess.run(["node", str(_HARNESS), str(data)], capture_output=True, text=True, timeout=120)
    if out.returncode != 0:
        raise RuntimeError(out.stderr[-500:])
    return json.loads(out.stdout.strip().splitlines()[-1])


def _page_counts():
    db = get_analytics_db()
    orders = list(db["checkouts"].aggregate([
        {"$lookup": {"from": "invoices", "localField": "_id", "foreignField": "salesOrderId", "as": "inv"}},
        {"$lookup": {"from": "issues", "localField": "_id", "foreignField": "orderId", "as": "iss"}},
        {"$lookup": {"from": "quotes", "localField": "quoteId", "foreignField": "_id", "as": "quote"}},
        {"$lookup": {"from": "users", "localField": "userId", "foreignField": "_id", "as": "buyer"}},
    ]))
    checkouts = [{"status": o.get("status"), "isCompleted": o.get("isCompleted"), "shippedDate": o.get("shippedDate"),
                  "invoicesForOrder": o["inv"], "issuesForOrder": o["iss"], "quoteId": o["quote"][0]}
                 for o in orders if o["buyer"] and o["quote"]]
    return _run_page_rules(checkouts, list(db["quotes"].find({})))


@unittest.skipIf(_DB is None or shutil.which("node") is None, "database or node not available")
class PageParity(unittest.TestCase):
    def test_every_card_equals_the_page_rules(self):
        tool = get_sales_order_status_summary()
        page = _page_counts()
        self.assertEqual(tool["sales_orders_page"], page["orders"])
        self.assertEqual(tool["quotations_page"], page["quotes"])


def _random_records(rng, now):
    def day(low, high):
        return now - timedelta(days=rng.uniform(low, high))
    orders = []
    for n in range(700):
        parts = []
        for k in range(rng.randint(0, 3)):
            part = {"_id": f"p{n}-{k}"}
            qty = rng.choice([1, 2, 5, 10, None, "missing"])  # null and a missing key behave differently on the page
            if qty != "missing":
                part["Qty"] = qty
            parts.append(part)
        invs = []
        for _ in range(rng.choice([0, 0, 1, 1, 2, 3])):
            invs.append({
                "isSent": rng.random() < 0.3, "shippedDate": day(1, 30) if rng.random() < 0.5 else None,
                "deliveryDate": day(0, 10) if rng.random() < 0.4 else None,
                "partsData": [{"partItemId": p["_id"], "shippedQty": rng.choice([0, 1, 2, 5, 10])} for p in parts if rng.random() < 0.7],
            })
        iss = [{"isIssueClosed": rng.random() < 0.5} for _ in range(rng.choice([0, 0, 0, 1, 2]))]
        orders.append({"status": rng.choice(["succeed", "succeed", "succeed", "hold", "cancelled", "refunded"]),
                       "isCompleted": rng.random() < 0.25, "shippedDate": day(1, 30) if rng.random() < 0.2 else None,
                       "inv": invs, "iss": iss, "quote": [{"partsData": parts}], "buyer": [1]})
    quotes = []
    for n in range(900):
        age = rng.choice([rng.uniform(0, 40), rng.uniform(50, 120), None])  # nothing near the 45-day edge
        quotes.append({
            "RefId": f"R{rng.randint(0, 300)}", "version": rng.randint(0, 3), "isLogged": rng.random() < 0.9,
            "myorders": rng.random() < 0.25, "isCancelled": rng.random() < 0.15,
            **({} if age is None else {"updatedAt": day(age, age)}), "selectedProcess": rng.choice([1, 2, 3, 4, None]),
            "isSent": rng.random() < 0.4, "isEmailSent": rng.random() < 0.2, "userTargetCost": rng.random() < 0.2,
            "isTargetCostActivated": rng.random() < 0.25, "isTargetCostUpdatedByAdmin": rng.random() < 0.2,
            "price1": rng.choice([0, 0, 100]), "price2": rng.choice([0, 50]), "price3": rng.choice([0, 0, 20]),
            "isManualReviewRequiredAutomatedProcess": rng.random() < 0.3, "stManualPrice": rng.random() < 0.2,
        })
    return orders, quotes


@unittest.skipIf(shutil.which("node") is None, "node not available")
class PageParityOnRandomRecords(unittest.TestCase):
    """Random orders and quotations that exercise every rule (sent invoices, open issues, holds, stale quotes, versions)."""

    def test_python_rules_equal_the_page_rules_on_random_records(self):
        for seed in (1, 2, 3):
            rng = random.Random(seed)
            now = datetime.utcnow()
            orders, quotes = _random_records(rng, now)
            checkouts = [{"status": o["status"], "isCompleted": o["isCompleted"], "shippedDate": o["shippedDate"],
                          "invoicesForOrder": o["inv"], "issuesForOrder": o["iss"], "quoteId": o["quote"][0]} for o in orders]
            page = _run_page_rules(checkouts, quotes)
            mine = {k: len(v) for k, v in classify_sales_orders(orders).items()}
            self.assertEqual(mine, page["orders"], f"orders, seed {seed}")
            self.assertEqual(classify_quotations(quotes, now), page["quotes"], f"quotations, seed {seed}")
            self.assertGreater(page["orders"]["shipped"], 0)  # the data really reaches the rules
            self.assertGreater(page["quotes"]["cancelled"], 0)
