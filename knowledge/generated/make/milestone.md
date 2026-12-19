# milestone (MAKE (ERP))

Data entity `milestone` in the MAKE (ERP) application. Defined in `models/MilestoneModel.js`. 9 fields.

Summary: Supported actions: Add Milestone; Cancel Milestone (Sets status to Cancelled); Complete Milestone (Sets status to Completed); Delete Milestone; Edit Milestone; Fetches milestone analytics including summary counts, upcoming/overdue; Fetches all milestones for a given Sales Order (Checkout) ID and sorts. criticality can be Low, Medium, High, Critical. status can be Active, Cancelled, Completed. Shown in the UI by: MilestoneAnalyticsDashboard (inside App); MilestoneFormModal (inside MilestoneSection, AdminCommentsSection); MilestoneGanttChart (inside MilestoneModal, MilestoneSection); MilestoneModal (inside Order, PurchaseOrders).

## milestone (MAKE (ERP)) - fields

| Field | Shown in the UI as | Type | Meaning | Notes |
| --- | --- | --- | --- | --- |
| salesOrderId |  | ObjectId |  | required; links to checkout |
| deliverable | Deliverable | String |  | required |
| startDate |  | Date |  |  |
| endDate | End Date | Date |  |  |
| criticality | Criticality | String |  | one of: Low, Medium, High, Critical |
| status | Status, Admin Status: | String |  | one of: Active, Cancelled, Completed |
| completionDate |  | Date |  |  |
| isShowToPo | Show to purchase order | Boolean |  |  |
| assignedEmail | Assigned To | String |  |  |

## milestone (MAKE (ERP)) - status changes

- `addMilestone` sets status to Active
- `cancelMilestone` sets status to Cancelled
- `completeMilestone` sets status to Completed
- `getMilestoneAnalytics` sets status to Completed / Active / Cancelled

## milestone (MAKE (ERP)) - statuses and allowed values

- criticality: Low, Medium, High, Critical
- status: Active, Cancelled, Completed

## milestone (MAKE (ERP)) - API endpoints

| Method | Path | Handler | Permission | File |
| --- | --- | --- | --- | --- |
| POST | /sales-order/milestone/add | addMilestone |  | routes/admin/adminSalesOrdersRoutes.js |
| PUT | /sales-order/milestone/edit/:id | editMilestone |  | routes/admin/adminSalesOrdersRoutes.js |
| DELETE | /sales-order/milestone/delete/:id | deleteMilestone |  | routes/admin/adminSalesOrdersRoutes.js |
| PATCH | /sales-order/milestone/cancel/:id | cancelMilestone |  | routes/admin/adminSalesOrdersRoutes.js |
| PATCH | /sales-order/milestone/complete/:id | completeMilestone |  | routes/admin/adminSalesOrdersRoutes.js |
| GET | /sales-order/milestone/:soId | getMilestones |  | routes/admin/adminSalesOrdersRoutes.js |
| GET | /sales-order/milestones/analytics | getMilestoneAnalyticsController |  | routes/admin/adminSalesOrdersRoutes.js |

## milestone (MAKE (ERP)) - backend logic

- `addMilestone` (controllers/admin/salesOrderController.js): Add Milestone
- `cancelMilestone` (controllers/admin/salesOrderController.js): Cancel Milestone (Sets status to Cancelled)
- `completeMilestone` (controllers/admin/salesOrderController.js): Complete Milestone (Sets status to Completed)
- `deleteMilestone` (controllers/admin/salesOrderController.js): Delete Milestone
- `editMilestone` (controllers/admin/salesOrderController.js): Edit Milestone
- `getMilestoneAnalytics` (helpers/milestoneHelper.js): Fetches milestone analytics including summary counts, upcoming/overdue lists, and trends. @param {Object} filters - Filter criteria (startDate, endDate, refId, purchaseOrderNumber, status, criticality) @returns {Promise<
- `getSortedMilestonesBySoId` (helpers/milestoneHelper.js): Fetches all milestones for a given Sales Order (Checkout) ID and sorts them by Created Date (Latest to Oldest) @param {String|mongoose.Types.ObjectId} soId - The Sales Order (Checkout) ID @returns {Promise<Array>} - Sort

## milestone (MAKE (ERP)) - screens and UI

- `Admin/MilestoneAnalyticsDashboard.jsx` - shown inside: App.js
- `Admin/Orders/MilestoneFormModal.jsx` - shown inside: Admin/Orders/MilestoneSection.js, components/AdminCommentsSection/AdminCommentsSection.jsx
- `Admin/Orders/MilestoneGanttChart.js` - shown inside: Admin/Orders/MilestoneModal.js, Admin/Orders/MilestoneSection.js
- `Admin/Orders/MilestoneModal.js` - shown inside: Admin/Orders/Order.js, Admin/Orders/PurchaseOrders.js
- `Admin/Orders/MilestoneSection.js` - shown inside: Admin/Orders/PurchaseOrderDetails.js, Admin/Orders/orderDetailsAdmin.js
