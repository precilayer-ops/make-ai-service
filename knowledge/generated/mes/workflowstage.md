# WorkflowStage (MES (shop floor))

Data entity `WorkflowStage` in the MES (shop floor) application. Defined in `schemas/workflowStage.ts`. 7 fields.

Summary: status can be pending, in_progress, completed, skipped.

## WorkflowStage (MES (shop floor)) - fields

| Field | Shown in the UI as | Type | Meaning | Notes |
| --- | --- | --- | --- | --- |
| projectId | Project, Job ID | String |  | required; links to Project |
| stage |  | String |  | required |
| status | Status | String |  | required; one of: pending, in_progress, completed, skipped |
| startedAt |  | Date |  |  |
| completedAt |  | Date |  |  |
| assignedTo | Assigned To | ObjectId |  | links to User |
| notes | Notes, Country | String |  |  |

## WorkflowStage (MES (shop floor)) - statuses and allowed values

- status: pending, in_progress, completed, skipped
