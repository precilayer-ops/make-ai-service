# WorkCenter (MES (shop floor))

Data entity `WorkCenter` in the MES (shop floor) application. Defined in `schemas/workCenter.ts`. 9 fields.

Summary: type can be machining, assembly, inspection, packaging, finishing, other.

## WorkCenter (MES (shop floor)) - fields

| Field | Shown in the UI as | Type | Meaning | Notes |
| --- | --- | --- | --- | --- |
| code | Code | String |  | required |
| name | Item Name *, Project Name *, Name | String |  | required |
| description | Description | String |  |  |
| type | Type | String |  | required; one of: machining, assembly, inspection, packaging, finishing, other |
| capacity |  | Number |  | required |
| supervisorId |  | ObjectId |  | links to User |
| isActive |  | Boolean |  |  |
| location |  | String |  |  |
| notes | Notes, Country | String |  |  |

## WorkCenter (MES (shop floor)) - statuses and allowed values

- type: machining, assembly, inspection, packaging, finishing, other

## WorkCenter (MES (shop floor)) - related entities

Referenced by: Machine, ProductionTask
