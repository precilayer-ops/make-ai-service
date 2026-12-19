# MaterialOptions screen (MAKE (ERP))

User interface file `Admin/CncComponent/MaterialOptions.jsx` in the MAKE (ERP) application.
Shown inside: App.

## MaterialOptions screen (MAKE (ERP)) - buttons and actions

- **Cancel** (handler `resetForm`)
- **Submit** (handler `handleSubmit`): calls GET /company; shows: "Options updated succesfully"; "Unable to submit options at the moment"

## MaterialOptions screen (MAKE (ERP)) - data loaded

- GET /api/v2/common/masters/cnc/get-material-options/:param
