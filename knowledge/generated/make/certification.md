# Certification (MAKE (ERP))

Data entity `Certification` in the MAKE (ERP) application. Defined in `models/new/CertificationModel.js`. 4 fields.

Summary: Shown in the UI by: ThreeDCertifications (inside App); CertificationsComponent (inside App); AdminCertificationComponent (inside AdminQuote); CertificationModal (inside RightSection).

## Certification (MAKE (ERP)) - fields

| Field | Shown in the UI as | Type | Meaning | Notes |
| --- | --- | --- | --- | --- |
| name | Name, Company Name, Supplier Name | String |  | required |
| price |  | Number |  | required |
| certificationType |  | String |  | required; one of: per order, per line item |
| review_required |  | Boolean |  |  |

## Certification (MAKE (ERP)) - statuses and allowed values

- certificationType: per order, per line item

## Certification (MAKE (ERP)) - API endpoints

| Method | Path | Handler | Permission | File |
| --- | --- | --- | --- | --- |
| PUT | /comman/update-certifications | updateCertificationForQuote |  | routes/commonRoute.js |

## Certification (MAKE (ERP)) - screens and UI

- `Admin/3dComponent/ThreeDCertifications/ThreeDCertifications.jsx` - shown inside: App.js
- `Admin/CncComponent/CertificationsComponent.jsx` - shown inside: App.js
- `components/AdminCertificationsComponent/AdminCertificationComponent.jsx` - shown inside: Admin/Orders/AdminQuote.js
- `components/CertificationModal/CertificationModal.jsx` - shown inside: routes/CreateInstantQuotation/CreateQuoteComponents/RightSection/RightSection.jsx
