# Certificate screen (MAKE (ERP))

User interface file `Admin/CertificateComponent/Certificate.jsx` in the MAKE (ERP) application.
Shown inside: App.
Works with data: cnc_certification.

## Certificate screen (MAKE (ERP)) - buttons and actions

- **Submit** (handler `handleSubmit`): calls GET /company; shows: "Data fetch failed. Please try again later"
- **Cancel** (handler `resetForm`)
- **Edit** (handler `handleEdit`)
- **Delete** (handler `handleDelete`): calls DELETE /comman/delete-certificate/:param -> backend `deleteCertificate` (routes/commonRoute.js): deletes cnc_certification; shows: "Deleted succesfully"; "Data fetch failed. Please try again later"

## Certificate screen (MAKE (ERP)) - data loaded

- GET /comman/get-all-certificates
