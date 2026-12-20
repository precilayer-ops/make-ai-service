# MachineMasterComponent screen (MAKE (ERP))

User interface file `Admin/CncComponent/MachineMasterComponent.jsx` in the MAKE (ERP) application.
Shown inside: App.
Works with data: cnc_machine.

## MachineMasterComponent screen (MAKE (ERP)) - buttons and actions

- **Create New** (handler `resetData`): opens a dialog or panel (showModal)
- **Select** (handler `navigate`): goes to page /admin/materials-cnc-select
- **Config** (handler `navigate`): goes to page /admin/machine-options-cnc
- **Update** (handler `handleUpdate`): opens a dialog or panel (showModal); calls GET /search
- **Delete** (handler `handleDelete`): asks first: "Confirm Deletion"; calls DELETE /admin/cnc/mc/:param -> backend `deleteMachine` (routes/AdminRoute.js): deletes cnc_machine; shows: "Machine deleted successfully"; "Unable to delete item at the moment"
- **Previous** (handler `handlePrevious`)
- **Next** (handler `handleNext`)
- **Submit** (handler `handleSubmit`): calls GET /company; shows: "Machine name is required"; "Max platform length is required"; "Max platform width is required"

## MachineMasterComponent screen (MAKE (ERP)) - data loaded

- GET /api/v2/common/masters/cnc/mc/get-all
