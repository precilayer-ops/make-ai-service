# capas-page screen (MES (shop floor))

User interface file `pages/capas-page.tsx` in the MES (shop floor) application.

## capas-page screen (MES (shop floor)) - buttons and actions

- **Export** (handler `handleExport`)
- **Cancel** (handler `setOpen`): changes what is shown on the screen (open)
- **Clear** (handler `clearFilters`)

## capas-page screen (MES (shop floor)) - fields and columns

- CAPA # = `capa`
- Title = `title`
- Status = `status`
- Severity = `severity`
- NCRs = `ncrs`
- Signed = `approversSigned`
- Approvers = `approversTotal`
- Pending Approver = `pendingApprover`
- Owner = `owner`
- Raised By = `raisedBy`
- Target = `target`
- Closed = `closed`
- Created = `created`
- Updated = `updated`
- CAPA # = `capaNumber`
- Target = `targetDate`
- Closed = `closedDate`
- Created = `createdAt`

## capas-page screen (MES (shop floor)) - other labels

Total, Draft, Approval Pending, Approved, Overdue, Sev

## capas-page screen (MES (shop floor)) - data loaded

- GET /api/preci/qms/capas
