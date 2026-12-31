"""A quotation's price breakdown adds up the way the ERP's own two calculations do, and says so when it does not."""
import unittest

from services.analytics_tools import _js_num, get_analytics_db, get_quotation_price_breakdown, get_quotation_values
from services import quote_price

try:
    get_analytics_db()["quotes"].estimated_document_count()
    _LIVE = True
except Exception:  # noqa: BLE001
    _LIVE = False

# 47GN's saved calculation: the calculator gave 3533.62 a piece, times 1.5.
CALCULATOR = {"cnc_qty": 1, "cnc_margin": 1.5, "cnc_roughing_cost1": 820.5993521, "cnc_setup_cost1": 50, "cnc_special_process_cost1": 100,
              "cnc_material_cost1": 1476.916938, "cnc_program_cost1": 100, "cnc_fixture_cost1": 500, "cnc_tooling_cost1": 262.1,
              "cnc_tolerance_factor": 1.5, "cnc_inspection_factor": 0.5, "cnc_surface_finish_cost1": 177.2214706, "cnc_unit_Cost1": 3533.6181}


class CostLines(unittest.TestCase):
    def test_the_calculator_lines_add_up_to_its_cost(self):
        lines, margin = quote_price.cnc_cost_lines(CALCULATOR, 1)
        self.assertAlmostEqual(sum(lines.values()), 3533.62, delta=0.03)
        self.assertEqual((margin, lines["tolerance and inspection"]), (1.5, 46.78))
        self.assertNotIn("threads", lines)  # a line that costs nothing is left out

    def test_shared_costs_are_spread_over_the_quantity(self):
        lines, _ = quote_price.cnc_cost_lines({**CALCULATOR, "cnc_qty": 10}, 1)
        self.assertEqual((lines["fixture"], lines["setup"]), (50, 50))  # one fixture for the lot, a setup for every piece

    def test_the_automatic_price_has_no_margin_and_names_its_minimum_charges(self):
        auto = {"cnc_qty": 4, "cnc_roughing_cost1": 100, "cnc_finishing_cost1": 100, "cnc_tolerance_factor": 10, "cnc_material_cost1": 50,
                "cnc_setup_cost1": 40, "cnc_program_cost1": 80, "cnc_unit_Cost1": 340}
        lines, margin = quote_price.cnc_cost_lines(auto, 1)
        self.assertEqual(lines, {"machining": 200, "tolerance": 20, "material": 50, "setup": 40, "programming": 20,
                                 "minimum finish and heat treatment charges": 10})
        self.assertEqual(margin, 0)

    def test_a_price_the_lines_cannot_explain_is_said_so(self):
        part = {"price1": 5300.43, "Qty": 1}
        self.assertNotIn("note", quote_price._part(part, CALCULATOR, None, 1))
        by_hand = quote_price._part({**part, "price1": 100}, CALCULATOR, None, 1)["note"]
        self.assertIn("not the calculated price", by_hand)
        self.assertIn("do not suggest a reason", by_hand)
        self.assertIn("quantity 1, not 5", quote_price._part({**part, "Qty": 5}, CALCULATOR, None, 1)["note"])
        self.assertIn("do not add up", quote_price._part(part, {**CALCULATOR, "cnc_material_cost1": 9}, None, 1)["note"])
        self.assertIn("No price calculation", quote_price._part(part, None, None, 1)["note"])

    def test_a_price_calculated_for_another_material_is_said_so(self):
        part, saved = {"price1": 5300.43, "Qty": 1}, {**CALCULATOR, "cnc_material_grade": "Aluminum-AL 6061", "cnc_surface_finish": "As Machined "}
        same = quote_price._part(part, saved, None, 1, {"material": "Aluminum - AL 6061", "finish": "As Machined"})
        self.assertEqual((same["material"], "note" in same), ("Aluminum - AL 6061", False))
        changed = quote_price._part(part, saved, None, 1, {"material": "Brass - C260"})
        self.assertEqual((changed["material"], "finish" in changed), ("Brass - C260", False))  # the page shows no finish either
        self.assertIn("calculated for material Aluminum-AL 6061, but the quotation now has Brass - C260", changed["note"])
        self.assertIn("none is for Brass - C260", changed["note"])
        self.assertEqual(quote_price._part(part, saved, None, 1)["material"], "Aluminum-AL 6061")  # an old line that names none


