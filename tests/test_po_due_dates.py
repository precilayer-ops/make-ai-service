import os
import sys
import unittest
from datetime import datetime, timezone

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import services.analytics_tools  # noqa: F401  (loads cross_db_tools the way the app does)
from services.cross_db_tools import po_due_date, po_shipped_date


def _utc(*a):
    return datetime(*a, tzinfo=timezone.utc)


class PoDueDate(unittest.TestCase):
    def test_the_expected_shipping_date_updated_last_counts(self):
        po = {"expectedShippingDates": [
            {"updatedDate": _utc(2026, 11, 1), "updateValue": _utc(2026, 11, 20)},
            {"updatedDate": _utc(2026, 11, 5), "updateValue": _utc(2026, 11, 10)},
        ], "poAcceptanceDate": _utc(2026, 10, 1)}
        self.assertEqual(po_due_date(po, 5), _utc(2026, 11, 10))

    def test_without_one_it_is_acceptance_plus_lead_time(self):
        self.assertEqual(po_due_date({"poAcceptanceDate": _utc(2026, 10, 27)}, 7), _utc(2026, 11, 3))
        self.assertEqual(po_due_date({"poAcceptanceDate": _utc(2026, 10, 27)}, None), _utc(2026, 10, 27))

    def test_the_delivered_date_is_not_a_due_date(self):
        self.assertIsNone(po_due_date({"deliveryDate": _utc(2026, 10, 1)}, 7))


class PoShippedDate(unittest.TestCase):
    def test_the_latest_bill_shipped_date_counts(self):
        self.assertEqual(po_shipped_date({"shippedDate": _utc(2026, 1, 1)}, [_utc(2026, 3, 1), "2026-04-02T00:00:00Z"]),
                         _utc(2026, 4, 2))

    def test_without_bills_the_po_shipped_date_counts(self):
        self.assertEqual(po_shipped_date({"shippedDate": _utc(2026, 1, 1)}, []), _utc(2026, 1, 1))
        self.assertIsNone(po_shipped_date({}, []))


if __name__ == "__main__":
    unittest.main()
