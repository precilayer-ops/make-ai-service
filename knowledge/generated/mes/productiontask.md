# ProductionTask (MES (shop floor))

Data entity `ProductionTask` in the MES (shop floor) application. Defined in `schemas/productionTask.ts`. 22 fields.

Summary: status can be pending, awaiting_materials, ready, in_progress, paused, quality_hold, completed, skipped.

## ProductionTask (MES (shop floor)) - fields

| Field | Shown in the UI as | Type | Meaning | Notes |
| --- | --- | --- | --- | --- |
| jobOrderId |  | ObjectId |  | required; links to JobOrder |
| sequenceNumber |  | Number |  | required |
| operation |  | String |  | required |
| description | Description | String |  |  |
| workCenterId |  | ObjectId |  | links to WorkCenter |
| machineId |  | ObjectId |  | links to Machine |
| assignedTo | Assigned To | ObjectId |  | links to User |
| status | Status | String |  | required; one of: pending, awaiting_materials, ready, in_progress, paused, quality_hold, completed, skipped |
| plannedStartTime |  | Date |  |  |
| plannedEndTime |  | Date |  |  |
| estimatedTime |  | Number |  |  |
| actualTime |  | Number |  |  |
| setupTime |  | Number |  |  |
| cycleTime |  | Number |  |  |
| quantityCompleted |  | Number |  |  |
| quantityRejected |  | Number |  |  |
| startTime |  | Date |  |  |
| endTime |  | Date |  |  |
| notes | Notes, Country | String |  |  |
| tooling |  | array |  |  |
| fixtures |  | array |  |  |
| qualityCheckRequired |  | Boolean |  |  |

## ProductionTask (MES (shop floor)) - statuses and allowed values

- status: pending, awaiting_materials, ready, in_progress, paused, quality_hold, completed, skipped

## ProductionTask (MES (shop floor)) - related entities

Referenced by: QualityInspection, TimeLog
