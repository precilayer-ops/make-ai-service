# MilestoneModal screen (MAKE (ERP))

User interface file `Admin/Orders/MilestoneModal.js` in the MAKE (ERP) application.
Shown inside: Order, PurchaseOrders.

## MilestoneModal screen (MAKE (ERP)) - buttons and actions

- **View Milestones** (handler `showModal`): opens a dialog or panel (isModalVisible); calls GET /api/v2/admin/sales-order/milestone/:param -> backend `getMilestones` (routes/admin/adminSalesOrdersRoutes.js)
- **Gantt** (handler `setViewMode`): changes what is shown on the screen (viewMode)
- **Table** (handler `setViewMode`): changes what is shown on the screen (viewMode)

## MilestoneModal screen (MAKE (ERP)) - data loaded

- GET /api/v2/admin/sales-order/milestone/:param
