# pl_crib_location (MES (shop floor))

Data entity `pl_crib_location` in the MES (shop floor) application. Defined in `modules/preci/models/CribLocation.ts`. 1 fields.

Summary: Supported actions: whoFrom.

## pl_crib_location (MES (shop floor)) - fields

| Field | Shown in the UI as | Type | Meaning | Notes |
| --- | --- | --- | --- | --- |
| code | Code | String |  | required |

## pl_crib_location (MES (shop floor)) - status changes

- `whoFrom` sets status to RELEASED / LOADED / IN_CRIB / UNAVAILABLE

## pl_crib_location (MES (shop floor)) - backend logic

- `whoFrom` (modules/preci/routes/tools.ts)
