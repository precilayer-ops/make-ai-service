# Customer Side of MAKE (`8xp_ndcs_make_frontend` + `8xp_ndcs_make_backend`)

> **Source Basis:** 100% code-verified against `8xp_ndcs_make_frontend/src/App.js` and `8xp_ndcs_make_backend` (`routes/UserRoute.js`, `routes/commonRoute.js`, `controllers/user/index.js`, `controllers/afterlogin/index.js`, `controllers/commanController.js`).

## 1. Customer-Facing Frontend Routes
* **Public:** `/`, `/create-instant-quotation`, `/create-instant-quotation/:quoteId`, `/create-instant-quotation-iframe`, `/login`, `/:id/verifyEmail`, `/knowledge`, `/privacy-policy`, `/terms-of-service`, `/Sustainability-CSR`, `/projects/*`.
* **Authenticated (`PrivateRoute`):**
  * Dashboards: `/dashboard`, `/dashboard/option`, `/dashboard/option-one`, `/project-name`
  * Quotes: `/saved-quote`, `/quote-versions/:RefId`
  * Checkout/Pay: `/get-instant-quote/checkout/:_id`, `/payments/:_id`, `/payment-success/:sessionId`, `/payment-cancelled`
  * Orders & Profile: `/my-orders`, `/order-details/:_id`, `/profile`

## 2. Core Customer Flows
1. **Quote Upload & Pricing:** `POST /comman/save-quote`, `POST /comman/update-quote/:id` → `commanController.createQuotation`.
   * Writes `QouteCounterModel` (`autoval`), `master_part_data_cncs` / `master_parts_data_threeds`, and `quotes`.
   * Sets `isLogged`, `isSent` (`isNDCS ? false : !isPriceHide`), `isManualReviewRequiredAutomatedProcess`, `followers: [userId]`, `currencySnapshot`.
   * Incremental uploads: `/comman/upload-twoD-file`, `/comman/upload-threeD-file`, `/comman/delete-twoD-file`.
2. **Quote Lifecycle:** `GET /fetch-quote-for-parameters` (tabs: `inprogress`, `ready-to-order`, `submit-target-cost`, `completed`, `cancelled`), `PUT /submit-target-cost/:id`, `PUT /comman/cancel-quote`, `PUT /comman/move-quote-to-progress`.
3. **PO Checkout (`POST /create/checkout` → `newCheckout`):**
   * Creates `checkouts` (`RefId: "S" + quote.RefId + " V-" + version`, `status: "succeed"`, `currencySnapshot`, optional `mesIntegration` if `enableSalesOrderMesIntegration === true`).
   * Updates `quotes`: clears payment links, sets `myorders: true, isSent: true`.
4. **Stripe Checkout (`POST /customer/payment-method/succeeded` → `handleStripeEvent`):**
   * Logs raw event in `stripeevents`, creates `checkouts` + `transactions`, sets `quotes.myorders = true`.
   * On `charge.refunded`: sets `checkouts.isCancelled = true, status: "refunded"`, `transactions.status = "refunded"`.
5. **Orders, Invoices, Issues & Feedback:**
   * `GET /fetch-orders-for-parameters` buckets orders into `inprogress`, `invoiced`, `completed`, `cancelled`.
   * `GET /comman/get-invoices-for-sales-order/:orderId`, PDF downloads (`invoice`, `cert-of-conformance`, `delivery-docket`, `packaging-slip`).
   * `POST /submitRaiseIssue`: creates `issues` doc and sets **`checkouts.isCompleted = false`**.
   * `POST /submit-feed-back` / `PUT /order-rating`: updates ratings on `checkouts`.

## 3. Verified Code Quirks & Parity Gaps
* **`adminOwnerId` is NOT copied** from `quotes` to `checkouts` in either PO checkout (`newCheckout`) or Stripe checkout (`handleStripeEvent`).
* **Stripe vs PO checkout gaps:** Stripe checkout skips `currencySnapshot`, `tax2`, `quotes.isSent = true`, expiring payment links, and `pushSalesOrderToMes`.
* **`fetchQuotesForParameters` bug:** omits `updatedAt` in projection, so the 45-day quote expiry/archive check never triggers.
* **`createQuotation` version bug:** when `updateOption == 'new'`, it mutates the existing quote document before cloning it into the new version.
* **Security note:** `/customer/payment-*`, `/submit-target-cost/:id`, `/comman/upload-twoD-file`, `/comman/upload-threeD-file`, and `/comman/delete-twoD-file` lack `checkIfUser` middleware.
