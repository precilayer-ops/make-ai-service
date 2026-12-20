import unittest

from services.mes_tools import normalize_status, project_query_clauses


class StatusWords(unittest.TestCase):
    def test_loose_words_map_to_real_statuses(self):
        self.assertEqual(normalize_status("Production"), ["In Production"])
        self.assertEqual(normalize_status("InQC"), ["In QC", "QC"])
        self.assertEqual(normalize_status("programming"), ["In Programming"])
        self.assertEqual(normalize_status("waiting for programming"), ["In Programming"])
        self.assertEqual(normalize_status("on hold"), ["On Hold"])
        self.assertEqual(normalize_status("Ready for production"), ["Ready for Production"])
        self.assertEqual(normalize_status("dispatched"), ["Dispatched"])

    def test_open_means_everything_the_tracker_counts_as_active(self):
        active = normalize_status("open")
        self.assertIn("Unplanned", active)
        self.assertIn("In Production", active)
        self.assertNotIn("Dispatched", active)
        self.assertNotIn("Cancelled", active)
        self.assertEqual(normalize_status("active"), active)

    def test_exact_status_and_blank(self):
        self.assertEqual(normalize_status("In QC"), ["In QC"])
        self.assertEqual(normalize_status(""), [])
        self.assertEqual(normalize_status(None), [])


class MakeReferences(unittest.TestCase):
    def _fields(self, q):
        return [next(iter(c)) for c in project_query_clauses(q)]

    def test_make_order_reference_also_matches_project_code_and_erp_order(self):
        clauses = project_query_clauses("S1003BA V-0")
        text = str(clauses)
        self.assertIn("^1003BA-", text)
        self.assertIn("erpSalesOrderId", text)

    def test_plain_project_code_matches_the_project_prefix(self):
        self.assertIn("^1003BA-", str(project_query_clauses("1003BA")))

    def test_ordinary_text_gets_no_prefix_rule(self):
        self.assertNotIn("^", str(project_query_clauses("bracket")))


if __name__ == "__main__":
    unittest.main()
