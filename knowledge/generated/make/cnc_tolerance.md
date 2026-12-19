# cnc_tolerance (MAKE (ERP))

Data entity `cnc_tolerance` in the MAKE (ERP) application. Defined in `models/CNC Models/toleranceModel.js`. 3 fields.

Summary: Supported actions: deleteTolerance; getAllMaterialsList; getAllTolerance; showPricingAccordingToCurrency; cnc tolerance.

## cnc_tolerance (MAKE (ERP)) - fields

| Field | Shown in the UI as | Type | Meaning | Notes |
| --- | --- | --- | --- | --- |
| cnc_tolerance |  | String |  |  |
| cnc_tol_per_instance_pc_factor |  | Number |  |  |
| cnc_tol_2D_dwg_required |  | Boolean |  |  |

## cnc_tolerance (MAKE (ERP)) - related entities

Referenced by: cnc_material

## cnc_tolerance (MAKE (ERP)) - API endpoints

| Method | Path | Handler | Permission | File |
| --- | --- | --- | --- | --- |
| POST | /admin/cnc/tol/upsert | upsertTolerance |  | routes/AdminRoute.js |
| DELETE | /admin/cnc/tol/:id | deleteTolerance |  | routes/AdminRoute.js |
| GET | /masters/materials-list | getAllMaterialsList |  | routes/common/commonMastersRoutes.js |
| GET | /masters/cnc/tol/get-all-tole | getAllTolerance |  | routes/common/commonMastersRoutes.js |

## cnc_tolerance (MAKE (ERP)) - backend logic

- `deleteTolerance` (controllers/admin/index.js)
- `getAllMaterialsList` (controllers/common/commonMastersController.js)
- `getAllTolerance` (controllers/common/commonMastersController.js)
- `showPricingAccordingToCurrency` (controllers/commanController.js)
- `upsertTolerance` (controllers/admin/index.js): cnc tolerance
