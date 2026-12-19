# threeDLeadTime (MAKE (ERP))

Data entity `threeDLeadTime` in the MAKE (ERP) application. Defined in `models/new/LeadTimeModel.js`. 2 fields.

Summary: Supported actions: getLeadTimeDataForPostProcessing; getTechnology; showPricingAccordingToCurrency; updateLeadTimeDataForPostProcessing.

## threeDLeadTime (MAKE (ERP)) - fields

| Field | Shown in the UI as | Type | Meaning | Notes |
| --- | --- | --- | --- | --- |
| rowData |  | array |  |  |
| postProcess |  | ObjectId |  | links to threeDPostProcessing |

## threeDLeadTime (MAKE (ERP)) - API endpoints

| Method | Path | Handler | Permission | File |
| --- | --- | --- | --- | --- |
| POST | /admin/update-leadtime-data-for-post-processing | updateLeadTimeDataForPostProcessing |  | routes/AdminRoute.js |
| GET | /masters/get-3dtechnology | getTechnology |  | routes/common/commonMastersRoutes.js |
| GET | /masters/get-leadtime-data-for-post-processing/:id | getLeadTimeDataForPostProcessing |  | routes/common/commonMastersRoutes.js |

## threeDLeadTime (MAKE (ERP)) - backend logic

- `getLeadTimeDataForPostProcessing` (controllers/common/commonMastersController.js)
- `getTechnology` (controllers/common/commonMastersController.js)
- `showPricingAccordingToCurrency` (controllers/commanController.js)
- `updateLeadTimeDataForPostProcessing` (controllers/admin/index.js)
