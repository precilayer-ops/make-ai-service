# threeDMetalCC (MAKE (ERP))

Data entity `threeDMetalCC` in the MAKE (ERP) application. Defined in `models/new/MetalCCModel.js`. 5 fields.

Summary: Supported actions: getMetalCCDataForMaterial; showPricingAccordingToCurrency; updateMetalCCForMaterial.

## threeDMetalCC (MAKE (ERP)) - fields

| Field | Shown in the UI as | Type | Meaning | Notes |
| --- | --- | --- | --- | --- |
| cost1RowData |  | array |  |  |
| cost2RowData |  | array |  |  |
| cost3RowData |  | array |  |  |
| material |  | ObjectId |  | links to threeDMaterial |
| rowData |  | array |  |  |

## threeDMetalCC (MAKE (ERP)) - API endpoints

| Method | Path | Handler | Permission | File |
| --- | --- | --- | --- | --- |
| POST | /admin/update-metal-cc-for-material | updateMetalCCForMaterial |  | routes/AdminRoute.js |
| GET | /masters/get-metal-cc-data-for-material/:id | getMetalCCDataForMaterial |  | routes/common/commonMastersRoutes.js |

## threeDMetalCC (MAKE (ERP)) - backend logic

- `getMetalCCDataForMaterial` (controllers/common/commonMastersController.js)
- `showPricingAccordingToCurrency` (controllers/commanController.js)
- `updateMetalCCForMaterial` (controllers/admin/index.js)
