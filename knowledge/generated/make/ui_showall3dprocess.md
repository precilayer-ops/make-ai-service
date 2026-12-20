# ShowAll3DProcess screen (MAKE (ERP))

User interface file `Admin/3dComponent/3dProcess/ShowAll3DProcess.jsx` in the MAKE (ERP) application.
Shown inside: App.
Works with data: threeDPostProcessing.

## ShowAll3DProcess screen (MAKE (ERP)) - buttons and actions

- **Delete** (handler `handleDelete`): calls DELETE /admin/delete-3d-process/:param -> backend `delete3DProcess` (routes/AdminRoute.js): deletes threeDPostProcessing

## ShowAll3DProcess screen (MAKE (ERP)) - data loaded

- GET /api/v2/common/masters/get-all-3d-process
