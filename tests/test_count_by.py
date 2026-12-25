"""Counting a page card per customer or supplier: the counts must add up to the page's own card count, for every card."""
import unittest

from services.analytics_tools import count_by_name, pick_card

try:
    from services.analytics_tools import (get_analytics_db, get_customer_invoice_status_summary, get_purchase_order_summary,
                                          get_quotation_values, get_sales_order_status_summary, get_supplier_bill_status_summary)
    from services.mes_tools import get_mes_production_and_wip_summary
    get_analytics_db()["quotes"].estimated_document_count()
    _LIVE = True
except Exception:  # noqa: BLE001
    _LIVE = False


class CountByName(unittest.TestCase):
    def test_counts_most_first_and_names_the_missing(self):
        items = [{"c": "Farran"}, {"c": "Dinori"}, {"c": "Farran"}, {"c": None}]
        out = count_by_name(items, lambda i: i["c"])
        self.assertEqual(out["total"], 4)
        self.assertEqual(out["names"], 3)
        self.assertEqual(out["counts"][0], {"name": "Farran", "count": 2})
        self.assertIn({"name": "Not recorded", "count": 1}, out["counts"])

    def test_a_company_count_names_its_buyers(self):
        items = [{"co": "Farran", "p": "Ravi"}, {"co": "Farran", "p": "Meena"}, {"co": "Farran", "p": "Ravi"}]
        out = count_by_name(items, lambda i: i["co"], person_of=lambda i: i["p"])
        self.assertEqual(out["counts"], [{"name": "Farran", "count": 3, "people": ["Meena", "Ravi"]}])

    def test_a_card_is_found_by_its_page_name_or_an_alias(self):
        cards = {"in_progress": [], "hold": [], "cancelled": []}
        self.assertEqual(pick_card("In Progress", cards), ("in_progress", None))
        self.assertEqual(pick_card("Cancelled", cards), ("cancelled", None))
        self.assertEqual(pick_card("on hold", cards, {"on_hold": "hold"}), ("hold", None))
        self.assertEqual(pick_card(None, cards), (None, None))
        key, err = pick_card("lost", cards)
        self.assertIsNone(key)
        self.assertIn("in_progress, hold, cancelled", err)


@unittest.skipUnless(_LIVE, "database not available")
class CountsAddUpToThePageCards(unittest.TestCase):
    def test_quotations(self):
        cards = get_sales_order_status_summary()["quotations_page"]
        for card in ("all", "draft", "unlogged_draft", "ready_to_order", "target_cost_requested", "target_cost_received",
                     "completed", "cancelled"):
            self.assertEqual(get_quotation_values(count_by_customer_on=card)["by_customer"]["total"], cards[card], card)

    def test_sales_orders(self):
        cards = get_sales_order_status_summary()["sales_orders_page"]
        for card, count in cards.items():
            self.assertEqual(get_sales_order_status_summary(count_by_customer_on=card)["by_customer"]["total"], count, card)

    def test_customer_invoices(self):
        summary = get_customer_invoice_status_summary()
        expected = {**{k: v["count"] for k, v in summary["invoices_page"].items()},
                    "outstanding": summary["outstanding"]["count"], "overdue": summary["overdue"]["count"]}
        for card, count in expected.items():
            self.assertEqual(get_customer_invoice_status_summary(count_by_customer_on=card)["by_customer"]["total"], count, card)

    def test_purchase_orders_and_bills(self):
        for card, count in get_purchase_order_summary()["purchase_orders_page"].items():
            self.assertEqual(get_purchase_order_summary(count_by_supplier_on=card)["by_supplier"]["total"], count, card)
        for card, v in get_supplier_bill_status_summary()["supplier_bills_page"].items():
            self.assertEqual(get_supplier_bill_status_summary(count_by_supplier_on=card)["by_supplier"]["total"], v["count"], card)

    def test_mes_jobs_by_account(self):
        for status in (None, "On Hold", "QC"):
            r = get_mes_production_and_wip_summary(status=status, count_by_account=True)
            self.assertEqual(r["by_account"]["total"], r["total_matching_projects"], status)


if __name__ == "__main__":
    unittest.main()
