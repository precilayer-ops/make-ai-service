# threeDTechnology (MAKE (ERP))

Data entity `threeDTechnology` in the MAKE (ERP) application. Defined in `models/new/ThreeDTechnologyModel.js`. 3 fields.

Summary: Supported actions: addMachinesForTech; get3DTechnologyById; getAllMaterialsList; getTechnology; showPricingAccordingToCurrency; upsertTechnology.

## threeDTechnology (MAKE (ERP)) - fields

| Field | Shown in the UI as | Type | Meaning | Notes |
| --- | --- | --- | --- | --- |
| name | Name, Company Name, Supplier Name | String |  | required |
| technologyType | Technology Type | String |  | required |
| machines |  | array |  | links to threeDMachine |

## threeDTechnology (MAKE (ERP)) - related entities

Referenced by: quotes

## threeDTechnology (MAKE (ERP)) - API endpoints

| Method | Path | Handler | Permission | File |
| --- | --- | --- | --- | --- |
| POST | /admin/upsert-3dtechnology | upsertTechnology |  | routes/AdminRoute.js |
| POST | /admin/add-3d-machines-for-tech | addMachinesForTech |  | routes/AdminRoute.js |
| GET | /admin/get-3d-technology-by-id/:id | get3DTechnologyById |  | routes/AdminRoute.js |
| GET | /masters/materials-list | getAllMaterialsList |  | routes/common/commonMastersRoutes.js |
| GET | /masters/get-3dtechnology | getTechnology |  | routes/common/commonMastersRoutes.js |

## threeDTechnology (MAKE (ERP)) - backend logic

- `addMachinesForTech` (controllers/admin/index.js)
- `get3DTechnologyById` (controllers/admin/index.js)
- `getAllMaterialsList` (controllers/common/commonMastersController.js)
- `getTechnology` (controllers/common/commonMastersController.js)
- `showPricingAccordingToCurrency` (controllers/commanController.js)
- `upsertTechnology` (controllers/admin/index.js)
