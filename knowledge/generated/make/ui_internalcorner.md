# InternalCorner screen (MAKE (ERP))

User interface file `Admin/CncComponent/InternalCorner.jsx` in the MAKE (ERP) application.
Shown inside: App.
Works with data: cnc_internal_corner.

## InternalCorner screen (MAKE (ERP)) - buttons and actions

- **Create New** (handler `setIsModalOpen`): opens a dialog or panel (isModalOpen)
- **Update** (handler `handleUpdate`): opens a dialog or panel (isModalOpen); calls GET /search
- **Delete** (handler `handleDelete`): asks first: "Confirm Deletion"; calls DELETE /admin/cnc/ic/:param -> backend `deleteInternalCorner` (routes/AdminRoute.js): deletes cnc_internal_corner; shows: "Item deleted successfully"; "Unable to delete item at the moment"
- **Close** (handler `setIsModalOpen`): changes what is shown on the screen (isModalOpen)
- **Submit** (handler `handleSubmit`): calls GET /company; shows: "Internal corner field is required"

## InternalCorner screen (MAKE (ERP)) - data loaded

- GET /api/v2/common/masters/cnc/ic/get-all-ic
