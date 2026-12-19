# QualityInspection (MES (shop floor))

Data entity `QualityInspection` in the MES (shop floor) application. Defined in `schemas/qualityInspection.ts`. 45 fields.

Summary: Supported actions: batches; Mirror the QC Inspections page's CURRENT client-side filters/search so; createInspection; createInspectionReportsRouter; createQcBoardRouter; endSession; enrichRows; getPostReworkVerificationStatus. status can be pending, in_progress, passed, failed, conditional.

## QualityInspection (MES (shop floor)) - fields

| Field | Shown in the UI as | Type | Meaning | Notes |
| --- | --- | --- | --- | --- |
| inspectionNumber |  | String |  | required |
| jobKey | Job | String |  |  |
| jobOrderId |  | ObjectId |  | links to pl_job_order |
| projectRef |  | ObjectId |  | links to pl_project |
| itemId |  | ObjectId |  | links to Part |
| productionTaskId |  | ObjectId |  | links to ProductionTask |
| isExternal |  | Boolean |  |  |
| externalProjectId |  | String |  |  |
| externalJobRef |  | String |  |  |
| extPartNumber |  | String |  |  |
| extPartName |  | String |  |  |
| extDrawingNumber |  | String |  |  |
| inspectionType |  | String |  | required; one of: first_article, in_process, final, receiving, supplier |
| inspectorId |  | ObjectId |  | links to User |
| assignedTo | Assigned To | ObjectId |  | links to User |
| inspectionDate |  | Date |  |  |
| supplierRef |  | ObjectId |  | links to Supplier |
| supplierName |  | String |  |  |
| lotNumber |  | String |  |  |
| receivedDate |  | Date |  |  |
| cocS3Key |  | String |  |  |
| cocOriginalName |  | String |  |  |
| status | Status | String |  | required; one of: pending, in_progress, passed, failed, conditional |
| quantityInspected |  | Number |  |  |
| quantityPassed |  | Number |  |  |
| quantityFailed |  | Number |  |  |
| workflow |  | String |  | one of: qc_board |
| qcBoardStage |  | String |  | one of: waiting, in_inspection, in_review, qc_rejected, ready_to_dispatch, dispatched |
| qcReviewWork |  | String |  | one of: repair, rework |
| qcReviewWorkStatus |  | String |  | one of: active, completed |
| qcTotalQuantity |  | Number |  |  |
| characteristics |  | array |  |  |
| overallResult |  | String |  | one of: pass, fail, conditional |
| notes | Notes, Country | String |  |  |
| attachments |  | array |  |  |
| reportFiles |  | array |  | links to User |
| ncr | NCR # | ObjectId |  | links to NCR |
| qcpItemRef |  | ObjectId |  |  |
| isPostReworkVerification |  | Boolean |  |  |
| deletedAt |  | Date |  |  |
| deletedBy |  | ObjectId |  | links to User |
| deletionReason |  | String |  |  |
| restoredAt |  | Date |  |  |
| restoredBy |  | ObjectId |  | links to User |
| auditTrail |  | InspectionAuditEntrySchema[] |  |  |

## QualityInspection (MES (shop floor)) - status changes

- `batches` sets status to failed / closed / RELEASED / Ready to Dispatch / Planned (only when status is Unplanned / Cancelled / Ready to Dispatch / Dispatched)
- `createInspection` sets status to in_progress (only when status is pending / passed / in_progress)
- `createQcBoardRouter` sets status to Dispatched / in_progress (only when status is pending / in_progress / passed)
- `enrichRows` sets status to failed (only when status is Completed / SUPERSEDED)
- `getPostReworkVerificationStatus` sets status to passed
- `maybeAutoCreateNcrForInspection` sets status to open (only when status is failed)
- `qcBoardMoveHandler` sets status to in_progress (only when status is pending)
- `validationError` sets status to open

## QualityInspection (MES (shop floor)) - statuses and allowed values

- inspectionType: first_article, in_process, final, receiving, supplier
- status: pending, in_progress, passed, failed, conditional
- workflow: qc_board
- qcBoardStage: waiting, in_inspection, in_review, qc_rejected, ready_to_dispatch, dispatched
- qcReviewWork: repair, rework
- qcReviewWorkStatus: active, completed
- overallResult: pass, fail, conditional

## QualityInspection (MES (shop floor)) - related entities

Referenced by: NCR

## QualityInspection (MES (shop floor)) - backend logic

- `batches` (modules/preci/routes/projects.ts)
- `buildInspectionsListFilter` (modules/preci/routes/inspections.ts): Mirror the QC Inspections page's CURRENT client-side filters/search so the paginated result set matches exactly what the user saw before (same fields, same semantics).
- `createInspection` (modules/preci/routes/inspections.ts)
- `createInspectionReportsRouter` (modules/preci/routes/inspectionReports.ts)
- `createQcBoardRouter` (modules/preci/routes/qcBoard.ts)
- `endSession` (modules/preci/routes/wip.routes.test.ts)
- `enrichRows` (modules/preci/routes/projects.ts)
- `getPostReworkVerificationStatus` (modules/preci/services/postReworkVerification.ts)
- `maybeAutoCreateNcrForInspection` (modules/preci/routes/inspections.ts): ── Helper: AS9100 auto-NCR ───────────────────────────────────────────────── If an inspection records a rejection (overallResult ∈ {fail,conditional} or quantityFailed > 0) and doesn't already have a linked NCR, force-fi
- `membership` (modules/preci/services/qcBoardRead.test.ts)
- `nextInspectionNumber` (modules/preci/routes/inspections.ts): The old count + 1 number allocator allowed two independent starts (for example, two split JOs) to choose the same number.  Keep the familiar sequence as a readable prefix, but add a random suffix so the existing unique i
- `post` (modules/preci/routes/inspections.route.test.ts)
- `qcBoardMoveHandler` (modules/preci/routes/qcBoardMoves.ts)
- `qcReviewDispatchError` (modules/preci/services/qcReviewDispatchGuard.ts): Other job screens cannot bypass an outstanding QC review by changing status.
- `query` (modules/preci/services/qcReviewDispatchGuard.test.ts)
- `request` (modules/preci/routes/inspections.route.test.ts)
- `update` (modules/preci/routes/qcBoard.test.ts)
- `validationError` (modules/preci/routes/projects.ts)
