# mcs-page screen (MES (shop floor))

User interface file `pages/mcs-page.tsx` in the MES (shop floor) application.

## mcs-page screen (MES (shop floor)) - buttons and actions

- **Release** (handler `setReleaseOpen`): opens Dialog
- **New Revision** (handler `handleNewRevision`): opens Dialog; calls POST /api/preci/mcs/:param/new-revision -> backend `inline` (modules/preci/routes/mcs.ts)
- **Export MCS PDF** (handler `exportPDF`)
- **Add Row** (handler `addChar`)
- **Restore** (handler `restoreRevisionMutation.mutate`): calls POST /api/preci/mcs/:param/restore-revision -> backend `inline` (modules/preci/routes/mcs.ts)
- **Cancel** (handler `setNewRevisionOpen`): changes what is shown on the screen (newRevisionOpen)
- **Cancel** (handler `setReleaseOpen`): changes what is shown on the screen (releaseOpen)
- **Remove snapshot** (handler `handleDelete`): calls DELETE /api/preci/mcs/:param/setup/:param/snapshot -> backend `inline` (modules/preci/routes/mcs.ts)
- **Save** (handler `handleSave`)
- **Cancel** (handler `setEditing`): changes what is shown on the screen (editing)
- **Edit** (handler `setData`): changes what is shown on the screen (data)
- **Duplicate** (handler `onDuplicate`)
- **Delete** (handler `onDelete`)

## mcs-page screen (MES (shop floor)) - data loaded

- GET /preci-project
- GET /preci-mcs
- GET /api/preci/machines
- GET /preci-linked-rm
- GET /api/preci/master-data
