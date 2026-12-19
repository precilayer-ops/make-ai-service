# pl_mcs (MES (shop floor))

Data entity `pl_mcs` in the MES (shop floor) application. Defined in `modules/preci/models/MCS.ts`. 11 fields.

Summary: Supported actions: batches; detectShiftType; endSession; enrichRows; inProdWin; ── Helper: atomically get the next global job serial ─────────────────; read; selector. status can be DRAFT, RELEASED, SUPERSEDED.

## pl_mcs (MES (shop floor)) - fields

| Field | Shown in the UI as | Type | Meaning | Notes |
| --- | --- | --- | --- | --- |
| projectId | Project, Job ID | ObjectId |  | required; links to pl_project |
| status | Status | String |  | one of: DRAFT, RELEASED, SUPERSEDED |
| revisionNumber |  | Number |  |  |
| revisedBy |  | String |  |  |
| revisedAt |  | Date |  |  |
| changeNote |  | String |  |  |
| revisionHistory |  | array |  |  |
| needsReview |  | Boolean |  |  |
| needsReviewReason |  | String |  |  |
| setupPlan |  | array |  |  |
| characteristics |  | array |  |  |

## pl_mcs (MES (shop floor)) - status changes

- `batches` sets status to failed / closed / RELEASED / Ready to Dispatch / Planned (only when status is Unplanned / Cancelled / Ready to Dispatch / Dispatched)
- `detectShiftType` sets status to open
- `enrichRows` sets status to failed (only when status is Completed / SUPERSEDED)
- `nextSerial` sets status to RELEASED / Planned

## pl_mcs (MES (shop floor)) - statuses and allowed values

- status: DRAFT, RELEASED, SUPERSEDED

## pl_mcs (MES (shop floor)) - backend logic

- `batches` (modules/preci/routes/projects.ts)
- `detectShiftType` (modules/preci/routes/operator-kiosk.ts)
- `detectShiftType` (modules/preci/routes/timelogs.ts)
- `endSession` (modules/preci/routes/wip.routes.test.ts)
- `enrichRows` (modules/preci/routes/projects.ts)
- `inProdWin` (modules/preci/routes/reports.ts)
- `nextSerial` (modules/preci/routes/projects.ts): ── Helper: atomically get the next global job serial ───────────────────────
- `read` (modules/preci/routes/history-reads.test.ts)
- `selector` (modules/preci/routes/history-reads.test.ts)
