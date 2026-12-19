# Module 3: Shipping Master, Generic Master & Organization Setup

> **Source Basis:** 100% code-verified against `8xp_ndcs_make_backend` and `8xp_ndcs_make_frontend`.

## 1. Shipping Master (`/admin/shipping-rates`)
* **Model:** `shipping_rates` (single document with `rowData[]` contiguous weight brackets starting at `0 kg`):
  * `order_min_weight_kgs`, `order_max_weight_kgs`
  * Fixed cost: `from_zone1_US_cost1`, `from_zone2_EU_UK_cost2`, `from_zone3_IN_MY_CH_cost3`
  * Per-kg cost: `from_zone1_US_per_kg_cost1`, `from_zone2_EU_UK_per_kg_cost2`, `from_zone3_IN_MY_CH_per_kg_cost3`
  * Lead times (days): `zone_1_lead_time`, `zone_2_lead_time`, `zone_3_lead_time`
* **APIs:** `POST /admin/sp/upsert` (`checkIfAdmin`), `GET /api/v2/common/masters/sp/get-all` (public).
* **Quote Formula (`commanController.js:3782-3792`, fallback weight `0.5 kg`):**
  * `shippingCharge1 = (weight × from_zone1_US_per_kg_cost1) + from_zone1_US_cost1`
  * `shippingCharge2 = (weight × from_zone2_EU_UK_per_kg_cost2) + from_zone2_EU_UK_cost2`
  * **Known bug:** `shippingCharge3` erroneously adds `from_zone2_EU_UK_cost2` instead of `from_zone3_IN_MY_CH_cost3`!
  * Total lead time emailed = `Math.floor(quote.leadTimeX + quote.shippingDaysX)`.
* **Invoices / Zoho:** Stored as `invoiceShippingCharge` and pushed to Zoho as a `"Shipping Charge"` line item.

---

## 2. Generic Master (`src/Admin/Sidebar.js:474-545`)
| Menu Label | Frontend Route | Collection | Permission Key |
| :--- | :--- | :--- | :--- |
| Certifications | `/admin/certificate` | `certifications` | `generic_certs` |
| Purchase order issues | `/admin/product-related-issues` | `purchaseorderissues` | `generic_po_issues` |
| Quality issues | `/admin/quality-related-issues` | `qualityrelatedissues` | `generic_quality_issues` |
| Email Tracking | `/admin/email-tracking` | `makeemails` | `generic_email_tracking` |
| Currency Master | `/admin/currency-master` | `currencymasters` | `generic_currency_master` |
| Currency Exchange Rates | `/admin/currency-exchange-rate` | `currencyexchangerates` (`openexchangerates.org`) | `generic_currency_rates` |
| HSN/SAC Master | `/admin/hsn-sac-master` | `hsnsacmodels` (`HSN` / `SAC`) | `generic_hsn_sac_master` |

* **Process-specific certs (NOT in Generic Master):** `cnc_certifications` (`/admin/cnc-certifications`), `threed_certifications` (`/admin/threeD-Certification`).
* **Unused / missing collections:** `bulkpricings` and `holes` are unused/orphan models; **`quotationnotetemplates` does NOT exist** in `8xp_ndcs_make_backend`.

---

## 3. Organization Setup (`/admin/organization-setup` & `/admin/organization-addresses`)
* **Model:** `organizationsetups` (`OrganizationModel.js`):
  * Identity/logos: `organizationLogo`, `organizationPdfLogo`, `organizationName`, `organizationPhone`, `organizationEmail`, `organizationAddress`, `organizationBankDetails`.
  * Currency: `organizationCurrency`, `organizationCurrencySymbol`.
  * TnC: `quotationTnc`, `salesOrderTnc`, `invoiceTnC`, `purchaseOrderTnc`. *(Known bug: `quotationNotes` is rendered/submitted by `OrganizationSetup.jsx`, but missing from `OrganizationModel.js`, so Mongoose drops it on save.)*
  * Feature flags: `enableSalesOrderMesIntegration` (checked in `controllers/user/index.js:973`), `enableAiServices` (read by `AiChatAssistant.jsx`).
  * Prefixes/counters: `supplierPrefix`, `supplierCounter`, `invoicePrefix` (default `"DLSI"`, used in invoice numbering).
* **Addresses:** Separate `organizationaddresses` collection (`type: 'billing' | 'shipping'`, `isDefault`).
* **Zoho Settings:** Separate `zohosettings` collection at `/admin/zoho-integration` (`billAccountId`, `fallbackTaxId`, `fallbackTaxName`, `invoiceIntegrationEnabled`, `billIntegrationEnabled`).
