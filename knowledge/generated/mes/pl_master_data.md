# pl_master_data (MES (shop floor))

Data entity `pl_master_data` in the MES (shop floor) application. Defined in `modules/preci/models/MasterData.ts`. 29 fields.

Summary: Supported actions: detectShiftType; finalizeBucket; inProdWin; isSetup; Match a free-text name to a master-data value within a category; Normalize a salaryEffectiveFrom input to UTC start-of-day so day-level; read; sortStr.

## pl_master_data (MES (shop floor)) - fields

| Field | Shown in the UI as | Type | Meaning | Notes |
| --- | --- | --- | --- | --- |
| category | Category | String |  | required; one of: material, grade, special_process, operator, finish, external_process, activity_type, carrier, shipment_type, downtime_reason |
| value |  | String |  | required |
| label |  | String |  | required |
| parentCategory |  | String |  |  |
| parentValue |  | String |  |  |
| sortOrder |  | Number |  |  |
| isActive |  | Boolean |  |  |
| pin |  | String |  |  |
| pinFailCount |  | Number |  |  |
| pinLockedUntil |  | Date |  |  |
| description | Description | String |  |  |
| color |  | String |  |  |
| manualReview | Color | Boolean |  |  |
| materialNo |  | String |  |  |
| density |  | Number |  |  |
| hardness |  | Number |  |  |
| hardnessScale |  | String |  |  |
| hourlyRate | Hourly Rate (₹) | Number |  |  |
| monthlySalary |  | Number |  |  |
| salaryHistory |  | Date |  | required |
| perKgCost1 |  | Number |  |  |
| minCost1 |  | Number |  |  |
| leadTime1 |  | Number |  |  |
| perKgCost2 |  | Number |  |  |
| minCost2 |  | Number |  |  |
| leadTime2 |  | Number |  |  |
| perKgCost3 |  | Number |  |  |
| minCost3 |  | Number |  |  |
| leadTime3 |  | Number |  |  |

## pl_master_data (MES (shop floor)) - status changes

- `detectShiftType` sets status to open
- `sortStr` sets status to Pending Inspection / Rejected / In Stock / Fully Used / Partially Used (only when status is Ordered / Pending Inspection / closed / Fully Used)

## pl_master_data (MES (shop floor)) - statuses and allowed values

- category: material, grade, special_process, operator, finish, external_process, activity_type, carrier, shipment_type, downtime_reason

## pl_master_data (MES (shop floor)) - backend logic

- `detectShiftType` (modules/preci/routes/operator-kiosk.ts)
- `detectShiftType` (modules/preci/routes/timelogs.ts)
- `finalizeBucket` (modules/preci/routes/reports.ts)
- `inProdWin` (modules/preci/routes/reports.ts)
- `isSetup` (modules/preci/routes/reports.ts)
- `matchMaster` (modules/preci/routes/integrations.ts): Match a free-text name to a master-data value within a category. Returns the matched `value` if found (case-insensitive on value or label); otherwise returns the trimmed raw input so nothing is lost when there's no maste
- `normalizeEffectiveFrom` (modules/preci/routes/master-data.ts): Normalize a salaryEffectiveFrom input to UTC start-of-day so day-level comparisons in the reports endpoint are timezone-stable. If the caller passed a YYYY-MM-DD string we anchor to that day's UTC midnight; if they passe
- `read` (modules/preci/routes/history-reads.test.ts)
- `sortStr` (modules/preci/routes/rawMaterials.ts)
