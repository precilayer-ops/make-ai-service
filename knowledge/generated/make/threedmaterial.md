# threeDMaterial (MAKE (ERP))

Data entity `threeDMaterial` in the MAKE (ERP) application. Defined in `models/new/ThreeDMaterialModel.js`. 9 fields.

Summary: Supported actions: addMaterialPostPostProcess; addMaterialToTechnology; deleteMaterial; getAllMaterialsList; saveBillingAddress; showPricingAccordingToCurrency; cnc material; upsertMaterial. Shown in the UI by: ThreeDMaterialSelection (inside ThreeDCostCalculator).

## threeDMaterial (MAKE (ERP)) - fields

| Field | Shown in the UI as | Type | Meaning | Notes |
| --- | --- | --- | --- | --- |
| name | Name, Company Name, Supplier Name | String |  | required |
| costPerCC1 | Cost per CC1 | Number |  | required |
| minCost1 |  | Number |  |  |
| costPerCC2 | Cost per CC2 | Number |  |  |
| minCost2 |  | Number |  |  |
| costPerCC3 | Cost per CC3 | Number |  |  |
| minCost3 |  | Number |  |  |
| density | Density (g/cc) | Number |  |  |
| postProcess |  | array |  | links to threeDPostProcessing |

## threeDMaterial (MAKE (ERP)) - related entities

Referenced by: threeDMetalCC

## threeDMaterial (MAKE (ERP)) - API endpoints

| Method | Path | Handler | Permission | File |
| --- | --- | --- | --- | --- |
| POST | /admin/upsert-3dmaterial | upsertMaterial |  | routes/AdminRoute.js |
| POST | /admin/delete/:id | upsertMaterial |  | routes/AdminRoute.js |
| POST | /admin/create-3d-material | addMaterialToTechnology |  | routes/AdminRoute.js |
| POST | /admin/create-3d-material-postprocess | addMaterialPostPostProcess |  | routes/AdminRoute.js |
| POST | /admin/cnc/mt/upsert | upsertCncMaterial |  | routes/AdminRoute.js |
| GET | /masters/materials-list | getAllMaterialsList |  | routes/common/commonMastersRoutes.js |

## threeDMaterial (MAKE (ERP)) - backend logic

- `addMaterialPostPostProcess` (controllers/admin/index.js)
- `addMaterialToTechnology` (controllers/admin/index.js)
- `deleteMaterial` (controllers/admin/index.js)
- `getAllMaterialsList` (controllers/common/commonMastersController.js)
- `saveBillingAddress` (controllers/admin/index.js)
- `showPricingAccordingToCurrency` (controllers/commanController.js)
- `upsertCncMaterial` (controllers/admin/index.js): cnc material
- `upsertMaterial` (controllers/admin/index.js)

## threeDMaterial (MAKE (ERP)) - screens and UI

- `Admin/ThreeDCostCalculator/components/ThreeDMaterialSelection.jsx` - shown inside: Admin/ThreeDCostCalculator/ThreeDCostCalculator.jsx
