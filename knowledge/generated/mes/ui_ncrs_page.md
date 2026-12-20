# ncrs-page screen (MES (shop floor))

User interface file `pages/ncrs-page.tsx` in the MES (shop floor) application.

## ncrs-page screen (MES (shop floor)) - buttons and actions

- **Export** (handler `handleExport`): calls GET /api/preci/ncrs
- **New NCR** (handler `setShowNew`): opens Dialog
- **Clear** (handler `clearFilters`)
- **In-house Job** (handler `setNewJobMode`): changes what is shown on the screen (newJobMode)
- **Outsourced / External Job** (handler `setNewJobMode`): changes what is shown on the screen (newJobMode)
- **Remove** (handler `setNewFiles`): changes what is shown on the screen (newFiles)
- **Cancel** (handler `setShowNew`): changes what is shown on the screen (showNew)
- **File NCR** (handler `handleSubmitNew`): calls POST /api/preci/ncrs; calls POST /api/preci/ncrs/:param/attachments -> backend `inline` (modules/preci/routes/qms.ncrs.ts)

## ncrs-page screen (MES (shop floor)) - fields and columns

- NCR # = `ncr`
- Job = `job`
- Part # = `part`
- Machine = `machine`
- Operator = `operator`
- Source = `source`
- Defect = `defect`
- Severity = `severity`
- Status = `status`
- Disposition = `disposition`
- Qty = `qty`
- Owner = `owner`
- Raised By = `raisedBy`
- Pending Approver = `approver`
- Reported = `reported`
- Due = `due`
- Closed = `closed`
- Updated = `updated`
- NCR # = `ncrNumber`
- Job = `jobKey`
- Reported = `reportedDate`
- Due = `dueDate`
- Closed = `closedDate`

## ncrs-page screen (MES (shop floor)) - other labels

Total, Draft, Approval Pending, Approved, Overdue, Sev

## ncrs-page screen (MES (shop floor)) - data loaded

- GET /api/users/options
- GET /api/preci/ncrs
- GET /api/preci/projects
