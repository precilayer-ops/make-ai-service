# Module 4: Customer, Supplier, User & Zoho Integration

> **Source Basis:** 100% code-verified against `8xp_ndcs_make_backend` and `8xp_ndcs_sc_backend`.

## 1. Customer (`companies`)
* **Schema (`CompanyModel.js`):** `companyName` (unique), `domain` (unique), `suffix` (required, 2-char), `currency` (default `'USD'`), `paymentTerm`, `status`, `country`, `vatNumber`, `taxes`/`taxesLabel`, `taxes2`/`taxes2Label`, `zohoTaxId`, `zohoTax2Id`, `zohoCustomerId` (partial unique index for non-empty strings), `zohoBillingAddress`, `zohoShippingAddress`, `zohoGstTreatment`, `configurationStatus { isValid, missingFields, hasValidAddress, missingAddressFields }`.
* **Auto-Linking:** When a company is created (`createCompany`) or bulk-imported (`importCompaniesFromZoho`), all `users` whose email domain matches `company.domain` are automatically attached by setting `companySiteId` and `userCompanySite`.
* **Zoho Sync:** `POST /api/v2/admin/company/:id/zoho/relink` and `POST /api/v2/admin/masters/zoho/sync-company/:id`.

## 2. User (`users`), Roles (`roles`) & Sales Owner (`adminOwnerId`)
* **Users (`UserModel.js`):** `userType` (`'user' | 'admin'`), `accountStatus` (`'Active' | 'Inactive'`), `companySiteId → companies._id`, `roleId → roles._id`, `defaultUnit` (`'inch' | 'millimeter'`), `purchaseValueYearToDate`, `lastPoDate`.
* **Roles (`RoleModel.js`):** `{ name, permissions: Map<Number> (0=No Access, 1=Read, 2=Read/Write), isSystem }`. An `admin` with `roleId == null` is treated as **Super Admin** (`isSuperAdmin: true`).
* **Sales Owner (`adminOwnerId`):** Stored as **`String`** (`""` default) independently on:
  * `quotes` (updated across all versions of `RefId` via `changeQuoteAdminOwner`)
  * `checkouts` (via `changeSalesOrderAdminOwner`)
  * `invoices` (via `changeAdminOwnerInvoice`)
  * *(Note: On `dev`, checkout does NOT automatically copy `adminOwnerId` from `quotes` onto `checkouts`.)*

## 3. Supplier (`suppliercompanies`, `supplierusers`) & Procurement Chain
* **Supplier Company (`SupplierCompanyModel.js`):** `supplierRefId` (unique), `companyName` (unique), `zohoVendorId` (partial unique index), `currency`, `paymentTerm`, `status` (`'Active' | 'Inactive'`), `taxes`/`taxes2`, `configurationStatus`. Creating a supplier increments Make's `supplierCounter`.
* **Supplier User (`SupplierUserModel.js`):** `supplierId → suppliercompanies._id`, `userType` (`'user'|'admin'`), `role` (`'general'|'admin'`), `accountStatus` (`'Active'|'Inactive'`).
* **Exact Procurement Linking & Status Transitions:**
  1. `rfqoffers`: links to Make quote via `quotationId` & `quotationRefId`, `type` (`"rfq" | "offer" | null`), `rfqOfferStatus`, `adminOwnerId`.
  2. `supplierrfqoffers`: links `supplierId → suppliercompanies._id`, `rfqOfferId → rfqoffers._id`. `supplierRFQRefId = "${supplierRefId}-${quotationRefId}_${seq}"`. Initial status: `"Pending for Quotation"` (`rfq`) or `"Offer Pending Acceptance"` (`offer`).
  3. `purchaseorders`: links `supplierRfqOfferId → supplierrfqoffers._id`, `supplierId`, `salesOrderId`. Admin PO uses `pORefId: "S-" + supplierRFQRefId` (initial `status: "Draft"`); Offer PO uses `"S" + supplierRFQRefId` (`status: "Completed"`).
  4. `bills`: links `supplierId`, `purchaseOrderId → purchaseorders._id`, unique `supplierBillNumber`. Approving sets `isApproved: true, status: 'approved', dueDate` and triggers Zoho bill sync (unlike invoice approval, bill approval does **not** roll back on sync failure).

## 4. Zoho Integration (Both Backends)
* **Settings (`ZohoSettingsModel.js`):** `{ billAccountId, fallbackTaxId, fallbackTaxName, invoiceIntegrationEnabled, billIntegrationEnabled }` managed at `/api/v2/admin/zoho/defaults`. SC backend polls `/api/v2/zoho/integration-status` (60s cache, fail-safe `false`).
* **Multi-Region DC:** `NDCS_*` → EU, `8XPARTS_*` → COM, `PIPL_*` → IN.
* **Invoice Sync (Make):** Triggered on invoice approval; **rolls back** approval if Zoho sync fails. Preserves `erpInvoiceNumber`, overwrites `invoiceNumber = zohoInvoiceNumber`.
* **Bill Sync (SC → Make → Zoho):** SC POSTs to Make `/api/v2/zoho/sync-bill` with `x-internal-sync-token`.
* **Sync Status (`zoho_sync_status`):** `'pending' | 'synced' | 'failed' | 'deleted'` on both `invoices` and `bills`.
* **Retries:** `cron/zohoSyncRetryScheduler.js` (every 10 min, max 5 retries, linear backoff `10 * retryCount` min, batch 25). Make filters `isApproved: true`; SC does not.
* **Webhooks (`zohowebhookevents`):** HMAC-SHA256 via `x-zoho-webhook-signature`. Handles `invoice-updated`/`invoice-deleted` (Make) and `bill-updated`/`bill-deleted` (SC).
