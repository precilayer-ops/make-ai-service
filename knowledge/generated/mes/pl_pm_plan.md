# pl_pm_plan (MES (shop floor))

Data entity `pl_pm_plan` in the MES (shop floor) application. Defined in `modules/preci/models/PreventiveMaintenance.ts`. 15 fields.

Summary: type can be Preventive Maintenance, Calibration, Inspection, Lubrication, Safety Check. priority can be Critical, High, Medium, Low.

## pl_pm_plan (MES (shop floor)) - fields

| Field | Shown in the UI as | Type | Meaning | Notes |
| --- | --- | --- | --- | --- |
| resourceId |  | ObjectId |  | required; links to pl_machine |
| resourceCode |  | String |  | required |
| resourceName |  | String |  | required |
| title | Title | String |  | required |
| type | Type | String |  | required; one of: Preventive Maintenance, Calibration, Inspection, Lubrication, Safety Check |
| description | Description | String |  |  |
| frequencyValue |  | Number |  | required |
| frequencyUnit |  | String |  | required; one of: days, weeks, months, years, hours |
| checklist |  | array |  |  |
| priority | Priority | String |  | one of: Critical, High, Medium, Low |
| estimatedDurationMinutes |  | Number |  |  |
| isActive |  | Boolean |  |  |
| lastCompletedDate |  | Date |  |  |
| nextDueDate |  | Date |  | required |
| createdBy |  | String |  |  |

## pl_pm_plan (MES (shop floor)) - statuses and allowed values

- type: Preventive Maintenance, Calibration, Inspection, Lubrication, Safety Check
- frequencyUnit: days, weeks, months, years, hours
- priority: Critical, High, Medium, Low

## pl_pm_plan (MES (shop floor)) - related entities

Referenced by: pl_pm_work_order
