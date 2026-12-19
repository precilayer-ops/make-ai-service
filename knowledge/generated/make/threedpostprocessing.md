# threeDPostProcessing (MAKE (ERP))

Data entity `threeDPostProcessing` in the MAKE (ERP) application. Defined in `models/new/PostProcessModel.js`. 7 fields.

Summary: Supported actions: addMaterialPostPostProcess; delete3DProcess; get3DPostProcessingById; getAll3DProcess; getAllMaterialsList; showPricingAccordingToCurrency; upsert3DProcess.

## threeDPostProcessing (MAKE (ERP)) - fields

| Field | Shown in the UI as | Type | Meaning | Notes |
| --- | --- | --- | --- | --- |
| name | Name, Company Name, Supplier Name | String |  |  |
| costPerCC1 | Cost per CC1 | Number |  |  |
| costPerCC2 | Cost per CC2 | Number |  |  |
| costPerCC3 | Cost per CC3 | Number |  |  |
| color | Color | String |  |  |
| description | Description | String |  |  |
| manualReviewRequired |  | Boolean |  |  |

## threeDPostProcessing (MAKE (ERP)) - related entities

Referenced by: threeDLeadTime, threeDMaterial

## threeDPostProcessing (MAKE (ERP)) - API endpoints

| Method | Path | Handler | Permission | File |
| --- | --- | --- | --- | --- |
| POST | /admin/upsert-3d-process | upsert3DProcess |  | routes/AdminRoute.js |
| DELETE | /admin/delete-3d-process/:id | delete3DProcess |  | routes/AdminRoute.js |
| POST | /admin/create-3d-material-postprocess | addMaterialPostPostProcess |  | routes/AdminRoute.js |
| GET | /admin/get-3d-process-data/:id | get3DPostProcessingById |  | routes/AdminRoute.js |
| GET | /masters/materials-list | getAllMaterialsList |  | routes/common/commonMastersRoutes.js |
| GET | /masters/get-all-3d-process | getAll3DProcess |  | routes/common/commonMastersRoutes.js |

## threeDPostProcessing (MAKE (ERP)) - backend logic

- `addMaterialPostPostProcess` (controllers/admin/index.js)
- `delete3DProcess` (controllers/admin/index.js)
- `get3DPostProcessingById` (controllers/admin/index.js)
- `getAll3DProcess` (controllers/common/commonMastersController.js)
- `getAllMaterialsList` (controllers/common/commonMastersController.js)
- `showPricingAccordingToCurrency` (controllers/commanController.js)
- `upsert3DProcess` (controllers/admin/index.js)
