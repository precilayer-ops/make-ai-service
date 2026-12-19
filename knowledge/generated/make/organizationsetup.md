# organizationSetup (MAKE (ERP))

Data entity `organizationSetup` in the MAKE (ERP) application. Defined in `models/OrganizationModel.js`. 18 fields.

Summary: Supported actions: addUpdateOrganizationData; deleteOrganizationLogo; Fetch exchange rates from Open Exchange Rates API and store in databas; getOrganizationDetails; getSupplierCounter; incrementSupplierCounter; Sync bill to Zoho Books (for sc_backend) Called from sc_backend via HT; Sync invoice to Zoho Books after approval Maps local invoice data to Z. Shown in the UI by: OrganizationSetup (inside App).

## organizationSetup (MAKE (ERP)) - fields

| Field | Shown in the UI as | Type | Meaning | Notes |
| --- | --- | --- | --- | --- |
| organizationLogo |  | String |  |  |
| organizationPdfLogo |  | String |  |  |
| organizationName |  | String |  |  |
| organizationAddress |  | String |  |  |
| organizationBankDetails |  | String |  |  |
| organizationPhone |  | String |  |  |
| organizationEmail |  | String |  |  |
| organizationCurrency |  | String |  |  |
| organizationCurrencySymbol |  | String |  |  |
| quotationTnc |  | String |  |  |
| salesOrderTnc |  | String |  |  |
| invoiceTnC |  | String |  |  |
| purchaseOrderTnc |  | String |  |  |
| enableSalesOrderMesIntegration |  | Boolean |  |  |
| enableAiServices |  | Boolean |  |  |
| supplierPrefix |  | String |  |  |
| supplierCounter |  | Number |  |  |
| invoicePrefix |  | String |  |  |

## organizationSetup (MAKE (ERP)) - API endpoints

| Method | Path | Handler | Permission | File |
| --- | --- | --- | --- | --- |
| POST | /masters/organization | addUpdateOrganizationData |  | routes/admin/adminMastersRoutes.js |
| GET | /masters/increment-supplier-counter-organization | incrementSupplierCounter |  | routes/admin/adminMastersRoutes.js |
| DELETE | /masters/organization-logo | deleteOrganizationLogo |  | routes/admin/adminMastersRoutes.js |
| GET | /comman/get-organization-details | getOrganizationDetails |  | routes/commonRoute.js |
| POST | /api/v2/zoho/sync-bill | syncBillToZoho |  | routes/zohoRoutes.js |

## organizationSetup (MAKE (ERP)) - backend logic

- `addUpdateOrganizationData` (controllers/admin/mastersController.js)
- `deleteOrganizationLogo` (controllers/admin/mastersController.js)
- `fetchAndStoreExchangeRates` (Services/ExchangeRateSyncService.js): Fetch exchange rates from Open Exchange Rates API and store in database This job runs once a day (typically at midnight)
- `getOrganizationDetails` (Services/OrganizationServices.js)
- `getSupplierCounter` (Services/OrganizationServices.js)
- `incrementSupplierCounter` (controllers/admin/mastersController.js)
- `syncBillToZoho` (Services/ZohoBillSyncService.js): Sync bill to Zoho Books (for sc_backend) Called from sc_backend via HTTP request to make_backend @param {Object} billPayload - Bill payload from sc_backend @returns {Object} { success, zoho_bill_id, error }
- `syncInvoiceToZoho` (Services/ZohoBillSyncService.js): Sync invoice to Zoho Books after approval Maps local invoice data to Zoho invoice structure @param {String} invoiceId - Local invoice MongoDB ID @returns {Object} { success, zoho_invoice_id, error }

## organizationSetup (MAKE (ERP)) - screens and UI

- `Admin/OrganizationSetup/OrganizationSetup.jsx` - shown inside: App.js
