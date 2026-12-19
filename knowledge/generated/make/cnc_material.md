# cnc_material (MAKE (ERP))

Data entity `cnc_material` in the MAKE (ERP) application. Defined in `models/CNC Models/materialsModel.js`. 20 fields.

Summary: Supported actions: deleteCncMaterial; getAllMaterialData; getAllMaterialsList; getMaterialDataById; getMaterialDataByIdWithoutPouplate; getMaterialOptionsWithId; showPricingAccordingToCurrency; cnc material.

## cnc_material (MAKE (ERP)) - fields

| Field | Shown in the UI as | Type | Meaning | Notes |
| --- | --- | --- | --- | --- |
| cnc_material |  | String |  |  |
| cnc_grade | Grade | String |  |  |
| cnc_material_desc | Description | String |  |  |
| cnc_hardening | Hardness | Number |  |  |
| cnc_hardening_scale |  | String |  |  |
| cnc_material_number | Material no. | String |  |  |
| cnc_material_density_gms_cm3 | Density (g/cm³) | Number |  |  |
| cnc_material_review | Review Material | Boolean |  |  |
| cnc_surface_finish | Surface Finish | array |  | links to cnc_surface_finish |
| cnc_heat_treatment |  | array |  | links to cnc_heat_treatment |
| cnc_tolerance |  | array |  | links to cnc_tolerance |
| cnc_part_marking |  | array |  | links to cnc_part_marking |
| cnc_internal_corners |  | array |  | links to cnc_internal_corner |
| cnc_review_my_design |  | array |  | links to cnc_review_my_design |
| cnc_material_per_kg_cost1 |  | Number |  |  |
| cnc_material_per_kg_cost2 |  | Number |  |  |
| cnc_material_per_kg_cost3 |  | Number |  |  |
| cnc_process_lead_time1 |  | Number |  |  |
| cnc_process_lead_time2 |  | Number |  |  |
| cnc_process_lead_time3 |  | Number |  |  |

## cnc_material (MAKE (ERP)) - related entities

Referenced by: cnc_machine, cnc_material_machine_mrr

## cnc_material (MAKE (ERP)) - API endpoints

| Method | Path | Handler | Permission | File |
| --- | --- | --- | --- | --- |
| POST | /admin/cnc/mt/upsert | upsertCncMaterial |  | routes/AdminRoute.js |
| DELETE | /admin/cnc/mt/:id | deleteCncMaterial |  | routes/AdminRoute.js |
| GET | /masters/materials-list | getAllMaterialsList |  | routes/common/commonMastersRoutes.js |
| GET | /masters/cnc/mt/get-all-mt | getAllMaterialData |  | routes/common/commonMastersRoutes.js |
| GET | /masters/cnc/get-material-by-id/:id | getMaterialDataById |  | routes/common/commonMastersRoutes.js |
| GET | /masters/cnc/get-material-options/:id | getMaterialOptionsWithId |  | routes/common/commonMastersRoutes.js |
| GET | /masters/cnc/get-material-options-no-pouplate/:id | getMaterialDataByIdWithoutPouplate |  | routes/common/commonMastersRoutes.js |

## cnc_material (MAKE (ERP)) - backend logic

- `deleteCncMaterial` (controllers/admin/index.js)
- `getAllMaterialData` (controllers/common/commonMastersController.js)
- `getAllMaterialsList` (controllers/common/commonMastersController.js)
- `getMaterialDataById` (controllers/common/commonMastersController.js)
- `getMaterialDataByIdWithoutPouplate` (controllers/common/commonMastersController.js)
- `getMaterialOptionsWithId` (controllers/common/commonMastersController.js)
- `showPricingAccordingToCurrency` (controllers/commanController.js)
- `upsertCncMaterial` (controllers/admin/index.js): cnc material
