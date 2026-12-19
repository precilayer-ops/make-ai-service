# pl_machine (MES (shop floor))

Data entity `pl_machine` in the MES (shop floor) application. Defined in `modules/preci/models/Machine.ts`. 54 fields.

Summary: Supported actions: addFrequency; detectShiftType; expectedPayForOperator; finalizeBucket; Returns JO-level final {produced, rejected} if captured, else null; inProdWin; isSetup; read. status can be Available, Running, Down, Maintenance, Reserved, Retired.

## pl_machine (MES (shop floor)) - fields

| Field | Shown in the UI as | Type | Meaning | Notes |
| --- | --- | --- | --- | --- |
| code | Code | String |  | required |
| name | Item Name *, Project Name *, Name | String |  | required |
| category | Category | String |  | required; one of: CNC_MILL, CNC_LATHE, QA_CMM, OTHER |
| type | Type | String |  |  |
| status | Status | String |  | one of: Available, Running, Down, Maintenance, Reserved, Retired |
| capacityHoursPerDay |  | Number |  |  |
| shifts |  | String |  | one of: Day, DayOT, Night, NightOT |
| location |  | String |  |  |
| manufacturer |  | String |  |  |
| model |  | String |  |  |
| serialNumber |  | String |  |  |
| notes | Notes, Country | String |  |  |
| hourlyRate | Hourly Rate (₹) | Number |  |  |
| lastMaintenanceDate |  | Date |  |  |
| nextMaintenanceDue |  | Date |  |  |
| lastCalibrationDate |  | Date |  |  |
| nextCalibrationDue |  | Date |  |  |
| controllerBrand |  | String |  |  |
| defaultPostProfile |  | String |  |  |
| programNumberingRule |  | String |  |  |
| supportsToolLengthOffset |  | Boolean |  |  |
| supportsToolDiameterWearOffset |  | Boolean |  |  |
| toolAssignmentMode |  | String |  | one of: FIXED, KIT_BASED, ADHOC |
| defaultToolSetId |  | String |  |  |
| axisCount |  | Number |  |  |
| travelX |  | Number |  |  |
| travelY |  | Number |  |  |
| travelZ |  | Number |  |  |
| spindleTaper |  | String |  | one of: CAT40, BT40, CAT50, HSK, Other |
| maxSpindleRpm |  | Number |  |  |
| toolMagazineCapacity |  | Number |  |  |
| throughSpindleCoolant |  | Boolean |  |  |
| millCoolantTypes |  | array |  |  |
| probeInstalled |  | Boolean |  |  |
| toolSetterInstalled |  | Boolean |  |  |
| fourthAxisAvailable |  | Boolean |  |  |
| fifthAxisAvailable |  | Boolean |  |  |
| latheType |  | array |  |  |
| chuckSize |  | Number |  |  |
| maxTurningDiameter |  | Number |  |  |
| maxTurningLength |  | Number |  |  |
| spindleMaxRpm |  | Number |  |  |
| toolingInterface |  | String |  | one of: BMT, VDI, Gang, Other |
| turretStationCount |  | Number |  |  |
| liveToolMaxRpm |  | Number |  |  |
| partsCatcher |  | Boolean |  |  |
| throughCoolant |  | Boolean |  |  |
| latheCoolantTypes |  | array |  |  |
| qaType |  | String |  | one of: CMM, Vision, Height Gauge, Other |
| envelopeX |  | Number |  |  |
| envelopeY |  | Number |  |  |
| envelopeZ |  | Number |  |  |
| probeType |  | String |  |  |
| qaSoftware |  | String |  |  |

## pl_machine (MES (shop floor)) - status changes

- `addFrequency` sets status to Overdue / Scheduled / Completed / In Progress / Cancelled (only when status is Scheduled / Completed)
- `detectShiftType` sets status to open

## pl_machine (MES (shop floor)) - statuses and allowed values

- category: CNC_MILL, CNC_LATHE, QA_CMM, OTHER
- status: Available, Running, Down, Maintenance, Reserved, Retired
- shifts: Day, DayOT, Night, NightOT
- toolAssignmentMode: FIXED, KIT_BASED, ADHOC
- spindleTaper: CAT40, BT40, CAT50, HSK, Other
- toolingInterface: BMT, VDI, Gang, Other
- qaType: CMM, Vision, Height Gauge, Other

## pl_machine (MES (shop floor)) - related entities

Referenced by: pl_pm_plan, pl_pm_work_order, pl_tool_movement

## pl_machine (MES (shop floor)) - backend logic

- `addFrequency` (modules/preci/routes/preventiveMaintenance.ts)
- `detectShiftType` (modules/preci/routes/operator-kiosk.ts)
- `detectShiftType` (modules/preci/routes/timelogs.ts)
- `expectedPayForOperator` (modules/preci/routes/reports.ts)
- `finalizeBucket` (modules/preci/routes/reports.ts)
- `getFinal` (modules/preci/routes/reports.ts): Returns JO-level final {produced, rejected} if captured, else null.
- `inProdWin` (modules/preci/routes/reports.ts)
- `isSetup` (modules/preci/routes/reports.ts)
- `read` (modules/preci/routes/history-reads.test.ts)
