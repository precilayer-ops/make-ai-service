# cnc_part_marking (MAKE (ERP))

Data entity `cnc_part_marking` in the MAKE (ERP) application. Defined in `models/CNC Models/partMarkingModel.js`. 5 fields.

Summary: Supported actions: deletePartMarking; getAllMaterialsList; getAllPartMarking; showPricingAccordingToCurrency; cnc part marking.

## cnc_part_marking (MAKE (ERP)) - fields

| Field | Shown in the UI as | Type | Meaning | Notes |
| --- | --- | --- | --- | --- |
| cnc_part_marking |  | Boolean |  |  |
| cnc_pm_2D_dwg_required |  | Boolean |  |  |
| cnc_pm_per_instance_cost1 |  | Number |  |  |
| cnc_pm_per_instance_cost2 |  | Number |  |  |
| cnc_pm_per_instance_cost3 |  | Number |  |  |

## cnc_part_marking (MAKE (ERP)) - related entities

Referenced by: cnc_material

## cnc_part_marking (MAKE (ERP)) - API endpoints

| Method | Path | Handler | Permission | File |
| --- | --- | --- | --- | --- |
| POST | /admin/cnc/pm/upsert | upsertPartMarking |  | routes/AdminRoute.js |
| DELETE | /admin/cnc/pm/:id | deletePartMarking |  | routes/AdminRoute.js |
| GET | /masters/materials-list | getAllMaterialsList |  | routes/common/commonMastersRoutes.js |
| GET | /masters/cnc/pm/get-all-pm | getAllPartMarking |  | routes/common/commonMastersRoutes.js |

## cnc_part_marking (MAKE (ERP)) - backend logic

- `deletePartMarking` (controllers/admin/index.js)
- `getAllMaterialsList` (controllers/common/commonMastersController.js)
- `getAllPartMarking` (controllers/common/commonMastersController.js)
- `showPricingAccordingToCurrency` (controllers/commanController.js)
- `upsertPartMarking` (controllers/admin/index.js): cnc part marking
