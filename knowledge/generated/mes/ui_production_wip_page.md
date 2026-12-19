# production-wip-page screen (MES (shop floor))

User interface file `pages/production-wip-page.tsx` in the MES (shop floor) application.

## production-wip-page screen (MES (shop floor)) - buttons and actions

- **Open** (handler `setLocation`): changes what is shown on the screen (location)
- **Show only jobs whose authoritative Final Qty has not been captured (or** (handler `setAwaitingFinalOnly`): changes what is shown on the screen (awaitingFinalOnly)
- **Clear filter: &times;** (handler `setStatusFilter`): changes what is shown on the screen (statusFilter)
- **archived ( )** (handler `setShowArchived`): changes what is shown on the screen (showArchived)
- **Kanban board** (handler `switchView`)
- **Table view** (handler `switchView`)
- **Open Quality Control work queue** (handler `setLocation`): changes what is shown on the screen (location)
- **Cancel** (handler `setExtProcDialogJob`): changes what is shown on the screen (extProcDialogJob)
- **Save & Move** (handler `handleExtProcSave`): calls PATCH /api/preci/projects/:param

## production-wip-page screen (MES (shop floor)) - fields and columns

- Unplanned = `Unplanned`
- Planned = `Planned`
- QC = `QC`
- Cancelled = `Cancelled`

## production-wip-page screen (MES (shop floor)) - data loaded

- GET /api/preci/machines
- GET /api/preci/projects
