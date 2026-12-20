# qc-inspections-page screen (MES (shop floor))

User interface file `pages/qc-inspections-page.tsx` in the MES (shop floor) application.

## qc-inspections-page screen (MES (shop floor)) - buttons and actions

- **Change** (handler `setForm`): changes what is shown on the screen (form)
- **Change** (handler `setPrefilledLocked`): changes what is shown on the screen (prefilledLocked)
- **Use as external project (not in MES)** (handler `setForm`): changes what is shown on the screen (form)
- **Cancel** (handler `setOpen`): changes what is shown on the screen (open)
- **Manual / external inspection** (handler `setManualDialogOpen`): opens NewInspectionDialog
- **Delete** (handler `setDeleteTarget`): changes what is shown on the screen (deleteTarget)
- **Cancel** (handler `setDeleteTarget`): changes what is shown on the screen (deleteTarget)
- **Delete inspection** (handler `deletionReason.trim`): calls DELETE /api/preci/inspections/:param -> backend `inline` (modules/preci/routes/inspections.ts)

## qc-inspections-page screen (MES (shop floor)) - other labels

Inspection record view

## qc-inspections-page screen (MES (shop floor)) - data loaded

- GET /api/users/options
- GET /api/suppliers
- GET /api/preci/projects
- GET /preci-project
- GET /api/preci/inspections
