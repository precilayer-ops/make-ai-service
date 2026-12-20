# List screen (MES (shop floor))

User interface file `features/preci/projects/List.tsx` in the MES (shop floor) application.

## List screen (MES (shop floor)) - buttons and actions

- **Show only jobs whose authoritative Final Qty has not been captured (or** (handler `setAwaitingFinalOnly`): changes what is shown on the screen (awaitingFinalOnly)
- **Edit Quality Classification** (handler `openBulkQcDialog`)
- **Clear selection** (handler `clearSelection`)
- **Cancel** (handler `setBulkQcOpen`): changes what is shown on the screen (bulkQcOpen)

## List screen (MES (shop floor)) - fields and columns

- View = `showCompleted`
- View = `overdueOnly`
- View = `awaitingFinalOnly`
- Search = `search`

## List screen (MES (shop floor)) - other labels

Select all on page

## List screen (MES (shop floor)) - data loaded

- GET /api/preci/projects
