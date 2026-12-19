# AdminCommentsSection screen (MAKE (ERP))

User interface file `components/AdminCommentsSection/AdminCommentsSection.jsx` in the MAKE (ERP) application.
Shown inside: BillDetails, InvoiceDetails, AdminQuote, OffersDetails, PurchaseOrderDetails.
Works with data: checkout, milestone.

## AdminCommentsSection screen (MAKE (ERP)) - buttons and actions

- **Add Comment** (handler `handleAddComment`): shows: "Comment cannot be empty."
- **Comment with milestone** (handler `handleOpenAssignModal`): opens MilestoneFormModal; shows: "Please write a comment before assigning."
- **Assigned to ${comment.assignedEmail}** (handler `handleOpenAssignModal`): opens MilestoneFormModal; shows: "Please write a comment before assigning."
- **Assign this comment as a milestone** (handler `handleOpenAssignModal`): opens MilestoneFormModal; shows: "Please write a comment before assigning."
- **Save** (handler `handleSaveEdit`): shows: "Comment cannot be empty."
- **Submit Assign Modal** (handler `handleSubmitAssignModal`): calls PUT /api/v2/admin/sales-order/milestone/edit/:param -> backend `editMilestone` (routes/admin/adminSalesOrdersRoutes.js): saves changes to milestone; can reject with: "Milestone not found."; calls POST /api/v2/admin/sales-order/milestone/add -> backend `addMilestone` (routes/admin/adminSalesOrdersRoutes.js): saves changes to checkout, milestone; sets status to Active; can reject with: "salesOrderId and deliverable are required."; "Sales order not found."; shows: "Sales Order ID is missing"; "Please select a user to assign"

## AdminCommentsSection screen (MAKE (ERP)) - data loaded

- GET /api/v2/admin/sales-order/milestone/:param
