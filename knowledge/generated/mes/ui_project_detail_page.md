# project-detail-page screen (MES (shop floor))

User interface file `pages/project-detail-page.tsx` in the MES (shop floor) application.

## project-detail-page screen (MES (shop floor)) - buttons and actions

- **Cancel** (handler `setQuickEditItem`): changes what is shown on the screen (quickEditItem)
- **Quick Edit Save** (handler `handleQuickEditSave`): calls PATCH /api/preci/projects/:param/operations/:param
- **Project Tracker** (handler `confirmNav`)
- **Job Orders** (handler `confirmNav`)
- **← parent** (handler `setLocation`): changes what is shown on the screen (location)
- **Jump to Open Quality Issues** (handler `document.getElementById`)
- **Open NCRs require customer concession (UseAsIs/Repair) before sign-off** (handler `document.getElementById`)
- **Repeat Order** (handler `setRepeatQty`): opens Dialog
- **Set or correct the authoritative Final Produced / Final Rejected for t** (handler `openFixFinalDialog`): opens Dialog
- **Set or correct repeatType / failureCategory so this job is counted in ** (handler `openQcEditDialog`): opens Dialog; calls GET /action
- **Delete** (handler `Math.floor`): opens Dialog
- **Go to Pre-Delivery Inspection →** (handler `openAccordions.includes`)
- **Dismiss** (handler `setPdiBlockReason`): changes what is shown on the screen (pdiBlockReason)
- **Edit Details** (handler `openEdit`)
- **Cancel** (handler `setEditMode`): changes what is shown on the screen (editMode)
- **Release** (handler `setReleaseOpen`): opens Dialog
- **New Revision** (handler `handleNewRevision`): opens Dialog; calls POST /api/preci/mcs/:param/new-revision -> backend `inline` (modules/preci/routes/mcs.ts)
- **Export MCS PDF** (handler `exportPDF`)
- **Full View** (handler `confirmNav`)
- **Restore** (handler `restoreRevisionMutation.mutate`): calls POST /api/preci/mcs/:param/restore-revision -> backend `inline` (modules/preci/routes/mcs.ts)
- **Add Row** (handler `addChar`)
- **Add Operation** (handler `addOpLocal`)
- **Auto** (handler `setManualEndDate`): changes what is shown on the screen (manualEndDate)
- **Close** (handler `setEditingOpIdx`): changes what is shown on the screen (editingOpIdx)
- **Delete** (handler `deleteOpMutation.mutate`): calls DELETE /api/preci/projects/:param/operations/:param
- **Add Cost Item** (handler `setAddlCosts`): changes what is shown on the screen (addlCosts)
- **Create Rework / Repair JO** (handler `launchRepeatViaDeepLink`)
- **Open** (handler `setLocation`): changes what is shown on the screen (location)
- **Record Post-Rework Verification** (handler `setLocation`): changes what is shown on the screen (location)
- **Log Rework / Repair** (handler `openRepeatDialogPrefilled`): opens Dialog
- **Log Remake (replace scrap)** (handler `openRepeatDialogPrefilled`): opens Dialog
- **View** (handler `confirmNav`)
- **Cancel** (handler `setFixFinalOpen`): changes what is shown on the screen (fixFinalOpen)
- **Cancel** (handler `setRepeatOpen`): changes what is shown on the screen (repeatOpen)
- **Cancel** (handler `setQcEditOpen`): changes what is shown on the screen (qcEditOpen)
- **Cancel** (handler `setDeleteConfirmOpen`): changes what is shown on the screen (deleteConfirmOpen)
- **Cancel** (handler `setReleaseOpen`): changes what is shown on the screen (releaseOpen)
- **Cancel** (handler `setNewRevisionOpen`): changes what is shown on the screen (newRevisionOpen)
- **Remove snapshot** (handler `handleDelete`): calls DELETE /api/preci/mcs/:param/setup/:param/snapshot -> backend `inline` (modules/preci/routes/mcs.ts)
- **Duplicate** (handler `onDuplicate`)

## project-detail-page screen (MES (shop floor)) - fields and columns

- Date = `date`
- Withdrawn By = `withdrawnBy`
- Weight = `weight`

## project-detail-page screen (MES (shop floor)) - data loaded

- GET /api/preci/holidays
- GET /api/preci/settings/working-days
- GET /api/preci/projects
- GET /machine-schedule
- GET /preci-project
- GET /api/preci/feasibility/locked-codes
- GET /api/preci/machines
- GET /api/preci/master-data
