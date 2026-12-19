# pl_job_order (MES (shop floor))

Data entity `pl_job_order` in the MES (shop floor) application. Defined in `modules/preci/models/JobOrder.ts`. 19 fields.

Summary: Supported actions: autoCreateNcrFromTimeLog; batches; Mirror the QC Inspections page's CURRENT client-side filters/search so; Build the Mongo filter for the paginated NCRs grid, mirroring the page; createInspection; createQcBoardRouter; endSession; enrichRows. priority can be Low, Medium, High, Urgent. status can be Todo, InProgress, Blocked, Done, InQC, Dispatch, Closed.

## pl_job_order (MES (shop floor)) - fields

| Field | Shown in the UI as | Type | Meaning | Notes |
| --- | --- | --- | --- | --- |
| jobKey | Job | String |  |  |
| splitIndex |  | Number |  | required |
| displayNumber |  | String |  | required |
| projectId | Project, Job ID | String |  | required |
| projectRef |  | ObjectId |  | required; links to pl_project |
| sourceJobKey |  | String |  |  |
| runNo |  | Number |  |  |
| partNumber | Part Number | String |  |  |
| revision |  | String |  |  |
| zoho |  | object{soLineId, soNumber, soId, itemId} |  |  |
| processType | Process Type * | String |  | required; one of: CNC, Turning, SheetMetal, InjectionMolding, VacuumCasting, 3DP, Other |
| qtyOrdered |  | Number |  |  |
| dueDate | Due, Due Date | Date |  |  |
| priority | Priority | String |  | one of: Low, Medium, High, Urgent |
| status | Status | String |  | one of: Todo, InProgress, Blocked, Done, InQC, Dispatch, Closed |
| routing |  | array |  |  |
| isOutsourced |  | Boolean |  |  |
| supplierCardId |  | ObjectId |  | links to pl_supplier_job_card |
| inspectionStartVersion |  | Number |  |  |

## pl_job_order (MES (shop floor)) - status changes

- `batches` sets status to failed / closed / RELEASED / Ready to Dispatch / Planned (only when status is Unplanned / Cancelled / Ready to Dispatch / Dispatched)
- `buildNcrsListFilter` sets status to Rejected / In Stock / closed (only when status is all / closed / Rejected / Fully Used)
- `enrichRows` sets status to failed (only when status is Completed / SUPERSEDED)
- `getPostReworkVerificationStatus` sets status to passed
- `validationError` sets status to open

## pl_job_order (MES (shop floor)) - statuses and allowed values

- processType: CNC, Turning, SheetMetal, InjectionMolding, VacuumCasting, 3DP, Other
- priority: Low, Medium, High, Urgent
- status: Todo, InProgress, Blocked, Done, InQC, Dispatch, Closed

## pl_job_order (MES (shop floor)) - related entities

Referenced by: NCR, NonConformance, QualityInspection, TimeLog

## pl_job_order (MES (shop floor)) - backend logic

- `autoCreateNcrFromTimeLog` (modules/preci/services/autoCreateNcrFromTimeLog.ts)
- `batches` (modules/preci/routes/projects.ts)
- `buildInspectionsListFilter` (modules/preci/routes/inspections.ts): Mirror the QC Inspections page's CURRENT client-side filters/search so the paginated result set matches exactly what the user saw before (same fields, same semantics).
- `buildNcrsListFilter` (modules/preci/routes/qms.ncrs.ts): Build the Mongo filter for the paginated NCRs grid, mirroring the page's current client-side filters + free-text search (same fields, same semantics).
- `createInspection` (modules/preci/routes/inspections.ts)
- `createQcBoardRouter` (modules/preci/routes/qcBoard.ts)
- `endSession` (modules/preci/routes/wip.routes.test.ts)
- `enrichRows` (modules/preci/routes/projects.ts)
- `getPostReworkVerificationStatus` (modules/preci/services/postReworkVerification.ts)
- `jobKeyToProjectId` (modules/preci/services/resolveParentProjects.ts): Strip trailing -<splitIndex> from a jobKey to get the parent projectId string. Job keys look like "<projectId>-<n>" (e.g. "100.AB.260430-2") or just "<projectId>".
- `maybeAdvanceParentNcrOnReworkVerified` (modules/preci/routes/inspections.ts)
- `post` (modules/preci/routes/inspections.route.test.ts)
- `qcBoardMoveHandler` (modules/preci/routes/qcBoardMoves.ts)
- `qcReviewDispatchError` (modules/preci/services/qcReviewDispatchGuard.ts): Other job screens cannot bypass an outstanding QC review by changing status.
- `query` (modules/preci/services/qcReviewDispatchGuard.test.ts)
- `request` (modules/preci/routes/inspections.route.test.ts)
- `resolveParentProjects` (modules/preci/services/resolveParentProjects.ts): Resolve { _id, projectId, totalQty } of the parent pl_project for an array of jobOrderIds + jobKeys. Tries JobOrder.projectRef first, then falls back to looking up Project by projectId derived from jobKey. Returns a Map 
- `resolveSingleJobOrderForProject` (modules/preci/routes/inspections.ts)
- `update` (modules/preci/routes/qcBoard.test.ts)
- `validationError` (modules/preci/routes/projects.ts)
