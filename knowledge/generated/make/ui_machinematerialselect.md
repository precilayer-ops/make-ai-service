# MachineMaterialSelect screen (MAKE (ERP))

User interface file `Admin/CncComponent/MachineMaterialSelect.jsx` in the MAKE (ERP) application.
Shown inside: App.

## MachineMaterialSelect screen (MAKE (ERP)) - buttons and actions

- **Update** (handler `handleUpdate`): calls GET /search; shows: "Update successful!"; "Update failed. Please try again later."

## MachineMaterialSelect screen (MAKE (ERP)) - data loaded

- GET /api/v2/common/masters/cnc/mt/get-all-mt
- GET /api/v2/common/masters/cnc/mc/get-machine-data-by-id/:param
