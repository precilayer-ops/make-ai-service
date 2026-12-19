# Settings (MES (shop floor))

Data entity `Settings` in the MES (shop floor) application. Defined in `modules/preci/models/Settings.ts`. 5 fields.

Summary: Supported actions: computeFinalRow; countWorkingDays; finalizeBucket.

## Settings (MES (shop floor)) - fields

| Field | Shown in the UI as | Type | Meaning | Notes |
| --- | --- | --- | --- | --- |
| mhr |  | Number |  |  |
| margin |  | Number |  |  |
| minimumOrderINR |  | Number |  |  |
| threeDP |  | String[] |  |  |
| workingDays |  | Number[] |  |  |

## Settings (MES (shop floor)) - backend logic

- `computeFinalRow` (modules/preci/services/pricing.ts)
- `countWorkingDays` (modules/preci/routes/reports.ts)
- `finalizeBucket` (modules/preci/routes/reports.ts)
