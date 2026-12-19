# MilestoneSection screen (MAKE (ERP))

User interface file `Admin/Orders/MilestoneSection.js` in the MAKE (ERP) application.
Shown inside: PurchaseOrderDetails, orderDetailsAdmin.
Works with data: checkout, milestone.

## MilestoneSection screen (MAKE (ERP)) - buttons and actions

- **Table View** (handler `setViewMode`): changes what is shown on the screen (viewMode)
- **Gantt Chart View** (handler `setViewMode`): changes what is shown on the screen (viewMode)
- **Add Milestone** (handler `handleShowModal`): opens MilestoneFormModal
- **Complete Milestone** (handler `handleCompleteMilestone`): asks first: "Complete Milestone"; calls PATCH /api/v2/admin/sales-order/milestone/complete/:param -> backend `completeMilestone` (routes/admin/adminSalesOrdersRoutes.js): saves changes to milestone; sets status to Completed; can reject with: "Milestone not found."; shows: "Milestone completed"; "Error completing milestone"
- **Edit Milestone** (handler `handleShowModal`): opens MilestoneFormModal
- **Cancel Milestone** (handler `handleCancelMilestone`): asks first: "Cancel Milestone"; calls PATCH /api/v2/admin/sales-order/milestone/cancel/:param -> backend `cancelMilestone` (routes/admin/adminSalesOrdersRoutes.js): saves changes to milestone; sets status to Cancelled; can reject with: "Milestone not found."; shows: "Milestone cancelled"; "Error cancelling milestone"
- **Delete Milestone** (handler `handleDeleteMilestone`): asks first: "Delete Milestone"; calls DELETE /api/v2/admin/sales-order/milestone/delete/:param -> backend `deleteMilestone` (routes/admin/adminSalesOrdersRoutes.js): deletes milestone; can reject with: "Milestone not found."; shows: "Milestone deleted successfully"; "Error deleting milestone"
- **Submit Modal** (handler `handleSubmitModal`): calls PUT /api/v2/admin/sales-order/milestone/edit/:param -> backend `editMilestone` (routes/admin/adminSalesOrdersRoutes.js): saves changes to milestone; can reject with: "Milestone not found."; calls POST /api/v2/admin/sales-order/milestone/add -> backend `addMilestone` (routes/admin/adminSalesOrdersRoutes.js): saves changes to checkout, milestone; sets status to Active; can reject with: "salesOrderId and deliverable are required."; "Sales order not found."; shows: "Milestone updated successfully"; "Milestone added successfully"

## MilestoneSection screen (MAKE (ERP)) - data loaded

- GET /api/v2/admin/sales-order/milestone/:param
