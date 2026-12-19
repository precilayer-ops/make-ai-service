# pl_tool_movement (MES (shop floor))

Data entity `pl_tool_movement` in the MES (shop floor) application. Defined in `modules/preci/models/ToolLifecycleMovement.ts`. 13 fields.

Summary: Supported actions: applyMovement; whoFrom.

## pl_tool_movement (MES (shop floor)) - fields

| Field | Shown in the UI as | Type | Meaning | Notes |
| --- | --- | --- | --- | --- |
| toolDefinitionId |  | ObjectId |  | links to pl_tool_def |
| toolAssemblyId |  | ObjectId |  | links to pl_tool_assembly |
| quantity | Quantity * | Number |  | required |
| fromStatus |  | String |  | required |
| toStatus |  | String |  | required |
| reason | Reason | String |  | required |
| jobId |  | String |  |  |
| machineId |  | ObjectId |  | links to pl_machine |
| slotId |  | ObjectId |  | links to pl_machine_tool_slot |
| unitCost | Unit Cost ($) | Number |  |  |
| totalCost | Total Cost (₹) | Number |  |  |
| notes | Notes, Country | String |  |  |
| performedBy |  | String |  |  |

## pl_tool_movement (MES (shop floor)) - status changes

- `whoFrom` sets status to RELEASED / LOADED / IN_CRIB / UNAVAILABLE

## pl_tool_movement (MES (shop floor)) - backend logic

- `applyMovement` (modules/preci/services/toolLifecycle.ts)
- `whoFrom` (modules/preci/routes/tools.ts)
