# pl_project_code (MES (shop floor))

Data entity `pl_project_code` in the MES (shop floor) application. Defined in `modules/preci/models/ProjectCode.ts`. 20 fields.

Summary: Supported actions: Guard for the /project-codes router: block mutations to a locked code ; Collect every project-family code a request could touch, then reject i; getLockedCodes; isCodeLocked; ownedByThisSo; read; userLabel.

## pl_project_code (MES (shop floor)) - fields

| Field | Shown in the UI as | Type | Meaning | Notes |
| --- | --- | --- | --- | --- |
| code | Code | String |  | required |
| description | Description | String |  |  |
| customer |  | String |  |  |
| notes | Notes, Country | String |  |  |
| startDate | SO/Project Date | Date |  |  |
| dueDate | Due, Due Date | Date |  |  |
| createdBy |  | String |  |  |
| createdOn |  | Date |  |  |
| dispatches |  | DispatchSchema[] |  |  |
| erpSalesOrderId |  | String |  |  |
| erpSource |  | String |  |  |
| feasibilityStatus |  | String |  | one of: pending, submitted, approved |
| feasibilityForm |  | Mixed |  |  |
| feasibilitySubmittedBy |  | String |  |  |
| feasibilitySubmittedAt |  | Date |  |  |
| feasibilityApprovedBy |  | String |  |  |
| feasibilityApprovedAt |  | Date |  |  |
| feasibilityRoute |  | String[] |  |  |
| feasibilityStage |  | String |  |  |
| feasibilityApprovals |  | Mixed |  |  |

## pl_project_code (MES (shop floor)) - statuses and allowed values

- feasibilityStatus: pending, submitted, approved

## pl_project_code (MES (shop floor)) - backend logic

- `feasibilityGateProjectCodes` (modules/preci/middleware/feasibilityGate.ts): Guard for the /project-codes router: block mutations to a locked code doc itself (edit / delete / dispatch schedule changes).
- `feasibilityGateProjects` (modules/preci/middleware/feasibilityGate.ts): Collect every project-family code a request could touch, then reject if any of them is locked. Works across the varied route shapes in projects.ts: :id/...            → job Mongo _id      → baseProjectId reorder(-externa
- `getLockedCodes` (modules/preci/middleware/feasibilityGate.ts)
- `isCodeLocked` (modules/preci/middleware/feasibilityGate.ts)
- `ownedByThisSo` (modules/preci/routes/integrations.ts)
- `read` (modules/preci/routes/history-reads.test.ts)
- `userLabel` (modules/preci/routes/feasibility.ts)
