"""Zoho invoice sync: the counts and failures the admin Zoho Integration page shows (zohoController getZohoIntegrationStatus)."""
import unittest

from services.analytics_tools import get_analytics_db, get_zoho_invoice_sync_status


class ZohoInvoiceSync(unittest.TestCase):
    def test_counts_and_failed_invoices_match_the_page_queries(self):
        invoices = get_analytics_db()["invoices"]
        r = get_zoho_invoice_sync_status(limit=50)
        self.assertEqual(r["invoice_sync"], {s: invoices.count_documents({"zoho_sync_status": s}) for s in ("pending", "synced", "failed")})
        want = invoices.find({"zoho_sync_status": "failed"}, {"invoiceNumber": 1}).sort("zoho_sync_last_retry_at", -1).limit(50)
        self.assertEqual([f["invoice"] for f in r["failed_invoices"]], [d.get("invoiceNumber") for d in want])


if __name__ == "__main__":
    unittest.main()
