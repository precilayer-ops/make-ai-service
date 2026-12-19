# Module 2: Analytics Dashboard, Spend Dashboard & Milestone Dashboard

> **Source Basis:** 100% code-verified against `8xp_ndcs_make_backend` and `8xp_ndcs_make_frontend`.

## Cross-Cutting Facts
* **RBAC enforcement:** All 3 dashboards enforce RBAC (`dashboard_analytics`, `dashboard_spend`, `dashboard_milestone`) **only on the frontend** via `PermissionsRouteGuard`. Make backend routes check `checkIfAdmin` only.
* **Currency conversion:** Make backend analytics/spend/GP endpoints perform **NO currency conversion** — raw values are summed and formatted with `organizationCurrency` on the frontend.

---

## 1. Analytics Dashboard (`/admin`)
* **Frontend:** `src/Admin/AdminDashboardNew.jsx` (`dashboard_analytics`).
  * Make API: `GET /admin/get-dashboard-data-make` → `controllers/admin/index.js` (`fetchDashboardDataForMake`).
  * SC API: `GET ${supplierBaseUrl}/admin/get-dashboard-data-supplier`.
* **Collections Queried:** `quotes`, `checkouts`, `issues`, `invoices`.
* **Key Filters & Buckets:**
  * **Quotes:** Groups by `RefId` taking `$max: "$version"`, filters `{ isLogged: true }` (NO `isSent` filter), date filter on **`quoteCreatedAt`**.
  * **Sales Orders (`checkouts`):** `{ status: { $nin: ["cancelled", "refunded"] } }`, date filter on **`createdAt`**.
    * `localCompletedOrder`: `isCompleted` and no open issue (`!issue.isIssueClosed`).
    * `localIssuesOrders`: any issue with `!isIssueClosed`.
  * **Invoices:** In-memory filter on `createdAt`; buckets: `draft`, `approved`, `shipment-notified`, `sent`, `paid`.
* **Verified Bugs in `fetchDashboardDataForMake`:**
  * `$project` omits `updatedAt` and `quotationSentDate`, so the 45-day active-quote cutoff is a no-op and `quotationCount` is always `0`.
  * `salesOrders` lead time averages `completedOn - createdAt` across **all** sales orders, not only completed ones.

---

## 2. Spend Dashboard (`/admin/spend-dashboard`)
* **Frontend:** `src/Admin/SpendDashboard/SpendDashboard.jsx` (`dashboard_spend`).
* **Make APIs:**
  1. `GET /admin/ytd-spend` (`getYtdSpendData`) — `checkouts` (`status: { $nin: ["cancelled", "refunded"] }`, `createdAt`).
  2. `GET /admin/sales-conversion` (`getYtdConversionData`) — `quotes` (`{ isLogged: true, isSent: true }`, **`quoteCreatedAt`**, **all versions — NOT deduplicated by `RefId`!**) & `checkouts`.
  3. `GET /admin/ytd-quotes-mapping` (`getYtdQuotesMapping`).
  4. `GET /admin/process-timing` (`getProcessTimingData`) — `quotes` (`avgQuoteSentDays`) & `invoices` (`avgInvoicePaidDays`).
  5. `GET /api/v2/admin/sales-order/gp-analysis` (`getGpAnalysisData`, Redis cached `300s`) — `checkouts` + `sales_order_expenses` (`EXTERNAL_PROCESS`, `LOGISTICS`).
* **SC APIs (called by FE):** `GET /admin/ytd-spend`, `GET /admin/process-timing`, `POST /admin/fetch-attach-purchase-orders`.
* **KPI Formulas:**
  * `conversionRate = totalQuotes > 0 ? (totalOrders / totalQuotes) × 100 : 0` (by currency value, NOT count).
  * `avgOrderValue = totalOrders > 0 ? totalSpendExTax / totalOrders : 0`.
  * `totalCost = poVal + extProcessVal + logisticsVal`; `gp = soVal - totalCost`; `gpPct = soVal > 0 ? (gp / soVal) × 100 : 0`.

---

## 3. Milestone Dashboard (`/admin/milestone-dashboard`)
* **Frontend:** `src/Admin/MilestoneAnalyticsDashboard.jsx` (`dashboard_milestone`).
* **API:** `GET /api/v2/admin/sales-order/milestones/analytics` → `helpers/milestoneHelper.js` (`getMilestoneAnalytics`).
* **Collections Queried:** `milestones` + `$lookup` → `checkouts` (`salesOrderId → _id`).
* **Date Filter:** Filters on **`milestones.endDate`** (NOT `createdAt`!).
* **KPIs (`$facet`):** `total`, `completed` (`status == "Completed"`), `active` (`"Active"`), `cancelled` (`"Cancelled"`), `critical` (`criticality == "Critical"`), `overdue` (`status == "Active" && endDate < now`), `upcomingDeliverables` (top 10), `overdueMilestones` (top 10), `trends` (by `completionDate` month), `criticalityBreakdown`, `timelineData` (top 20 active). **No on-time % metric exists.**
