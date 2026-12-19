# pl_tool_def (MES (shop floor))

Data entity `pl_tool_def` in the MES (shop floor) application. Defined in `modules/preci/models/ToolDefinition.ts`. 19 fields.

Summary: Supported actions: applyMovement; whoFrom.

## pl_tool_def (MES (shop floor)) - fields

| Field | Shown in the UI as | Type | Meaning | Notes |
| --- | --- | --- | --- | --- |
| kind |  | String |  | required; one of: MILL_CUTTER, DRILL, TAP, REAMER, CHAMFER, FACE_MILL, INSERT_MILL, PROBE, SAW, LATHE_INSERT, LATHE_BORING_BAR, LATHE_GROOVE, LATHE_PART, LATHE_THREAD, GAUGE, TOOL_HOLDER, OTHER |
| name | Item Name *, Project Name *, Name | String |  | required |
| manufacturer |  | String |  |  |
| manufacturerPartNo |  | String |  |  |
| diameterMm |  | Number |  |  |
| cornerRadiusMm |  | Number |  |  |
| angleDeg |  | Number |  |  |
| fluteCount |  | Number |  |  |
| fluteLengthMm |  | Number |  |  |
| overallLengthMm |  | Number |  |  |
| shankDiameterMm |  | Number |  |  |
| coating |  | String |  |  |
| coolantPref |  | String |  | one of: FLOOD, TSC, AIR, MQL, ANY |
| insertIsoCode |  | String |  |  |
| unitCost | Unit Cost ($) | Number |  |  |
| cribLocation |  | String |  |  |
| notes | Notes, Country | String |  |  |
| createdBy |  | String |  |  |
| updatedBy |  | String |  |  |

## pl_tool_def (MES (shop floor)) - status changes

- `whoFrom` sets status to RELEASED / LOADED / IN_CRIB / UNAVAILABLE

## pl_tool_def (MES (shop floor)) - statuses and allowed values

- kind: MILL_CUTTER, DRILL, TAP, REAMER, CHAMFER, FACE_MILL, INSERT_MILL, PROBE, SAW, LATHE_INSERT, LATHE_BORING_BAR, LATHE_GROOVE, LATHE_PART, LATHE_THREAD, GAUGE, TOOL_HOLDER, OTHER
- coolantPref: FLOOD, TSC, AIR, MQL, ANY

## pl_tool_def (MES (shop floor)) - related entities

Referenced by: pl_tool_movement

## pl_tool_def (MES (shop floor)) - backend logic

- `applyMovement` (modules/preci/services/toolLifecycle.ts)
- `whoFrom` (modules/preci/routes/tools.ts)
