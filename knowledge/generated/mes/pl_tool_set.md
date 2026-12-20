# pl_tool_set (MES (shop floor))

Data entity `pl_tool_set` in the MES (shop floor) application. Defined in `modules/preci/models/ToolSet.ts`. 4 fields.

Summary: Supported actions: whoFrom.

## pl_tool_set (MES (shop floor)) - fields

| Field | Shown in the UI as | Type | Meaning | Notes |
| --- | --- | --- | --- | --- |
| name | Item Name *, Project Name *, Name | String |  | required |
| machineCategory |  | String |  | required; one of: CNC_MILL, CNC_LATHE |
| description | Description | String |  |  |
| items |  | array |  | links to pl_tool_assembly |

## pl_tool_set (MES (shop floor)) - status changes

- `whoFrom` sets status to RELEASED / LOADED / IN_CRIB / UNAVAILABLE

## pl_tool_set (MES (shop floor)) - statuses and allowed values

- machineCategory: CNC_MILL, CNC_LATHE

## pl_tool_set (MES (shop floor)) - backend logic

- `whoFrom` (modules/preci/routes/tools.ts)
