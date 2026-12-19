# Machine (MES (shop floor))

Data entity `Machine` in the MES (shop floor) application. Defined in `schemas/machine.ts`. 15 fields.

Summary: type can be cnc_mill, cnc_lathe, printer_3d, laser_cutter, injection_mold, assembly_station, inspection_station, other. status can be active, standby, offline, maintenance, down, retired.

## Machine (MES (shop floor)) - fields

| Field | Shown in the UI as | Type | Meaning | Notes |
| --- | --- | --- | --- | --- |
| machineNumber |  | String |  | required |
| name | Item Name *, Project Name *, Name | String |  | required |
| type | Type | String |  | required; one of: cnc_mill, cnc_lathe, printer_3d, laser_cutter, injection_mold, assembly_station, inspection_station, other |
| manufacturer |  | String |  |  |
| model |  | String |  |  |
| serialNumber |  | String |  |  |
| workCenterId |  | ObjectId |  | links to WorkCenter |
| status | Status | String |  | required; one of: active, standby, offline, maintenance, down, retired |
| specifications |  | Mixed |  |  |
| capabilities |  | array |  |  |
| hourlyRate | Hourly Rate (₹) | Number |  |  |
| lastMaintenance |  | Date |  |  |
| nextMaintenanceDue |  | Date |  |  |
| utilization |  | Number |  |  |
| notes | Notes, Country | String |  |  |

## Machine (MES (shop floor)) - statuses and allowed values

- type: cnc_mill, cnc_lathe, printer_3d, laser_cutter, injection_mold, assembly_station, inspection_station, other
- status: active, standby, offline, maintenance, down, retired

## Machine (MES (shop floor)) - related entities

Referenced by: ProductionTask
