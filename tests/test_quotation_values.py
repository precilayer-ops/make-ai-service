"""Quotation values must equal the totals the admin Quotations page shows. tests/page_parity/quotation_values.js holds that
page's code copied from the ERP frontend; the same records go through it and through get_quotation_values, on random messy
quotations and on the live records."""
import json
import random
import shutil
import subprocess
import tempfile
import unittest
from datetime import datetime, timedelta
from pathlib import Path
from unittest import mock

from bson import ObjectId

from services import analytics_tools
from services.analytics_tools import get_quotation_values, get_sales_order_status_summary

_HARNESS = Path(__file__).parent / "page_parity" / "quotation_values.js"
_NODE = shutil.which("node")


def _json(o):
    if isinstance(o, (ObjectId, datetime)):
        return str(o)
    raise TypeError(type(o))


def _page_totals(quotes, users, companies):
    """Each quotation's RAPID, STANDARD and ECONOMY totals by the page's code, with userId populated as the page gets it."""
    rows = []
    for q in quotes:
        u = dict(users.get(q.get("userId")) or {})
        u["companySiteId"] = companies.get(u.get("companySiteId"))
        rows.append({**q, "userId": u})
    with tempfile.TemporaryDirectory() as tmp:
        f = Path(tmp) / "in.json"
        f.write_text(json.dumps(rows, default=_json), encoding="utf-8")
        out = subprocess.run([_NODE, str(_HARNESS), str(f)], capture_output=True, text=True, timeout=120)
    if out.returncode != 0:
        raise RuntimeError(out.stderr[-600:])
    return json.loads(out.stdout.strip().splitlines()[-1])


class _Coll:
    def __init__(self, docs):
        self.docs = docs

    def find(self, query=None, projection=None):
        ids = ((query or {}).get("_id") or {}).get("$in")
        return [d for d in self.docs if ids is None or d["_id"] in ids]


def _messy(rng, now):
    companies = [{"_id": ObjectId(), "companyName": f"Co{i}", "taxes": rng.choice([0, 9, 18]),
                  "taxes2Label": rng.choice(["", "SGST", None]), "taxes2": rng.choice([0, 9, None])} for i in range(4)]
    users = [{"_id": ObjectId(), "firstName": f"U{i}", "lastName": "", "companySiteId": rng.choice([c["_id"] for c in companies] + [None])}
             for i in range(6)]
    quotes = []
    for n in range(150):
        price = lambda: rng.choice([0, None, round(rng.uniform(1, 5000), 2)])
        quotes.append({
            "_id": ObjectId(), "RefId": f"{n % 60}GN", "version": n // 60, "userId": rng.choice([u["_id"] for u in users]),
            "isLogged": rng.random() < 0.9, "myorders": rng.random() < 0.3, "isCancelled": rng.random() < 0.1,
            "updatedAt": now - timedelta(days=rng.uniform(0, 90)), "quoteCreatedAt": now - timedelta(days=rng.uniform(0, 400)),
            "selectedProcess": rng.choice([1, 2, 3]), "isSent": rng.random() < 0.5,
            "price1": price(), "price2": price(), "price3": price(),
            "shippingCharge1": rng.choice([0, 250, None]), "shippingCharge2": rng.choice([0, 120]), "shippingCharge3": 0,
            "orderCertificationsCost": rng.choice([0, 500, None]),
            "certificationTax1": rng.choice([0, 18]), "certificationTax2": rng.choice([0, 9]),
            "shippingTax1": rng.choice([0, 18]), "shippingTax2": rng.choice([0, 9]),
            "partsData": rng.choice([None, [{"price1": round(rng.uniform(1, 900), 2), "price2": rng.choice([0, 300]), "price3": 80,
                                              "Qty": rng.choice([1, 5, "3", None]), "tax1": rng.choice([0, 18]), "tax2": rng.choice([0, 9])}
                                             for _ in range(rng.randint(1, 3))]]),
        })
    return quotes, users, companies


