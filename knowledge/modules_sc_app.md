# Supply Chain (SC) Application (`8xp_ndcs_sc_backend` + `8xp_ndcs_sc_frontend`)

> **Source Basis:** 100% code-verified against `8xp_ndcs_sc_backend` and `8xp_ndcs_sc_frontend`.

## 1. Portals & Routes
* **`8xp_ndcs_sc_frontend` is strictly the Supplier Portal** (`userType == 'user'`). Admin SC UI lives inside `8xp_ndcs_make_frontend` calling `/admin/*` on `8xp_ndcs_sc_backend`.
* Supplier Portal routes: `/dashboard`, `/my-orders`, `/profile`, `/rfq-details/:id`, `/offer-details/:id`, `/offer-edit/:id`, `/order-details/:id`.
* Backend mounts: `/webhooks`, `/` (auth + supplier portal), `/admin`, `/common`, `/s3`.

## 2. Exact Workflows & Status Transitions
* **Supplier RFQ & Offer (`rfqoffers` → `supplierrfqoffers`):**
  * Admin creates `rfqoffers` (`type: "rfq" | "offer" | null`), then attaches supplier in `supplierrfqoffers` (`supplierRFQRefId: "${supplierRefId}-${quotationRefId}_${seq}"`, initial status `"Pending for Quotation"` or `"Offer Pending Acceptance"`).
  * Send sets `isReceived: true, receivedDate`, parent `rfqOfferStatus: "in-progress"`.
  * Supplier actions: Submit RFQ (`"Under Review"`), Decline RFQ (`"Declined"`), Decline Offer (`"Decline Offer"`, parent `"cancelled-offer"`), Counter-quote Offer (`"Under Review"`), Accept Offer (creates PO).
* **Purchase Orders (`purchaseorders`):**
  * Admin PO: `POST /admin/create-purchase-order` → `pORefId: "S-" + supplierRFQRefId`, initial `status: "Draft"`.
  * Approval: `POST /admin/approve-final-po` → `status: "Awaiting PO Acceptance"`.
  * Supplier accept: `PUT /common/accept-po` → `status: "Order Processing"` *(does not set `isPoAccepted: true`)*.
  * Shipping/delivery: `POST /admin/update-shipped-date` (`"Shipped"`), `POST /admin/update-delivery-date` (`"Delivered"`), `POST /admin/close-purchase-order` (`"Closed", isCompleted: true`), `PUT /admin/cancel-purchase-order` (`"Cancelled"`).
  * **Overdue logic:** uses latest `expectedShippingDates[].updateValue` (fallback: `poAcceptanceDate + leadTime days`) vs today.
* **Bills (`bills`) & Zoho Sync:**
  * Supplier creates via `POST /create-bill-for-po` (`status: "pending for approval"`, `billNumber: "${pORefId}-B-${n}"`).
  * Admin approves (`PUT /admin/approve-bill` → `isApproved: true, status: "approved"` + triggers Zoho bill sync; bill stays `approved` locally if sync fails) or rejects (`"rejected"`).
  * Remittance (`POST /admin/update-bill-remittance-date` → `isPaid: true, status: "paid"`); closes PO if all qty invoiced and all non-rejected bills paid.
  * Zoho webhooks: `POST /webhooks/zoho/bill-updated` & `bill-deleted`.
* **PO Issues (`poissues`):**
  * Schema FK is **`orderId`** (NOT `purchaseOrderId`), flag is **`isIssueClosed`** (`Boolean`, NO `status` string).
  * Opening forces PO `status: "Under Resolution", isCompleted: false`. Closing only sets `isIssueClosed: true`.

## 3. SC Dashboard Endpoints & Verified Bugs
* Endpoints: `GET /admin/get-dashboard-data-supplier`, `GET /admin/ytd-spend`, `GET /admin/process-timing` (alias `GET /admin/common/bill-timing` → `getBillTimingData`).
* **Critical bugs spotted:**
  * `fetchDashboardDataForSupplier` does `$lookup` `from: 'issues'` instead of `'poissues'` (`issuesForOrder` always `[]`).
  * `getYtdSpendData` & `getBillTimingData` cast `quoteIds` to `ObjectId` while `RfqOfferModel.quotationId` is a `String` (returns 0 docs when `quoteIds` passed).
  * `EsdTrackerData` counts completed/shipped/delivered POs as overdue; `poLeadTime` is always `0` (`deliveryDate` missing from `$project`).
  * `isPartSelected !== false` missing in bill/PO availability calculations.
  * `approveBill` writes `dueDate`, which is not in `BillSchema` (silently dropped).
  * `cancelRFQ` does hard delete (`findByIdAndDelete`/`deleteMany`) while passing `$set` as ignored options.
  * `handleAcceptPO` formats `updatedDate` instead of `updateValue` in email and omits `isPoAccepted: true`.
  * `ZohoWebhookController` `paid` status omits `status: "paid"` and PO auto-close.
