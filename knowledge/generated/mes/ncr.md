# NCR (MES (shop floor))

Data entity `NCR` in the MES (shop floor) application. Defined in `modules/preci/models/NCR.ts`. 45 fields.

Summary: Supported actions: autoCreateNcrFromTimeLog; 2; batches; Mirror the QC Inspections page's CURRENT client-side filters/search so; Build the Mongo filter for the paginated NCRs grid, mirroring the page; createInspection; createQcBoardRouter; enrichRows. status can be open, investigating, action_pending, closed. Shown in the UI by: ncr-detail-page; ncrs-page.

## NCR (MES (shop floor)) - fields

| Field | Shown in the UI as | Type | Meaning | Notes |
| --- | --- | --- | --- | --- |
| ncrNumber | NCR # | String |  |  |
| jobKey | Job | String |  |  |
| jobOrderId |  | ObjectId |  | links to pl_job_order |
| projectRef |  | ObjectId |  | links to pl_project |
| itemId |  | ObjectId |  | links to Part |
| operationId |  | ObjectId |  | links to Operation |
| inspectionRef |  | ObjectId |  | links to QualityInspection |
| rawMaterialRef |  | ObjectId |  | links to RawMaterial |
| quantityAffected |  | Number |  |  |
| source | Source | String |  | required; one of: InProcess, Incoming, Final, Outsourced, Supplier |
| supplierRef |  | ObjectId |  | links to Supplier |
| supplierName |  | String |  |  |
| capaPromptDismissed |  | Boolean |  |  |
| externalJobRef |  | String |  |  |
| extPartNumber |  | String |  |  |
| extPartName |  | String |  |  |
| extDrawingNumber |  | String |  |  |
| eventType |  | String |  |  |
| eventTypeOther |  | String |  |  |
| defect | Defect | String |  | required |
| severity | Severity | String |  | one of: Minor, Major, Critical |
| status | Status | String |  | required; one of: open, investigating, action_pending, closed |
| disposition | Disposition | String |  | one of: Rework, Repair, Scrap, UseAsIs, ReturnToSupplier |
| dispositionNotes |  | String |  |  |
| dispositionDecidedById |  | ObjectId |  | links to User |
| dispositionDecidedAt |  | Date |  |  |
| photos |  | array |  |  |
| attachments |  | array |  |  |
| rootCause |  | String |  |  |
| correctiveAction |  | String |  |  |
| preventiveAction |  | String |  |  |
| traceabilitySnapshot |  | TraceabilitySnapshotSchema |  |  |
| childProjectId |  | ObjectId |  | links to pl_project |
| concession |  | ConcessionSchema |  |  |
| signedOffById |  | ObjectId |  | links to User |
| signedOffAt |  | Date |  |  |
| approvers |  | new[] |  | required; links to User |
| capaId |  | ObjectId |  | links to PreciCAPA |
| createdById |  | ObjectId |  | links to User |
| ownerId |  | ObjectId |  | links to User |
| reportedDate | Reported | Date |  | required |
| dueDate | Due, Due Date | Date |  |  |
| closedDate | Closed | Date |  |  |
| autoCreated |  | Boolean |  |  |
| auditTrail |  | AuditEntrySchema[] |  |  |

## NCR (MES (shop floor)) - status changes

- `autoCreateNcrFromTimeLog` sets status to open
- `batches` sets status to failed / closed / RELEASED / Ready to Dispatch / Planned (only when status is Unplanned / Cancelled / Ready to Dispatch / Dispatched)
- `buildNcrsListFilter` sets status to Rejected / In Stock / closed (only when status is all / closed / Rejected / Fully Used)
- `createQcBoardRouter` sets status to Dispatched / in_progress (only when status is pending / in_progress / passed)
- `enrichRows` sets status to failed (only when status is Completed / SUPERSEDED)
- `maybeAdvanceParentNcrOnReworkVerified` sets status to action_pending (only when status is action_pending / closed / open / investigating)
- `maybeAutoCreateNcrForInspection` sets status to open (only when status is failed)
- `nextSerial` sets status to RELEASED / Planned
- `userInfo` sets status to closed (only when status is closed)
- `validationError` sets status to open

