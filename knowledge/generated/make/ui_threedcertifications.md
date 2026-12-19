# ThreeDCertifications screen (MAKE (ERP))

User interface file `Admin/3dComponent/ThreeDCertifications/ThreeDCertifications.jsx` in the MAKE (ERP) application.
Shown inside: App.
Works with data: threeD_certification.

## ThreeDCertifications screen (MAKE (ERP)) - buttons and actions

- **Submit** (handler `handleSubmit`): calls GET /company; shows: "Unable To create certifications at the moment"
- **Cancel** (handler `resetForm`)
- **Edit** (handler `handleEdit`)
- **Delete** (handler `handleDelete`): asks first: "Confirm"; calls DELETE /admin/threeD/delete-certificate/:param -> backend `threeDdeleteCertificate` (routes/AdminRoute.js): deletes threeD_certification; shows: "Deleted succesfully"; "Delete failed. Please try again later"; "Data fetch failed. Please try again later"

## ThreeDCertifications screen (MAKE (ERP)) - data loaded

- GET /api/v2/common/masters/threeD/get-all-certificates
