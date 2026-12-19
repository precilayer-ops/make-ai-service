# qc-workspace screen (MES (shop floor))

User interface file `components/qc/qc-workspace.tsx` in the MES (shop floor) application.
Shown inside: quality-control-page.

## qc-workspace screen (MES (shop floor)) - buttons and actions

- **QC board** (handler `changeTab`): calls DELETE /tab
- **Inspection Records** (handler `changeTab`): calls DELETE /tab
- **QC Rejected** (handler `changeTab`): calls DELETE /tab
- **Refresh QC board** (handler `board.refetch`)
- **Manual entry** (handler `setManualOpen`): opens a dialog or panel (manualOpen)
- **Refresh board** (handler `board.refetch`)
- **Refresh & retry move** (handler `retryLatest`): calls GET /:param -> backend `inline` (modules/preci/routes/jobs.ts)
- **Try again** (handler `board.refetch`)
- **Previous ${title} page** (handler `setFocus`): changes what is shown on the screen (focus)
- **Next ${title} page** (handler `setFocus`): changes what is shown on the screen (focus)

## qc-workspace screen (MES (shop floor)) - other labels

Quality Control views, Search QC work, Refresh QC board, Quality Control source filter

## qc-workspace screen (MES (shop floor)) - data loaded

- GET /:param
