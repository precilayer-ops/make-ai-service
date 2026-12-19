# pl_holidays (MES (shop floor))

Data entity `pl_holidays` in the MES (shop floor) application. Defined in `modules/preci/models/Holiday.ts`. 3 fields.

Summary: Supported actions: countWorkingDays; finalizeBucket.

## pl_holidays (MES (shop floor)) - fields

| Field | Shown in the UI as | Type | Meaning | Notes |
| --- | --- | --- | --- | --- |
| date | Date | Date |  | required |
| name | Item Name *, Project Name *, Name | String |  | required |
| recurring |  | Boolean |  |  |

## pl_holidays (MES (shop floor)) - backend logic

- `countWorkingDays` (modules/preci/routes/reports.ts)
- `finalizeBucket` (modules/preci/routes/reports.ts)
