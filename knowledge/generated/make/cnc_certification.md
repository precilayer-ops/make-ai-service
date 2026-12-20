# cnc_certification (MAKE (ERP))

Data entity `cnc_certification` in the MAKE (ERP) application. Defined in `models/CNC Models/Cnc_Certification.js`. 4 fields.

Summary: Supported actions: createOrUpdateCertificate; deleteCertificate; getAllCertificates; showPricingAccordingToCurrency.

## cnc_certification (MAKE (ERP)) - fields

| Field | Shown in the UI as | Type | Meaning | Notes |
| --- | --- | --- | --- | --- |
| name | Name, Company Name, Supplier Name | String |  | required |
| price |  | Number |  | required |
| certificationType |  | String |  | required; one of: per order, per line item |
| review_required |  | Boolean |  |  |

## cnc_certification (MAKE (ERP)) - statuses and allowed values

- certificationType: per order, per line item

## cnc_certification (MAKE (ERP)) - API endpoints

| Method | Path | Handler | Permission | File |
| --- | --- | --- | --- | --- |
| DELETE | /admin/cnc/delete-certificate/:id | deleteCertificate |  | routes/AdminRoute.js |
| POST | /masters/cnc/upsert-certificate | createOrUpdateCertificate |  | routes/common/commonMastersRoutes.js |
| GET | /masters/cnc/get-all-certificates | getAllCertificates |  | routes/common/commonMastersRoutes.js |
| POST | /comman/upsert-certificate | createOrUpdateCertificate |  | routes/commonRoute.js |
| DELETE | /comman/delete-certificate/:id | deleteCertificate |  | routes/commonRoute.js |
| GET | /comman/get-all-certificates | getAllCertificates |  | routes/commonRoute.js |

## cnc_certification (MAKE (ERP)) - backend logic

- `createOrUpdateCertificate` (controllers/common/commonMastersController.js)
- `deleteCertificate` (controllers/admin/index.js)
- `getAllCertificates` (controllers/common/commonMastersController.js)
- `showPricingAccordingToCurrency` (controllers/commanController.js)
