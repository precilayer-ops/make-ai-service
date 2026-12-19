# pl_pm_work_order (MES (shop floor))

Data entity `pl_pm_work_order` in the MES (shop floor) application. Defined in `modules/preci/models/PreventiveMaintenance.ts`. 33 fields.

Summary: Supported actions: addFrequency. status can be Scheduled, Overdue, In Progress, Completed, Cancelled.

## pl_pm_work_order (MES (shop floor)) - fields

| Field | Shown in the UI as | Type | Meaning | Notes |
| --- | --- | --- | --- | --- |
| planId |  | ObjectId |  | required; links to pl_pm_plan |
| resourceId |  | ObjectId |  | required; links to pl_machine |
| resourceCode |  | String |  | required |
| resourceName |  | String |  | required |
| title | Title | String |  | required |
| type | Type | String |  | required |
| priority | Priority | String |  |  |
| description | Description | String |  |  |
| checklist |  | array |  |  |
| estimatedDurationMinutes |  | Number |  |  |
| scheduledDate |  | Date |  | required |
| status | Status | String |  | one of: Scheduled, Overdue, In Progress, Completed, Cancelled |
| startedAt |  | Date |  |  |
| startedBy |  | String |  |  |
| completedAt |  | Date |  |  |
| completedBy |  | String |  |  |
| actualDurationMinutes |  | Number |  |  |
| findings |  | String |  |  |
| actionsTaken |  | String |  |  |
| partsReplaced |  | String |  |  |
| measurementsRecorded |  | String |  |  |
| conditionBefore |  | String |  |  |
| conditionAfter |  | String |  |  |
| followUpRequired |  | Boolean |  |  |
| followUpNotes |  | String |  |  |
| nonConformanceRaised |  | Boolean |  |  |
| nonConformanceRef |  | String |  |  |
| signOffBy |  | String |  |  |
| signOffDate |  | Date |  |  |
| verifiedBy |  | String |  |  |
| verificationDate |  | Date |  |  |
| nextDueDate |  | Date |  |  |
| notes | Notes, Country | String |  |  |

## pl_pm_work_order (MES (shop floor)) - status changes

- `addFrequency` sets status to Overdue / Scheduled / Completed / In Progress / Cancelled (only when status is Scheduled / Completed)

## pl_pm_work_order (MES (shop floor)) - statuses and allowed values

- status: Scheduled, Overdue, In Progress, Completed, Cancelled

## pl_pm_work_order (MES (shop floor)) - backend logic

- `addFrequency` (modules/preci/routes/preventiveMaintenance.ts)
