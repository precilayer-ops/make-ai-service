# qc-inspection-detail-page screen (MES (shop floor))

User interface file `pages/qc-inspection-detail-page.tsx` in the MES (shop floor) application.

## qc-inspection-detail-page screen (MES (shop floor)) - buttons and actions

- **Cancel** (handler `setOpen`): changes what is shown on the screen (open)
- **Save** (handler `reassign.mutate`): calls PATCH /api/preci/inspections/:param
- **Retry** (handler `refetch`)
- **Restore inspection** (handler `restoreMutation.mutate`): calls POST /api/preci/inspections/:param/restore; calls DELETE /api/preci/inspections/:param -> backend `inline` (modules/preci/routes/inspections.ts)
- **Save results** (handler `evidenceSave.mutate`): calls PATCH /api/preci/inspections/:param
- **Cancel** (handler `setDraftCharacteristics`): changes what is shown on the screen (draftCharacteristics)
- **Edit results** (handler `setEditingEvidence`): changes what is shown on the screen (editingEvidence)
- **Create Rework / Repair JO** (handler `handleCreateRework`)
- **Delete** (handler `setDeletionReason`): opens Dialog
- **Save evidence** (handler `evidenceSave.mutate`): calls PATCH /api/preci/inspections/:param
- **Edit checks** (handler `setEditingEvidence`): changes what is shown on the screen (editingEvidence)
- **Cancel** (handler `setDeleteDialogOpen`): changes what is shown on the screen (deleteDialogOpen)
- **Delete inspection** (handler `deletionReason.trim`): calls DELETE /api/preci/inspections/:param -> backend `inline` (modules/preci/routes/inspections.ts)

## qc-inspection-detail-page screen (MES (shop floor)) - other labels

Loading inspection

## qc-inspection-detail-page screen (MES (shop floor)) - data loaded

- GET /api/users/options
- GET /api/preci/inspections
- GET /api/preci/projects
