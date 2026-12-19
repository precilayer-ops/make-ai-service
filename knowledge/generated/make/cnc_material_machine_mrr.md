# cnc_material_machine_mrr (MAKE (ERP))

Data entity `cnc_material_machine_mrr` in the MAKE (ERP) application. Defined in `models/CNC Models/materialMachineMRR.js`. 4 fields.

Summary: Supported actions: getAllMaterialData; showPricingAccordingToCurrency; upsertMrr.

## cnc_material_machine_mrr (MAKE (ERP)) - fields

| Field | Shown in the UI as | Type | Meaning | Notes |
| --- | --- | --- | --- | --- |
| cnc_roughing_MRR_mm3_per_min |  | Number |  |  |
| cnc_finishing_MRR_mm3_per_min |  | Number |  |  |
| machineId |  | Types |  | required; links to cnc_machine |
| materialId |  | Types |  | required; links to cnc_material |

## cnc_material_machine_mrr (MAKE (ERP)) - API endpoints

| Method | Path | Handler | Permission | File |
| --- | --- | --- | --- | --- |
| POST | /admin/cnc/mrr/upsert | upsertMrr |  | routes/AdminRoute.js |
| GET | /masters/cnc/mt/get-all-mt | getAllMaterialData |  | routes/common/commonMastersRoutes.js |

## cnc_material_machine_mrr (MAKE (ERP)) - backend logic

- `getAllMaterialData` (controllers/common/commonMastersController.js)
- `showPricingAccordingToCurrency` (controllers/commanController.js)
- `upsertMrr` (controllers/admin/index.js)
