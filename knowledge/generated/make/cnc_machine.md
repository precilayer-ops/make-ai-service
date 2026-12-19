# cnc_machine (MAKE (ERP))

Data entity `cnc_machine` in the MAKE (ERP) application. Defined in `models/CNC Models/machinesModel.js`. 25 fields.

Summary: Supported actions: deleteMachine; getAllMachine; getAllMaterialsList; getCncMachineDataById; getMachineCosts; getlAllMachineByPopulation; showPricingAccordingToCurrency; upsertMachine.

## cnc_machine (MAKE (ERP)) - fields

| Field | Shown in the UI as | Type | Meaning | Notes |
| --- | --- | --- | --- | --- |
| cnc_machine |  | String |  | required |
| cnc_max_platform_length_mm |  | Number |  |  |
| cnc_max_platform_width_mm |  | Number |  |  |
| cnc_max_platform_height_mm |  | Number |  |  |
| cnc_max_paltform_diameter_mm |  | Number |  |  |
| cnc_single_part_max_wt_kg |  | Number |  |  |
| cnc_materials |  | array |  | links to cnc_material |
| cnc_per_hr_cost1 |  | Number |  |  |
| cnc_per_hr_cost2 |  | Number |  |  |
| cnc_per_hr_cost3 |  | Number |  |  |
| cnc_set_up_feature_cost1 |  | Number |  |  |
| cnc_min_set_up_cost1 |  | Number |  |  |
| cnc_set_up_feature_cost2 |  | Number |  |  |
| cnc_min_set_up_cost2 |  | Number |  |  |
| cnc_set_up_feature_cost3 |  | Number |  |  |
| cnc_min_set_up_cost3 |  | Number |  |  |
| cnc_program_feature_cost1 |  | Number |  |  |
| cnc_min_program_cost1 |  | Number |  |  |
| cnc_program_feature_cost2 |  | Number |  |  |
| cnc_min_program_cost2 |  | Number |  |  |
| cnc_program_feature_cost3 |  | Number |  |  |
| cnc_min_program_cost3 |  | Number |  |  |
| cnc_per_thread_cost1 |  | Number |  |  |
| cnc_per_thread_cost2 |  | Number |  |  |
| cnc_per_thread_cost3 |  | Number |  |  |

## cnc_machine (MAKE (ERP)) - related entities

Referenced by: cnc_material_machine_mrr

## cnc_machine (MAKE (ERP)) - API endpoints

| Method | Path | Handler | Permission | File |
| --- | --- | --- | --- | --- |
| POST | /admin/cnc/mc/upsert | upsertMachine |  | routes/AdminRoute.js |
| DELETE | /admin/cnc/mc/:id | deleteMachine |  | routes/AdminRoute.js |
| GET | /masters/materials-list | getAllMaterialsList |  | routes/common/commonMastersRoutes.js |
| GET | /masters/cnc/get-all-machine-with-population | getlAllMachineByPopulation |  | routes/common/commonMastersRoutes.js |
| GET | /masters/cnc/mc/get-machine-data-by-id/:id | getCncMachineDataById |  | routes/common/commonMastersRoutes.js |
| GET | /masters/cnc/mc/get-all | getAllMachine |  | routes/common/commonMastersRoutes.js |
| GET | /masters/cnc/mc/get-options/:id | getMachineCosts |  | routes/common/commonMastersRoutes.js |

## cnc_machine (MAKE (ERP)) - backend logic

- `deleteMachine` (controllers/admin/index.js)
- `getAllMachine` (controllers/common/commonMastersController.js)
- `getAllMaterialsList` (controllers/common/commonMastersController.js)
- `getCncMachineDataById` (controllers/common/commonMastersController.js)
- `getMachineCosts` (controllers/common/commonMastersController.js)
- `getlAllMachineByPopulation` (controllers/common/commonMastersController.js)
- `showPricingAccordingToCurrency` (controllers/commanController.js)
- `upsertMachine` (controllers/admin/index.js)
