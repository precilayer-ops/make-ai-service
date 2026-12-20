# TimeLog (MES (shop floor))

Data entity `TimeLog` in the MES (shop floor) application. Defined in `schemas/timeLog.ts`. 26 fields.

Summary: Supported actions: Returns the set of projectIds that have at least one TimeLog whose clo; Intersection of (projStart, projEnd) and (prodStart, prodEnd) as a Mon; Build Map<projectId → earliest TimeLog; Build a Mongo filter for the Project collection from standard filters; operator, machine, shift, and raw-material lot/heat/batch traceability; detectShiftType; endSession; finalizeBucket.

## TimeLog (MES (shop floor)) - fields

| Field | Shown in the UI as | Type | Meaning | Notes |
| --- | --- | --- | --- | --- |
| projectId | Project, Job ID | String |  |  |
| setupNo | Setup | String |  |  |
| machineCode |  | String |  |  |
| operatorName |  | String |  |  |
| createdByName |  | String |  |  |
| shiftType |  | String |  | one of: Day, Night, OT |
| jobKey | Job | String |  |  |
| jobOrderId |  | ObjectId |  | links to pl_job_order |
| operationSeq |  | Number |  |  |
| productionTaskId |  | ObjectId |  | links to ProductionTask |
| employeeId |  | ObjectId |  | links to User |
| clockInTime |  | Date |  | required |
| clockOutTime |  | Date |  |  |
| totalHours | Hours | Number |  |  |
| laborRate |  | Number |  |  |
| machineRate |  | Number |  |  |
| totalCost | Total Cost (₹) | Number |  |  |
| activityType |  | String |  |  |
| notes | Notes, Country | String |  |  |
| approved |  | Boolean |  |  |
| approvedBy |  | ObjectId |  | links to User |
| source | Source | String |  |  |
| qtyProduced |  | Number |  |  |
| qtyAccepted |  | Number |  |  |
| qtyRejected |  | Number |  |  |
| autoNcrId |  | ObjectId |  | links to NCR |

## TimeLog (MES (shop floor)) - status changes

- `detectShiftType` sets status to open

## TimeLog (MES (shop floor)) - statuses and allowed values

- shiftType: Day, Night, OT

## TimeLog (MES (shop floor)) - backend logic

- `buildJobsInProductionWindow` (modules/preci/routes/reports.ts): Returns the set of projectIds that have at least one TimeLog whose clockInTime falls inside the active project/production-date window. Used for "show jobs in every month they had production activity" inclusion — not just
- `buildLogWindow` (modules/preci/routes/reports.ts): Intersection of (projStart, projEnd) and (prodStart, prodEnd) as a Mongo range clause for TimeLog.clockInTime. Returns undefined when neither date filter is supplied. Used to clip per-job aggregations so a job that ran a
- `buildProductionStartMap` (modules/preci/routes/reports.ts): Build Map<projectId → earliest TimeLog.clockInTime> for the given Job IDs. Production date is the actual first clock-in on the shop floor for that specific Job ID (sibling jobs in the same project family will differ).
- `buildProjectFilter` (modules/preci/routes/reports.ts): Build a Mongo filter for the Project collection from standard filters.
- `buildTraceabilitySnapshot` (modules/preci/services/buildTraceabilitySnapshot.ts): operator, machine, shift, and raw-material lot/heat/batch traceability without the user having to type any of it. Inputs are loose because we may have a JO ObjectId, a jobKey string, a projectId string, or only the paren
- `detectShiftType` (modules/preci/routes/operator-kiosk.ts)
- `detectShiftType` (modules/preci/routes/timelogs.ts)
- `endSession` (modules/preci/routes/wip.routes.test.ts)
- `finalizeBucket` (modules/preci/routes/reports.ts)
- `getFinal` (modules/preci/routes/reports.ts): Returns JO-level final {produced, rejected} if captured, else null.
- `inProdWin` (modules/preci/routes/reports.ts)
- `isSetup` (modules/preci/routes/reports.ts)
- `maybeBuildProductionStartMap` (modules/preci/routes/reports.ts): Skip the TimeLog round-trip when no production-date filter is active.
- `post` (modules/preci/routes/inspections.route.test.ts)
- `read` (modules/preci/routes/history-reads.test.ts)
- `request` (modules/preci/routes/inspections.route.test.ts)
- `selector` (modules/preci/routes/history-reads.test.ts)
