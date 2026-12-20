# pl_shift_roster (MES (shop floor))

Data entity `pl_shift_roster` in the MES (shop floor) application. Defined in `modules/preci/models/ShiftRoster.ts`. 5 fields.

Summary: no endpoints or screens were linked to this entity.

## pl_shift_roster (MES (shop floor)) - fields

| Field | Shown in the UI as | Type | Meaning | Notes |
| --- | --- | --- | --- | --- |
| date | Date | Date |  | required |
| shift | Shift | String |  | required; one of: Day, DayOT, Night, NightOT |
| machineId |  | String |  |  |
| operatorName |  | String |  | required |
| notes | Notes, Country | String |  |  |

## pl_shift_roster (MES (shop floor)) - statuses and allowed values

- shift: Day, DayOT, Night, NightOT
