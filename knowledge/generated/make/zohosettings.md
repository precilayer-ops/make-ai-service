# ZohoSettings (MAKE (ERP))

Data entity `ZohoSettings` in the MAKE (ERP) application. Defined in `models/ZohoSettingsModel.js`. 5 fields.

Summary: Supported actions: _resolveZohoTaxContext; Create a bill draft in Zoho Books; Create an invoice draft in Zoho Books; getZohoDefaults; Handle Zoho Books invoice deleted webhook This is triggered when an in; Handle Zoho Books invoice updated webhook This is triggered when an in; parseFlag; Pre-flight validation before invoice approval.

## ZohoSettings (MAKE (ERP)) - fields

| Field | Shown in the UI as | Type | Meaning | Notes |
| --- | --- | --- | --- | --- |
| billAccountId |  | String |  |  |
| fallbackTaxId |  | String |  |  |
| fallbackTaxName |  | String |  |  |
| invoiceIntegrationEnabled | Enable invoice integration | Boolean |  |  |
| billIntegrationEnabled | Enable supplier bill integration | Boolean |  |  |

## ZohoSettings (MAKE (ERP)) - API endpoints

| Method | Path | Handler | Permission | File |
| --- | --- | --- | --- | --- |
| GET | /api/v2/admin/zoho/defaults | getZohoDefaults |  | routes/admin/AdminV2Route.js |
| POST | /webhooks/zoho/invoice-updated | handleInvoiceUpdated |  | routes/webhooks.js |
| POST | /webhooks/zoho/invoice-deleted | handleInvoiceDeleted |  | routes/webhooks.js |
| POST | /api/v2/zoho/sync-bill | syncBillToZoho |  | routes/zohoRoutes.js |

## ZohoSettings (MAKE (ERP)) - backend logic

- `_resolveZohoTaxContext` (Services/ZohoBillSyncService.js)
- `createBillDraftInZoho` (Services/ZohoIntegrationService.js): Create a bill draft in Zoho Books @param {Object} billData - Bill data with lineItems @returns {Object} { success, zoho_bill_id, error }
- `createInvoiceDraftInZoho` (Services/ZohoIntegrationService.js): Create an invoice draft in Zoho Books @param {Object} invoiceData - Invoice data with lineItems @returns {Object} { success, zoho_invoice_id, error }
- `getZohoDefaults` (controllers/admin/zohoController.js)
- `handleInvoiceDeleted` (controllers/webhooks/ZohoWebhookController.js): Handle Zoho Books invoice deleted webhook This is triggered when an invoice is deleted in Zoho Books
- `handleInvoiceUpdated` (controllers/webhooks/ZohoWebhookController.js): Handle Zoho Books invoice updated webhook This is triggered when an invoice is updated in Zoho Books (e.g., paid, sent, etc.)
- `parseFlag` (controllers/admin/zohoController.js)
- `preflightZohoSync` (Services/ZohoBillSyncService.js): Pre-flight validation before invoice approval. Returns a list of configuration issues that would cause Zoho sync to fail. @param {String} invoiceId @returns {{ canSync: boolean, disabled?: boolean, alreadySynced?: boolea
- `runZohoInvoiceRetryCycle` (cron/zohoSyncRetryScheduler.js)
- `syncBillToZoho` (Services/ZohoBillSyncService.js): Sync bill to Zoho Books (for sc_backend) Called from sc_backend via HTTP request to make_backend @param {Object} billPayload - Bill payload from sc_backend @returns {Object} { success, zoho_bill_id, error }
- `syncInvoiceToZoho` (Services/ZohoBillSyncService.js): Sync invoice to Zoho Books after approval Maps local invoice data to Zoho invoice structure @param {String} invoiceId - Local invoice MongoDB ID @returns {Object} { success, zoho_invoice_id, error }
- `verifyInternalSyncRequest` (routes/zohoRoutes.js)
