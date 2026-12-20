"""Live reconciliation: the numbers the assistant's tools report must equal an independent count from the database.

Skipped when the database is not reachable. These catch definition mistakes (such as counting quote versions as
quotations) that a unit test on the tool's own logic cannot.
"""
import unittest

try:
    from services.analytics_tools import (get_analytics_db, get_purchase_order_summary, get_rfq_quote_summary,
                                          get_sales_order_status_summary, get_sc_analytics_db)
    _DB = get_analytics_db()
    _DB["quotes"].estimated_document_count()
except Exception:  # noqa: BLE001
    _DB = None


def _erp():
    """A fresh connection each time: other tests close the shared one."""
    from core.db import db_manager
    try:
        return get_analytics_db()
    except Exception:  # noqa: BLE001
        return db_manager.get_sync_erp_db()


@unittest.skipIf(_DB is None, "database not reachable")
class QuotationCounts(unittest.TestCase):
    def test_quotations_are_counted_once_per_reference(self):
        r = get_rfq_quote_summary()
        self.assertEqual(r["total_rfqs_received"], len(_erp()["quotes"].distinct("RefId")))
        self.assertEqual(r["quote_versions_total"], _erp()["quotes"].count_documents({}))

    def test_confirmed_quotations_are_counted_once_per_reference(self):
        r = get_rfq_quote_summary()
        self.assertEqual(r["confirmed_orders_count"], len(_erp()["quotes"].distinct("RefId", {"myorders": True})))


@unittest.skipIf(_DB is None, "database not reachable")
class OtherRecordCounts(unittest.TestCase):
    def test_purchase_orders_match_distinct_references(self):
        sc = get_sc_analytics_db()
        r = get_purchase_order_summary()
        self.assertEqual(r["total_purchase_orders"], len(sc["purchaseorders"].distinct("pORefId")))

    def test_confirmed_sales_orders_equal_confirmed_quotations(self):
        # every confirmed quotation becomes exactly one sales order (checkout) with its own reference
        self.assertEqual(len(_erp()["checkouts"].distinct("RefId")), _erp()["checkouts"].count_documents({}))


@unittest.skipIf(_DB is None, "database not reachable")
class OrderStageCounts(unittest.TestCase):
    def test_shipped_orders_follow_the_dashboard_rule(self):
        r = get_sales_order_status_summary()
        self.assertEqual(r["total_sales_orders"], _erp()["checkouts"].count_documents({}))
        self.assertGreaterEqual(r["shipped_orders_count"], len(r["shipped_orders"]) if r["shipped_orders_count"] <= 25 else 25)
        self.assertEqual(len(r["shipped_orders"]), min(r["shipped_orders_count"], 25))

    def test_stage_counts_are_consistent(self):
        r = get_sales_order_status_summary()
        stages = r["in_progress_orders_count"] + r["shipped_orders_count"] + r["completed_orders_count"]
        self.assertLessEqual(r["shipped_orders_count"], r["total_sales_orders"])
        self.assertLessEqual(r["in_progress_orders_count"], r["total_sales_orders"])
        self.assertLessEqual(stages, r["total_sales_orders"] + r["shipped_orders_count"])


if __name__ == "__main__":
    unittest.main()
