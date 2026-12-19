# MilestoneAnalyticsDashboard screen (MAKE (ERP))

User interface file `Admin/MilestoneAnalyticsDashboard.jsx` in the MAKE (ERP) application.
Shown inside: App.
Works with data: milestone.

## MilestoneAnalyticsDashboard screen (MAKE (ERP)) - buttons and actions

- **Cancel** (handler `handleCancel`): asks first: "Cancel Milestone"; calls PATCH /api/v2/admin/sales-order/milestone/cancel/:param -> backend `cancelMilestone` (routes/admin/adminSalesOrdersRoutes.js): saves changes to milestone; sets status to Cancelled; can reject with: "Milestone not found."; calls GET /companies; calls GET /api/v2/admin/sales-order/milestones/analytics -> backend `getMilestoneAnalyticsController` (routes/admin/adminSalesOrdersRoutes.js); shows: "You do not have permission to update milestones."; "Milestone cancelled"; "Error cancelling milestone"
- **Delete** (handler `handleDelete`): asks first: "Delete Milestone"; calls DELETE /api/v2/admin/sales-order/milestone/delete/:param -> backend `deleteMilestone` (routes/admin/adminSalesOrdersRoutes.js): deletes milestone; can reject with: "Milestone not found."; calls GET /companies; calls GET /api/v2/admin/sales-order/milestones/analytics -> backend `getMilestoneAnalyticsController` (routes/admin/adminSalesOrdersRoutes.js); shows: "You do not have permission to delete milestones."; "Milestone deleted successfully"; "Error deleting milestone"
- **Open Bucket Modal** (handler `handleOpenBucketModal`): opens a dialog or panel (showBucketModal); calls GET /api/v2/admin/sales-order/milestones/analytics -> backend `getMilestoneAnalyticsController` (routes/admin/adminSalesOrdersRoutes.js)
- **Close** (handler `setShowBucketModal`): changes what is shown on the screen (showBucketModal)
- **Cancel** (handler `setShowEditModal`): changes what is shown on the screen (showEditModal)
- **Update** (handler `handleEditSubmit`): opens a dialog or panel (modalLoading); calls PUT /api/v2/admin/sales-order/milestone/edit/:param -> backend `editMilestone` (routes/admin/adminSalesOrdersRoutes.js): saves changes to milestone; can reject with: "Milestone not found."; calls GET /companies; calls GET /api/v2/admin/sales-order/milestones/analytics -> backend `getMilestoneAnalyticsController` (routes/admin/adminSalesOrdersRoutes.js); shows: "You do not have permission to update milestones."; "Deliverable is required"; "Start Date is required"

## MilestoneAnalyticsDashboard screen (MAKE (ERP)) - fields and columns

- Deliverable = `deliverable`
- Sales Order ID = `refId`
- End Date = `endDate`
- Criticality = `criticality`
- Assigned To = `assignedEmail`
- Status = `status`

## MilestoneAnalyticsDashboard screen (MAKE (ERP)) - data loaded

- GET /api/v2/admin/sales-order/milestones/analytics
- GET /admin/getAdminUsers
