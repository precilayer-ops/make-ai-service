# DowntimeLog (MES (shop floor))

Data entity `DowntimeLog` in the MES (shop floor) application. Defined in `schemas/downtimeLog.ts`. 10 fields.

Summary: Supported actions: detectShiftType; finalizeBucket.

## DowntimeLog (MES (shop floor)) - fields

| Field | Shown in the UI as | Type | Meaning | Notes |
| --- | --- | --- | --- | --- |
| reason | Reason | String |  | required |
| durationMinutes | Duration (min) | Number |  | required |
| date | Date | Date |  | required |
| shift | Shift | String |  | required; one of: Day, Night, OT |
| machineCode |  | String |  |  |
| projectId | Project, Job ID | String |  |  |
| setupNo | Setup | String |  |  |
| operatorName |  | String |  | required |
| notes | Notes, Country | String |  |  |
| source | Source | String |  |  |

## DowntimeLog (MES (shop floor)) - status changes

- `detectShiftType` sets status to open

## DowntimeLog (MES (shop floor)) - statuses and allowed values

- shift: Day, Night, OT

## DowntimeLog (MES (shop floor)) - backend logic

- `detectShiftType` (modules/preci/routes/operator-kiosk.ts)
- `finalizeBucket` (modules/preci/routes/reports.ts)
