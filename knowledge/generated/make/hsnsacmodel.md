# HsnSacModel (MAKE (ERP))

Data entity `HsnSacModel` in the MAKE (ERP) application. Defined in `models/HsnSacModel.js`. 4 fields.

Summary: Supported actions: deleteHsnSac; ======================================================================; getAllHsnSacRecords; getHsnSacById; upsertHsnSac. type can be HSN, SAC.

## HsnSacModel (MAKE (ERP)) - fields

| Field | Shown in the UI as | Type | Meaning | Notes |
| --- | --- | --- | --- | --- |
| type |  | String |  | required; one of: HSN, SAC |
| code |  | String |  | required |
| description | Description | String |  | required |
| isActive |  | Boolean |  |  |

## HsnSacModel (MAKE (ERP)) - statuses and allowed values

- type: HSN, SAC

## HsnSacModel (MAKE (ERP)) - API endpoints

| Method | Path | Handler | Permission | File |
| --- | --- | --- | --- | --- |
| GET | /masters/hsn-sac | getAllHsnSac |  | routes/admin/adminMastersRoutes.js |
| GET | /masters/hsn-sac/:id | getHsnSacById |  | routes/admin/adminMastersRoutes.js |
| POST | /masters/hsn-sac | upsertHsnSac |  | routes/admin/adminMastersRoutes.js |
| PUT | /masters/hsn-sac/:id | upsertHsnSac |  | routes/admin/adminMastersRoutes.js |
| DELETE | /masters/hsn-sac/:id | deleteHsnSac |  | routes/admin/adminMastersRoutes.js |
| GET | /masters/hsn-sac | getAllHsnSacRecords |  | routes/common/commonMastersRoutes.js |

## HsnSacModel (MAKE (ERP)) - backend logic

- `deleteHsnSac` (controllers/admin/mastersController.js)
- `getAllHsnSac` (controllers/admin/mastersController.js): ============================================================================= HSN/SAC MASTER CONTROLLERS =============================================================================
- `getAllHsnSacRecords` (controllers/common/commonMastersController.js)
- `getHsnSacById` (controllers/admin/mastersController.js)
- `upsertHsnSac` (controllers/admin/mastersController.js)
