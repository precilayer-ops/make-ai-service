# pl_operator_unavail (MES (shop floor))

Data entity `pl_operator_unavail` in the MES (shop floor) application. Defined in `modules/preci/models/OperatorUnavailability.ts`. 4 fields.

Summary: Supported actions: finalizeBucket.

## pl_operator_unavail (MES (shop floor)) - fields

| Field | Shown in the UI as | Type | Meaning | Notes |
| --- | --- | --- | --- | --- |
| date | Date | Date |  | required |
| operatorName |  | String |  | required |
| reason | Reason | String |  | one of: Holiday, Not Available, Sick Leave, Training |
| notes | Notes, Country | String |  |  |

## pl_operator_unavail (MES (shop floor)) - statuses and allowed values

- reason: Holiday, Not Available, Sick Leave, Training

## pl_operator_unavail (MES (shop floor)) - backend logic

- `finalizeBucket` (modules/preci/routes/reports.ts)
