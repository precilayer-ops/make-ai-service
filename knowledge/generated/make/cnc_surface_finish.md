# cnc_surface_finish (MAKE (ERP))

Data entity `cnc_surface_finish` in the MAKE (ERP) application. Defined in `models/CNC Models/surfaceFinishModel.js`. 13 fields.

Summary: Supported actions: deleteSurfaceFinishById; getAllMaterialsList; getAllSurfaceFinish; showPricingAccordingToCurrency; cnc surface finish.

## cnc_surface_finish (MAKE (ERP)) - fields

| Field | Shown in the UI as | Type | Meaning | Notes |
| --- | --- | --- | --- | --- |
| cnc_surface_finish | Surface Finish | String |  | required |
| cnc_sf_desc | Description | String |  |  |
| cnc_sf_colour | Color | String |  |  |
| cnc_sf_review | Review | Boolean |  |  |
| cnc_sf_per_kg_cost1 |  | Number |  |  |
| cnc_sf_min_cost1 |  | Number |  |  |
| cnc_sf_lead_time1 |  | Number |  |  |
| cnc_sf_per_kg_cost2 |  | Number |  |  |
| cnc_sf_min_cost2 |  | Number |  |  |
| cnc_sf_lead_time2 |  | Number |  |  |
| cnc_sf_per_kg_cost3 |  | Number |  |  |
| cnc_sf_min_cost3 |  | Number |  |  |
| cnc_sf_lead_time3 |  | Number |  |  |

## cnc_surface_finish (MAKE (ERP)) - related entities

Referenced by: cnc_material

## cnc_surface_finish (MAKE (ERP)) - API endpoints

| Method | Path | Handler | Permission | File |
| --- | --- | --- | --- | --- |
| POST | /admin/cnc/st/upsert | upsertSurfaceFinish |  | routes/AdminRoute.js |
| DELETE | /admin/cnc/st/:id | deleteSurfaceFinishById |  | routes/AdminRoute.js |
| GET | /masters/materials-list | getAllMaterialsList |  | routes/common/commonMastersRoutes.js |
| GET | /masters/cnc/get-all-sf | getAllSurfaceFinish |  | routes/common/commonMastersRoutes.js |

## cnc_surface_finish (MAKE (ERP)) - backend logic

- `deleteSurfaceFinishById` (controllers/admin/index.js)
- `getAllMaterialsList` (controllers/common/commonMastersController.js)
- `getAllSurfaceFinish` (controllers/common/commonMastersController.js)
- `showPricingAccordingToCurrency` (controllers/commanController.js)
- `upsertSurfaceFinish` (controllers/admin/index.js): cnc surface finish