class TaxLines(unittest.TestCase):
    def test_each_tax_is_given_with_its_own_rate(self):
        quote = {"shippingCharge1": 50, "shippingTax1": 18, "shippingTax2": 28, "partsData": [
            {"price1": 100, "Qty": 2, "tax1": "12", "tax2": "28"}, {"price1": 300, "Qty": 1, "tax1": "12", "tax2": "0"}]}
        self.assertEqual(quote_price.tax_lines(quote, 1, ["CGST", "SGST"]), [
            {"tax": "CGST", "rate_percent": 12, "amount": 60}, {"tax": "CGST", "rate_percent": 18, "amount": 9},
            {"tax": "SGST", "rate_percent": 28, "amount": 70}])
        self.assertEqual(len(quote_price.tax_lines(quote, 1, ["CGST"])), 2)  # a customer with one tax
        self.assertEqual(quote_price.tax_lines({}, 1, ["CGST"]), [])


@unittest.skipUnless(_LIVE, "database not available")
class LiveQuotes(unittest.TestCase):
    def test_the_totals_are_the_quotations_pages(self):
        for row in get_quotation_values(limit=8)["quotations"]:
            breakdown = get_quotation_price_breakdown(row["quotation"], version=row["version"])
            got = breakdown["totals_by_option"]
            in_order = [got[option]["total"] for option in breakdown["priced_options_cheapest_first"]]
            self.assertEqual(in_order, sorted(t["total"] for t in got.values() if not isinstance(t, str)), row["quotation"])
            for option in ("rapid", "standard", "economy"):
                total = got[option.upper()]
                self.assertEqual(total if isinstance(total, str) else total["total"], row[option] or "not priced", row["quotation"])
                if not isinstance(total, str):
                    self.assertAlmostEqual(sum(t["amount"] for t in total["tax_lines"]), total["tax"], delta=0.05, msg=row["quotation"])

    def test_most_saved_calculations_are_explained_in_full(self):
        """The two formulas are the ERP's: if it changes one, the lines stop adding up."""
        saved = list(get_analytics_db()["master_part_data_cncs"].find({"cnc_unit_Cost1": {"$gt": 0}}).sort("_id", -1).limit(200))
        off = [m["_id"] for m in saved if abs(sum(quote_price.cnc_cost_lines(m, 1)[0].values()) - _js_num(m["cnc_unit_Cost1"])) > 0.5]
        self.assertLess(len(off), len(saved) * 0.1, off[:5])

    def test_a_quotation_with_priced_parts_is_never_called_not_priced(self):
        """Its saved total can be 0; its own page adds up the parts."""
        quote = get_analytics_db()["quotes"].find_one({"price1": 0, "partsData.price1": {"$gt": 0}})
        if not quote:
            self.skipTest("no such quotation in this database")
        rapid = get_quotation_price_breakdown(f"{quote['RefId']}-V-{quote['version']}")["totals_by_option"]["RAPID"]
        self.assertGreater(rapid["parts"], 0)

    def test_versions(self):
        quote = get_analytics_db()["quotes"].find_one({"version": 1}, {"RefId": 1})
        self.assertEqual(get_quotation_price_breakdown(f"{quote['RefId']}-V-0")["version"], 0)
        self.assertIn("no version 99", get_quotation_price_breakdown(quote["RefId"], version=99)["note"])
        self.assertFalse(get_quotation_price_breakdown("999999ZZ")["found"])


if __name__ == "__main__":
    unittest.main()
