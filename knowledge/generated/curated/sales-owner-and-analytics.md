# Module: Sales Owner & Analytics Tracking

## Current Ownership State
- **Make Backend:** `adminOwnerId` (ref `User`, stored as String on `QuoteModel`/`CheckoutModel`) exists independently on `QuoteModel.js`, `CheckoutModel.js`, and `InvoiceModel.js`.
  - Update endpoints: `changeQuoteAdminOwner` (updates all versions for `RefId`), `changeSalesOrderAdminOwner`, `changeInvoiceAdminOwner` (`controllers/admin/index.js`).
  - **Missing on `dev`:** `CompanyModel.js` has no `defaultSalesOwnerId`; `controllers/user/index.js` checkout handlers (L1086, L2041) do not copy `findQuote.adminOwnerId` onto `CheckoutModel`.
  - **In progress (`plsw-83` PR #1300 / #1873 targeting `dev-pipl-deploy`):** Adds `UserModel.isSalesOwner` + `isDefaultSalesOwner` (auto-assigned on `QuoteModel.create` in `commanController.js` L4013/L4064), `CheckoutModel.projectOwnerId` (`POST /admin/change-sales-order-project-owner`, replacing `change-sales-order-admin-owner` in UI), and read-only Sales Owner / Project Owner displays on `AdminQuote.js`, `orderDetailsAdmin.js`, and `exportSalesOrders`. **Gaps noted in review:** Stripe checkout (`controllers/user/index.js` L2041) still omits `adminOwnerId`, `changeQuoteAdminOwner` clearing `""` doesn't clear `CheckoutModel.adminOwnerId` (leaving `quoteId?.adminOwnerId || order.adminOwnerId` pointing to old owner), and `Inactive` admins aren't prevented from keeping `isDefaultSalesOwner: true`.
- **SC Backend:** `adminOwnerId` exists on `RfqOfferModel`, `PurchaseOrderModel`, `BillModel` (used for supplier-side filtering/exports).
- **Frontend Tables:** `Admin Owner` column + filter exists on `Order.js`, `Quotes.js`, `RFQs.js`, `PurchaseOrders.js`, `CustomerInvoiceMaster.jsx`, `SupplierBillsMaster.jsx`. Not yet shown in `AdminQuote.js` or `orderDetailsAdmin.js` headers.

## Existing Analytics & Where to Plug In Sales Metrics
- **Main Conversion API:** `controllers/admin/index.js` &rarr; `getYtdConversionData` (L9617)
  - Currently aggregates **only** `{ isLogged: true, isSent: true }` (all versions, not unique `RefId`) and computes `byCustomer` and `byTechnology` by **currency value** only.
  - **Quick Plan (for RFQ count + conversion per salesperson):**
    1. Add `defaultSalesOwnerId` on `CompanyModel` + copy `adminOwnerId` from Quote &rarr; SO at checkout.
    2. Add `byOwner` grouping to `getYtdConversionData`: count unique `RefId` quotes (`isLogged: true`, splitting total received vs `isSent: true`) and converted `CheckoutModel` orders using `order.adminOwnerId || order.quoteId.adminOwnerId` for historical fallback.
    3. Add `"By Sales Owner"` tab alongside `By Customer` / `By Technology` in `SpendDashboard.jsx` (L87).
- **Related Capabilities Ready to Leverage Later:**
  - `QuoteModel.quotationOutcome` (`WON`, `HOLD`, `LOST` + reasons/remarks) via `updateQuotationOutcome`
  - `salesOrderExpenseController.getGpAnalysisData` (margin/GP% per owner)
  - `getProcessTimingData` (quote turnaround time per owner)
  - `cron/soPriorityReportScheduler.js` (already projects `adminOwnerId: 1` at L217)
  - `plsw-69` AI Assistant (`make-ai-service`) for natural-language reporting once `adminOwnerId` is consistently populated.
