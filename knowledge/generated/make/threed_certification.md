# threeD_certification (MAKE (ERP))

Data entity `threeD_certification` in the MAKE (ERP) application. Defined in `models/ThreeDModels/threeDCertificationsModel.js`. 4 fields.

Summary: Supported actions: threeDcreateOrUpdateCertificate; threeD; threeDgetAllCertificates. Shown in the UI by: ThreeDCertifications (inside App).

## threeD_certification (MAKE (ERP)) - fields

| Field | Shown in the UI as | Type | Meaning | Notes |
| --- | --- | --- | --- | --- |
| name | Name, Company Name, Supplier Name | String |  | required |
| price |  | Number |  | required |
| certificationType |  | String |  | required; one of: per order, per line item |
| review_required |  | Boolean |  |  |

## threeD_certification (MAKE (ERP)) - statuses and allowed values

- certificationType: per order, per line item

## threeD_certification (MAKE (ERP)) - API endpoints

| Method | Path | Handler | Permission | File |
| --- | --- | --- | --- | --- |
| DELETE | /admin/threeD/delete-certificate/:id | threeDdeleteCertificate |  | routes/AdminRoute.js |
| POST | /masters/threeD/upsert-certificate | threeDcreateOrUpdateCertificate |  | routes/common/commonMastersRoutes.js |
| GET | /masters/threeD/get-all-certificates | threeDgetAllCertificates |  | routes/common/commonMastersRoutes.js |

## threeD_certification (MAKE (ERP)) - backend logic

- `threeDcreateOrUpdateCertificate` (controllers/common/commonMastersController.js)
- `threeDdeleteCertificate` (controllers/admin/index.js): threeD
- `threeDgetAllCertificates` (controllers/common/commonMastersController.js)

## threeD_certification (MAKE (ERP)) - screens and UI

- `Admin/3dComponent/ThreeDCertifications/ThreeDCertifications.jsx` - shown inside: App.js
