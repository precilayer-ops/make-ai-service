import os
import sys
import unittest

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from core.db import db_manager
from services.analytics_tools import (
    get_customer_order_rankings,
    get_org_currency,
    get_purchase_order_summary,
    get_rfq_quote_summary,
    get_sales_analytics,
)


def tearDownModule():
    for attr in ("_sync_erp_client", "_sync_sc_client"):
        client = getattr(db_manager, attr, None)
        if client is not None:
            client.close()
            setattr(db_manager, attr, None)


class TestAnalyticsAggregations(unittest.TestCase):
    def test_org_currency_from_organizationsetups(self):
        curr = get_org_currency()
        self.assertEqual(curr["currency"], "INR")
        self.assertEqual(curr["currency_symbol"], "\u20b9")

    def test_sales_analytics_aggregation(self):
        res = get_sales_analytics(2026)
        self.assertNotIn("error", res)
        self.assertEqual(res["currency"], "INR")
        self.assertGreater(res["total_invoiced_revenue"], 0)
        self.assertGreater(res["total_confirmed_orders"], 0)
        self.assertIn("2026-10", res["confirmed_order_monthly_value"])

    def test_rfq_quote_summary_aggregation(self):
        res = get_rfq_quote_summary(2026)
        self.assertNotIn("error", res)
        self.assertGreater(res["total_rfqs_received"], 0)
        self.assertGreaterEqual(res["total_rfqs_received"], res["confirmed_orders_count"])
        self.assertGreaterEqual(res["conversion_rate_percent"], 0.0)
        self.assertLessEqual(res["conversion_rate_percent"], 100.0)

    def test_purchase_order_summary_and_filters(self):
        full = get_purchase_order_summary()
        self.assertNotIn("error", full)
        self.assertGreater(full["total_purchase_orders"], 0)
        self.assertGreater(len(full["suppliers_with_orders"]), 0)

        filtered = get_purchase_order_summary(status="Order Processing")
        self.assertNotIn("error", filtered)
        self.assertEqual(filtered["total_purchase_orders"], full["total_purchase_orders"])
        self.assertTrue(all("order processing" in p["status"].lower() for p in filtered["purchase_orders"]))

    def test_customer_order_rankings(self):
        ranks = get_customer_order_rankings(2026, top_n=5)
        self.assertNotIn("error", ranks)
        self.assertLessEqual(len(ranks["top_customers"]), 5)
        self.assertGreater(len(ranks["top_customers"]), 0)


if __name__ == "__main__":
    unittest.main()
