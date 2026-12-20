# HsnSacMaster screen (MAKE (ERP))

User interface file `Admin/Masters/HsnSacMaster.js` in the MAKE (ERP) application.
Shown inside: App.
Works with data: HsnSacModel.

## HsnSacMaster screen (MAKE (ERP)) - buttons and actions

- **Edit** (handler `openEdit`): opens Modal
- **Delete** (handler `handleDelete`): calls DELETE /api/v2/admin/masters/hsn-sac/:param -> backend `deleteHsnSac` (routes/admin/adminMastersRoutes.js): saves changes to HsnSacModel; calls GET /companies; shows: "Record deleted successfully"; "Failed to delete record"
- **+ Add Code** (handler `openAdd`): opens Modal
- **Cancel** (handler `closeModal`)
- **Save** (handler `handleSave`): calls PUT /api/v2/admin/masters/hsn-sac/:param -> backend `upsertHsnSac` (routes/admin/adminMastersRoutes.js): saves changes to HsnSacModel; calls GET /companies

## HsnSacMaster screen (MAKE (ERP)) - data loaded

- GET /api/v2/admin/masters/hsn-sac:param
