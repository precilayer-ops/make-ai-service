# MaterialMasterComponent screen (MAKE (ERP))

User interface file `Admin/CncComponent/MaterialMasterComponent.jsx` in the MAKE (ERP) application.
Shown inside: App.
Works with data: cnc_material.

## MaterialMasterComponent screen (MAKE (ERP)) - buttons and actions

- **Create New** (handler `resetData`): opens a dialog or panel (isModalOpen)
- **Select** (handler `navigate`): goes to page /admin/cnc/select-sub-materials
- **Configure** (handler `navigate`): goes to page /admin/cnc/material-options
- **Update** (handler `handleUpdate`): opens a dialog or panel (isModalOpen); calls GET /search
- **Del** (handler `handleDelete`): asks first: "Confirm Deletion"; calls DELETE /admin/cnc/mt/:param -> backend `deleteCncMaterial` (routes/AdminRoute.js): deletes cnc_material; shows: "Item deleted successfully"; "Unable to delete item"
- **Submit** (handler `handleSubmit`): calls GET /company; shows: "Unable to add Material "
- **Cancel** (handler `setIsModalOpen`): changes what is shown on the screen (isModalOpen)

## MaterialMasterComponent screen (MAKE (ERP)) - fields and columns

- Material no. = `cnc_material_number`
- Grade = `cnc_grade`
- Description = `cnc_material_desc`
- Hardness = `cnc_hardening`
- Density (g/cm³) = `cnc_material_density_gms_cm3`
- Review Material = `cnc_material_review`

## MaterialMasterComponent screen (MAKE (ERP)) - data loaded

- GET /api/v2/common/masters/cnc/mt/get-all-mt
