# cnc_internal_corner (MAKE (ERP))

Data entity `cnc_internal_corner` in the MAKE (ERP) application. Defined in `models/CNC Models/internalCorner.js`. 2 fields.

Summary: Supported actions: deleteInternalCorner; getAllInternalCorner; getAllMaterialsList; showPricingAccordingToCurrency; cnc internal corner.

## cnc_internal_corner (MAKE (ERP)) - fields

| Field | Shown in the UI as | Type | Meaning | Notes |
| --- | --- | --- | --- | --- |
| cnc_internal_corner |  | String |  | required |
| cnc_internal_corners_review |  | Boolean |  |  |

## cnc_internal_corner (MAKE (ERP)) - related entities

Referenced by: cnc_material

## cnc_internal_corner (MAKE (ERP)) - API endpoints

| Method | Path | Handler | Permission | File |
| --- | --- | --- | --- | --- |
| POST | /admin/cnc/ic/upsert | upsertInternalCorner |  | routes/AdminRoute.js |
| DELETE | /admin/cnc/ic/:id | deleteInternalCorner |  | routes/AdminRoute.js |
| GET | /masters/materials-list | getAllMaterialsList |  | routes/common/commonMastersRoutes.js |
| GET | /masters/cnc/ic/get-all-ic | getAllInternalCorner |  | routes/common/commonMastersRoutes.js |

## cnc_internal_corner (MAKE (ERP)) - backend logic

- `deleteInternalCorner` (controllers/admin/index.js)
- `getAllInternalCorner` (controllers/common/commonMastersController.js)
- `getAllMaterialsList` (controllers/common/commonMastersController.js)
- `showPricingAccordingToCurrency` (controllers/commanController.js)
- `upsertInternalCorner` (controllers/admin/index.js): cnc internal corner