@unittest.skipIf(_NODE is None, "node not available")
class MessyQuotations(unittest.TestCase):
    def test_totals_equal_the_page_on_random_quotations(self):
        rng = random.Random(7)
        for _ in range(5):
            quotes, users, companies = _messy(rng, datetime.utcnow())
            db = {"quotes": _Coll(quotes), "users": _Coll(users), "companies": _Coll(companies)}
            with mock.patch.object(analytics_tools, "get_analytics_db", return_value=db), \
                 mock.patch.object(analytics_tools, "get_org_currency", return_value={"currency": "INR", "currency_symbol": "₹"}):
                res = get_quotation_values(limit=50)
            self.assertNotIn("error", res)
            self.assertGreater(len(res["quotations"]), 20)
            page = _page_totals(quotes, {u["_id"]: u for u in users}, {c["_id"]: c for c in companies})
            by_ref = {(q["RefId"], q["version"]): str(q["_id"]) for q in quotes}
            for row in res["quotations"]:
                want = page[by_ref[(row["quotation"], row["version"])]]
                for got, exp in zip((row["rapid"], row["standard"], row["economy"]), want):
                    self.assertAlmostEqual(got, exp, delta=0.01)
            cards = analytics_tools._quotation_cards(quotes, datetime.utcnow())
            latest = {str(q["_id"]) for q in analytics_tools._latest_per_ref(cards["every"])}
            self.assertEqual(len(latest), res["quotations_on_page"])
            self.assertGreater(len(latest), len(res["quotations"]))  # the totals are of every quotation, not of those listed
            for got, exp in zip(res["total_value_of_all"].values(), zip(*(page[i] for i in latest))):
                self.assertAlmostEqual(got, sum(exp), delta=0.5)
            rapid = [r["rapid"] for r in res["quotations"]]
            self.assertEqual(rapid, sorted(rapid, reverse=True))

    def test_ranked_by_the_option_asked_for(self):
        quotes, users, companies = _messy(random.Random(3), datetime.utcnow())
        db = {"quotes": _Coll(quotes), "users": _Coll(users), "companies": _Coll(companies)}
        with mock.patch.object(analytics_tools, "get_analytics_db", return_value=db), \
             mock.patch.object(analytics_tools, "get_org_currency", return_value={"currency": "INR", "currency_symbol": "₹"}):
            res = get_quotation_values(option="Economy", limit=50)
        self.assertEqual(res["ranked_by"], "ECONOMY")
        economy = [r["economy"] for r in res["quotations"]]
        self.assertEqual(economy, sorted(economy, reverse=True))
        # The largest total on the page is on another option here, and is named.
        largest = max(max(r["rapid"], r["standard"], r["economy"]) for r in res["quotations"])
        self.assertGreater(largest, economy[0])
        self.assertEqual(res["highest_on_any_option"]["total"], largest)


try:
    _DB = analytics_tools.get_analytics_db()
    _DB["quotes"].estimated_document_count()
except Exception:  # noqa: BLE001
    _DB = None


@unittest.skipIf(_DB is None or _NODE is None, "database or node not available")
class LiveQuotations(unittest.TestCase):
    def test_live_totals_equal_the_page_and_every_quotation_on_the_all_card_is_ranked(self):
        res = get_quotation_values(limit=50)
        counts = get_sales_order_status_summary()
        self.assertEqual(res["quotations_on_page"], counts["quotations_page"]["all"])
        self.assertIn("get_quotation_values", counts["quotations_list"])  # "give list" after a count must reach the list
        db = analytics_tools.get_analytics_db()  # another test module may have closed the client opened at import
        quotes = list(db["quotes"].find({"RefId": {"$in": [r["quotation"] for r in res["quotations"]]}}))
        users = {u["_id"]: u for u in db["users"].find({"_id": {"$in": [q.get("userId") for q in quotes]}})}
        companies = {c["_id"]: c for c in db["companies"].find({"_id": {"$in": [u.get("companySiteId") for u in users.values()]}})}
        page = _page_totals(quotes, users, companies)
        by_ref = {(q["RefId"], q.get("version")): str(q["_id"]) for q in quotes}
        for row in res["quotations"]:
            want = page[by_ref[(row["quotation"], row["version"])]]
            for got, exp in zip((row["rapid"], row["standard"], row["economy"]), want):
                self.assertAlmostEqual(got, exp, delta=0.01, msg=row["quotation"])


if __name__ == "__main__":
    unittest.main()
