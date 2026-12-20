# FxRate (MES (shop floor))

Data entity `FxRate` in the MES (shop floor) application. Defined in `modules/preci/models/FxRate.ts`. 3 fields.

Summary: Supported actions: computeFinalRow.

## FxRate (MES (shop floor)) - fields

| Field | Shown in the UI as | Type | Meaning | Notes |
| --- | --- | --- | --- | --- |
| base |  | String |  |  |
| USD |  | Number |  | required |
| EUR |  | Number |  | required |

## FxRate (MES (shop floor)) - backend logic

- `computeFinalRow` (modules/preci/services/pricing.ts)
