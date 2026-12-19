# currencymaster (MAKE (ERP))

Data entity `currencymaster` in the MAKE (ERP) application. Defined in `models/CurrencyMasterModel.js`. 13 fields.

Summary: Supported actions: convertAmount; deleteCurrency; ======================================================================; getCurrencyById; Sync invoice to Zoho Books after approval Maps local invoice data to Z; upsertCurrency. Shown in the UI by: CurrencyMaster (inside App); CurrencyMasterForm (inside App).

## currencymaster (MAKE (ERP)) - fields

| Field | Shown in the UI as | Type | Meaning | Notes |
| --- | --- | --- | --- | --- |
| currency_id |  | String |  | required |
| currency_code | Currency Code *: | String |  | required |
| currency_name | Currency Name *: | String |  | required |
| currency_name_formatted | Formatted Name: | String |  | required |
| currency_symbol | Currency Symbol *: | String |  | required |
| price_precision | Price Precision: | Number |  | required |
| currency_format | Currency Format: | String |  | required |
| exchange_rate |  | Number |  | required |
| effective_date |  | String |  |  |
| auto_exchange_rate_enabled |  | Boolean |  | required |
| isActive |  | Boolean |  |  |
| zohoSyncStatus |  | String |  | one of: pending, synced, failed |
| lastZohoSync |  | Date |  |  |

## currencymaster (MAKE (ERP)) - statuses and allowed values

- zohoSyncStatus: pending, synced, failed

## currencymaster (MAKE (ERP)) - API endpoints

| Method | Path | Handler | Permission | File |
| --- | --- | --- | --- | --- |
| GET | /masters/currencies | getAllCurrencies |  | routes/admin/adminMastersRoutes.js |
| GET | /masters/currencies/:id | getCurrencyById |  | routes/admin/adminMastersRoutes.js |
| POST | /masters/currencies | upsertCurrency |  | routes/admin/adminMastersRoutes.js |
| PUT | /masters/currencies/:id | upsertCurrency |  | routes/admin/adminMastersRoutes.js |
| DELETE | /masters/currencies/:id | deleteCurrency |  | routes/admin/adminMastersRoutes.js |
| POST | /masters/sync-currencies-zoho | syncCurrenciesFromZoho |  | routes/admin/adminMastersRoutes.js |

## currencymaster (MAKE (ERP)) - backend logic

- `convertAmount` (Services/ZohoBillSyncService.js)
- `deleteCurrency` (controllers/admin/mastersController.js)
- `getAllCurrencies` (controllers/admin/mastersController.js): ============================================================================= CURRENCY MASTER CONTROLLERS =============================================================================
- `getCurrencyById` (controllers/admin/mastersController.js)
- `syncCurrenciesFromZoho` (Services/ZohoIntegrationService.js): ============================================================================= CURRENCY MASTER SYNC =============================================================================
- `syncInvoiceToZoho` (Services/ZohoBillSyncService.js): Sync invoice to Zoho Books after approval Maps local invoice data to Zoho invoice structure @param {String} invoiceId - Local invoice MongoDB ID @returns {Object} { success, zoho_invoice_id, error }
- `upsertCurrency` (controllers/admin/mastersController.js)

## currencymaster (MAKE (ERP)) - screens and UI

- `Admin/Masters/CurrencyMaster.js` - shown inside: App.js
- `Admin/Masters/CurrencyMasterForm.js` - shown inside: App.js
