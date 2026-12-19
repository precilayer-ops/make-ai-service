# ToleranceComponent screen (MAKE (ERP))

User interface file `Admin/CncComponent/ToleranceComponent.jsx` in the MAKE (ERP) application.
Shown inside: App.
Works with data: cnc_tolerance.

## ToleranceComponent screen (MAKE (ERP)) - buttons and actions

- **Create New** (handler `resetData`): opens a dialog or panel (isModalOpen)
- **Update** (handler `handleUpdate`): opens a dialog or panel (isModalOpen); calls GET /search
- **Delete** (handler `handleDelete`): asks first: "Confirm Deletion"; calls DELETE /admin/cnc/tol/:param -> backend `deleteTolerance` (routes/AdminRoute.js): deletes cnc_tolerance; shows: "Item deleted successfully"; "Unable to delete item"
- **Close** (handler `handleClose`)
- **Submit** (handler `handleSubmit`): calls GET /company; shows: "Tolerance is required"; "Tolerance per instance percentage factor should be greater Than 0"; "Unable to add tolerance "

## ToleranceComponent screen (MAKE (ERP)) - data loaded

- GET /api/v2/common/masters/cnc/tol/get-all-tole
