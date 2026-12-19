# cnc_review_my_design (MAKE (ERP))

Data entity `cnc_review_my_design` in the MAKE (ERP) application. Defined in `models/CNC Models/reviewDesign.js`. 2 fields.

Summary: Supported actions: deleteReviewDesign; getAllMaterialsList; getAllReviewDesign; showPricingAccordingToCurrency; cnc review design.

## cnc_review_my_design (MAKE (ERP)) - fields

| Field | Shown in the UI as | Type | Meaning | Notes |
| --- | --- | --- | --- | --- |
| cnc_review_my_design |  | Boolean |  | required |
| cnc_design_review |  | Boolean |  | required |

## cnc_review_my_design (MAKE (ERP)) - related entities

Referenced by: cnc_material

## cnc_review_my_design (MAKE (ERP)) - API endpoints

| Method | Path | Handler | Permission | File |
| --- | --- | --- | --- | --- |
| POST | /admin/cnc/rd/upsert | upsertReviewDesign |  | routes/AdminRoute.js |
| DELETE | /admin/cnc/rd/:id | deleteReviewDesign |  | routes/AdminRoute.js |
| GET | /masters/materials-list | getAllMaterialsList |  | routes/common/commonMastersRoutes.js |
| GET | /masters/cnc/rd/get-all-rd | getAllReviewDesign |  | routes/common/commonMastersRoutes.js |

## cnc_review_my_design (MAKE (ERP)) - backend logic

- `deleteReviewDesign` (controllers/admin/index.js)
- `getAllMaterialsList` (controllers/common/commonMastersController.js)
- `getAllReviewDesign` (controllers/common/commonMastersController.js)
- `showPricingAccordingToCurrency` (controllers/commanController.js)
- `upsertReviewDesign` (controllers/admin/index.js): cnc review design
