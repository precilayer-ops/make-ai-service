# qc-inspection-actions screen (MES (shop floor))

User interface file `components/qc/qc-inspection-actions.tsx` in the MES (shop floor) application.
Shown inside: qc-inspection-detail-page.

## qc-inspection-actions screen (MES (shop floor)) - buttons and actions

- **Retry** (handler `cardQuery.refetch`)
- **Start inspection** (handler `move`): goes to page /preci/qc-inspections/:param; calls GET /:param -> backend `inline` (modules/preci/routes/jobs.ts)
- **Reopen for quantity entry** (handler `move`): goes to page /preci/qc-inspections/:param; calls GET /:param -> backend `inline` (modules/preci/routes/jobs.ts)
- **Return to review** (handler `move`): goes to page /preci/qc-inspections/:param; calls GET /:param -> backend `inline` (modules/preci/routes/jobs.ts)
- **Mark dispatched** (handler `move`): goes to page /preci/qc-inspections/:param; calls GET /:param -> backend `inline` (modules/preci/routes/jobs.ts)
- **Discard draft and review saved results** (handler `setEntryCard`): changes what is shown on the screen (entryCard)
- **Refresh &amp; retry action** (handler `move`): goes to page /preci/qc-inspections/:param; calls GET /:param -> backend `inline` (modules/preci/routes/jobs.ts)

## qc-inspection-actions screen (MES (shop floor)) - other labels

Loading QC actions

## qc-inspection-actions screen (MES (shop floor)) - data loaded

- GET /api/preci/inspections
- GET /api/preci/projects
- GET /:param