## NCR (MES (shop floor)) - statuses and allowed values

- source: InProcess, Incoming, Final, Outsourced, Supplier
- severity: Minor, Major, Critical
- status: open, investigating, action_pending, closed
- disposition: Rework, Repair, Scrap, UseAsIs, ReturnToSupplier

## NCR (MES (shop floor)) - related entities

Referenced by: PreciCAPA, QualityInspection, RawMaterial, TimeLog

## NCR (MES (shop floor)) - API endpoints

| Method | Path | Handler | Permission | File |
| --- | --- | --- | --- | --- |
| GET | /ncr-capa/ncrs | inline |  | modules/preci/routes/ncr-capa.ts |
| GET | /ncr-capa/ncrs/:id | inline |  | modules/preci/routes/ncr-capa.ts |
| POST | /ncr-capa/ncrs | inline |  | modules/preci/routes/ncr-capa.ts |
| PATCH | /ncr-capa/ncrs/:id | inline |  | modules/preci/routes/ncr-capa.ts |

## NCR (MES (shop floor)) - backend logic

- `autoCreateNcrFromTimeLog` (modules/preci/services/autoCreateNcrFromTimeLog.ts)
- `backfillTriggeringNcrRef` (modules/preci/services/backfillTriggeringNcrRef.ts): 2. Else if the string matches an NCR.ncrNumber → set the NCR's _id. 3. Else leave it (the legacy string still displays). Idempotent + safe to run on every boot: it only touches docs missing the typed ref.
- `batches` (modules/preci/routes/projects.ts)
- `buildInspectionsListFilter` (modules/preci/routes/inspections.ts): Mirror the QC Inspections page's CURRENT client-side filters/search so the paginated result set matches exactly what the user saw before (same fields, same semantics).
- `buildNcrsListFilter` (modules/preci/routes/qms.ncrs.ts): Build the Mongo filter for the paginated NCRs grid, mirroring the page's current client-side filters + free-text search (same fields, same semantics).
- `createInspection` (modules/preci/routes/inspections.ts)
- `createQcBoardRouter` (modules/preci/routes/qcBoard.ts)
- `enrichRows` (modules/preci/routes/projects.ts)
- `inProdWin` (modules/preci/routes/reports.ts)
- `maybeAdvanceParentNcrOnReworkVerified` (modules/preci/routes/inspections.ts)
- `maybeAutoCreateNcrForInspection` (modules/preci/routes/inspections.ts): ── Helper: AS9100 auto-NCR ───────────────────────────────────────────────── If an inspection records a rejection (overallResult ∈ {fail,conditional} or quantityFailed > 0) and doesn't already have a linked NCR, force-fi
- `modelMethods` (modules/preci/routes/inspections.route.test.ts)
- `nextSerial` (modules/preci/routes/projects.ts): ── Helper: atomically get the next global job serial ───────────────────────
- `post` (modules/preci/routes/inspections.route.test.ts)
- `qcBoardMoveHandler` (modules/preci/routes/qcBoardMoves.ts)
- `read` (modules/preci/routes/history-reads.test.ts)
- `request` (modules/preci/routes/inspections.route.test.ts)
- `results` (modules/preci/routes/qcBoard.test.ts)
- `select` (modules/preci/routes/wip.routes.test.ts)
- `update` (modules/preci/routes/qcBoard.test.ts)
- `userInfo` (modules/preci/routes/qms.capas.ts)
- `validationError` (modules/preci/routes/projects.ts)

## NCR (MES (shop floor)) - screens and UI

- `pages/ncr-detail-page.tsx`
- `pages/ncrs-page.tsx`
