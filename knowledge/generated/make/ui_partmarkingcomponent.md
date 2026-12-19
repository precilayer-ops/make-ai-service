# PartMarkingComponent screen (MAKE (ERP))

User interface file `Admin/CncComponent/PartMarkingComponent.jsx` in the MAKE (ERP) application.
Shown inside: App.
Works with data: cnc_part_marking.

## PartMarkingComponent screen (MAKE (ERP)) - buttons and actions

- **Create New** (handler `setIsModalOpen`): opens a dialog or panel (isModalOpen)
- **Update** (handler `handleUpdate`): opens a dialog or panel (isModalOpen); calls GET /search
- **Delete** (handler `handleDelete`): asks first: "Confirm Deletion"; calls DELETE /admin/cnc/pm/:param -> backend `deletePartMarking` (routes/AdminRoute.js): deletes cnc_part_marking; shows: "Item deleted successfully"; "Unable to delete item"
- **Cancel** (handler `setIsModalOpen`): changes what is shown on the screen (isModalOpen)
- **Submit** (handler `handleSubmit`): calls GET /company; shows: "Unable to add part marking at the moment"

## PartMarkingComponent screen (MAKE (ERP)) - data loaded

- GET /api/v2/common/masters/cnc/pm/get-all-pm
