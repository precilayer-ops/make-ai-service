# Module: Supplier Masters & RFQs (PLSW-66, PR #1856 / #610)

## Key Files
- **Frontend:**
  - `8xp_ndcs_make_frontend/src/Admin/Users/AddSupplierCompany.js`
  - `8xp_ndcs_make_frontend/src/Admin/Orders/OffersDetails.js`, `RFQDetails.js`
  - `8xp_ndcs_make_frontend/src/utils/actions/supplierActions.js` (`createSupplierRFQ`)
- **SC Backend:**
  - `8xp_ndcs_sc_backend/controllers/admin/index.js` (`createSupplierCompany`, `updateSupplierCompany`, `createRFQ`, `createSupplierRFQ`, `createPurchaseOrder`)
  - `8xp_ndcs_sc_backend/controllers/afterLogin/index.js` (`createPurchaseOfferOrder`, `createPurchaseOrderOffer`)
  - `8xp_ndcs_sc_backend/helpers/helper.js` (`createCurrencySnapshot`)

## Key Behavior
- Supplier `currency` is strictly required in UI (`AddSupplierCompany.js`) and SC backend (`createSupplierCompany`, `updateSupplierCompany`).
- `createCurrencySnapshot(currency)` throws immediately if currency is missing instead of calling Make backend with `undefined`.
- `createSupplierRFQ` lets Axios errors reject cleanly (removed swallowing `catch`) so `OffersDetails.js` and `RFQDetails.js` display `err?.response?.data?.message || err.message`.
- `AddSupplierCompany.js` explicitly validates `!response?.data?.data?.status` on supplier update responses before treating HTTP 200 wrapper payloads as success.

## Reference ID Generation (`quotationRefId`, `supplierRFQRefId`, `pORefId`)
- **`quotationRefId`** (`8xp_ndcs_make_frontend/src/Admin/Orders/AdminQuote.js` L2743): Set on parent `RfqOfferModel` creation (`createRFQ`) as `` `${selectedQuote.RefId}-V-${selectedQuote.version}` `` (e.g., `4622ME-V-0`).
- **`supplierRFQRefId`** (`8xp_ndcs_sc_backend/controllers/admin/index.js` `createSupplierRFQ` L2979–L2997, `plsw-41` commit `a798653` / PR #582): Appends `_${nextSequence}` **at Supplier RFQ/Offer creation time** (not during PO creation) so the same supplier can be added multiple times (`RFQDetails.js` `handleAddSupplier` L1308–L1320, PR #1778):
  - Queries all `SupplierRFQModel` records for the same `rfqOfferId` (across all suppliers, not scoped to `supplierId`).
  - Parses trailing `_(\d+)$` into `maxSequence` and computes `nextSequence = Math.max(maxSequence, existingSupplierRFQs.length) + 1`.
  - Formats `` `${supplierData.supplierRefId.trim()}-${rfqResponse.quotationRefId.trim()}_${nextSequence}` `` (e.g., `DLS-169-4622ME-V-0_2`).
- **`pORefId`** (PO creation does **not** append `_(number)`; it prepends `S-` or `S` to `supplierRFQRefId`):
  - Admin RFQ PO (`8xp_ndcs_sc_backend/controllers/admin/index.js` `createPurchaseOrder` L1946): `` `S-${supplierRFQData.supplierRFQRefId.trim()}` `` (e.g., `S-DLS-169-4622ME-V-0_2`).
  - Offer PO (`8xp_ndcs_sc_backend/controllers/afterLogin/index.js` `createPurchaseOfferOrder` L1686, `createPurchaseOrderOffer` L1789): `` `S${supplierRFQData.supplierRFQRefId}` `` (no hyphen after `S`).

## Selected-Parts (`isPartSelected !== false`) PO Status & Order Count Rules
- When new parts are added to an RFQ that already has a PO (`controllers/admin/index.js` `updateRFQPartsData` L1374–L1381), those parts are pushed with `isPartSelected: false`.
- Any PO invoicing/status/count calculation (`getOrderForSupplierNew`, `createBillForPurchaseOrder`, `fetchFilteredPOs`, `updateRemittanceDateForBill`, `exportPurchaseOrders`, `ZohoWebhookController.calculatePurchaseOrderAvailability`) must:
  1. Filter `partsData` by `part?.isPartSelected !== false`, **and** guard against an empty selected-parts list (`selectedParts.length > 0`) before running `.every(...)` — otherwise `[].every(...) === true` falsely marks POs `"Shipped"` / `"Closed"` or counts `"Closed"` POs as `"Billed Orders"`.
  2. Ignore bill lines whose `partItemId` is not present in the selected-parts availability map (`!(partId in baseline)`), otherwise subtracting `shippedQty` produces `NaN` (`updateRemittanceDateForBill`) or negative balances that break `Math.abs(qty) <= 0.0001` (`ZohoWebhookController`) and revert `"Shipped"` POs back to `"Order Processing"`.
