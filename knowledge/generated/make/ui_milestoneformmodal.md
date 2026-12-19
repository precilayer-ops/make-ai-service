# MilestoneFormModal screen (MAKE (ERP))

User interface file `Admin/Orders/MilestoneFormModal.jsx` in the MAKE (ERP) application.
Shown inside: MilestoneSection, AdminCommentsSection.

## MilestoneFormModal screen (MAKE (ERP)) - buttons and actions

- **Cancel** (handler `onClose`)
- **Submit** (handler `handleSubmit`): calls GET /company; shows: "Deliverable is required"; "Start Date is required"; "End Date is required"

## MilestoneFormModal screen (MAKE (ERP)) - fields and columns

- Show to purchase order = `isShowToPo`

## MilestoneFormModal screen (MAKE (ERP)) - data loaded

- GET /admin/getAdminUsers
