# CertificationsComponent screen (MAKE (ERP))

User interface file `Admin/CncComponent/CertificationsComponent.jsx` in the MAKE (ERP) application.
Shown inside: App.
Works with data: cnc_certification.

## CertificationsComponent screen (MAKE (ERP)) - buttons and actions

- **Submit** (handler `handleSubmit`): calls GET /company; shows: "Unable to create certifications at the moment"
- **Cancel** (handler `resetForm`)
- **Edit** (handler `handleEdit`)
- **Delete** (handler `handleDelete`): asks first: "Confirm Deletion"; calls DELETE /admin/cnc/delete-certificate/:param -> backend `deleteCertificate` (routes/AdminRoute.js): deletes cnc_certification; shows: "Deleted successfully"; "Data fetch failed. Please try again later"

## CertificationsComponent screen (MAKE (ERP)) - data loaded

- GET /api/v2/common/masters/cnc/get-all-certificates
