# pl_tool_reservation (MES (shop floor))

Data entity `pl_tool_reservation` in the MES (shop floor) application. Defined in `modules/preci/models/ToolReservation.ts`. 8 fields.

Summary: Supported actions: whoFrom. status can be REQUESTED, RESERVED, PICKED, LOADED, RELEASED, CANCELLED. priority can be LOW, NORMAL, HIGH.

## pl_tool_reservation (MES (shop floor)) - fields

| Field | Shown in the UI as | Type | Meaning | Notes |
| --- | --- | --- | --- | --- |
| jobId |  | String |  | required |
| toolAssemblyId |  | ObjectId |  | required; links to pl_tool_assembly |
| quantity | Quantity * | Number |  |  |
| status | Status | String |  | one of: REQUESTED, RESERVED, PICKED, LOADED, RELEASED, CANCELLED |
| neededBy |  | Date |  |  |
| priority | Priority | String |  | one of: LOW, NORMAL, HIGH |
| createdBy |  | String |  |  |
| notes | Notes, Country | String |  |  |

## pl_tool_reservation (MES (shop floor)) - status changes

- `whoFrom` sets status to RELEASED / LOADED / IN_CRIB / UNAVAILABLE

## pl_tool_reservation (MES (shop floor)) - statuses and allowed values

- status: REQUESTED, RESERVED, PICKED, LOADED, RELEASED, CANCELLED
- priority: LOW, NORMAL, HIGH

## pl_tool_reservation (MES (shop floor)) - backend logic

- `whoFrom` (modules/preci/routes/tools.ts)
