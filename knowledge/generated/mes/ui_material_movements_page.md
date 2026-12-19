# material-movements-page screen (MES (shop floor))

User interface file `pages/material-movements-page.tsx` in the MES (shop floor) application.

## material-movements-page screen (MES (shop floor)) - buttons and actions

- **Cancel** (handler `setShowForm`): changes what is shown on the screen (showForm)
- **Submit** (handler `handleSubmit`): calls POST /api/change-password -> backend `changePassword` (routes/authRoutes.ts)
- **Add Line** (handler `addLineItem`)
- **Modify Inspection** (handler `setShowForm`): changes what is shown on the screen (showForm)
- **New Inward** (handler `openCreate`): opens a dialog or panel (showForm)
- **New Outward** (handler `openCreate`): opens a dialog or panel (showForm)
- **Pending Inspection** (handler `setTab`): changes what is shown on the screen (tab)
- **Retry** (handler `refetchList`)
- **Previous** (handler `setCursorPosition`): changes what is shown on the screen (cursorPosition)
- **Next** (handler `setCursorPosition`): changes what is shown on the screen (cursorPosition)
- **Back to newest** (handler `setCursorPosition`): changes what is shown on the screen (cursorPosition)
- **Prev** (handler `setPage`): changes what is shown on the screen (page)
- **Next** (handler `setPage`): changes what is shown on the screen (page)
- **Accept** (handler `setInspectForm`): changes what is shown on the screen (inspectForm)
- **Reject** (handler `setInspectForm`): changes what is shown on the screen (inspectForm)
- **Cancel** (handler `setInspectItem`): changes what is shown on the screen (inspectItem)
- **Delete permanently** (handler `deleteMutation.mutate`): calls DELETE /api/preci/material-movements/:param -> backend `inline` (modules/preci/routes/materialMovements.ts)
- **Cancel** (handler `setArchiveItem`): changes what is shown on the screen (archiveItem)
- **items total qty** (handler `onToggle`)
- **Receiving Inspection** (handler `onInspect`)
- **Download slip PDF** (handler `preciApi.materialMovements.get`): calls GET /api/preci/material-movements/:param -> backend `inline` (modules/preci/routes/materialMovements.ts)
- **Restore from archive**
- **Delete permanently** (handler `onDelete`)
- **Archive (hide without deleting)**

## material-movements-page screen (MES (shop floor)) - data loaded

- GET /api/preci/material-movements
- GET /api/preci/projects/selector
- GET /api/preci/material-movements/returnable/open
