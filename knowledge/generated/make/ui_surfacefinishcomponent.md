# SurfaceFinishComponent screen (MAKE (ERP))

User interface file `Admin/CncComponent/SurfaceFinishComponent.jsx` in the MAKE (ERP) application.
Shown inside: App.
Works with data: cnc_surface_finish.

## SurfaceFinishComponent screen (MAKE (ERP)) - buttons and actions

- **Create New** (handler `setIsModalOpen`): opens a dialog or panel (isModalOpen)
- **Update** (handler `handleUpdate`): opens a dialog or panel (isModalOpen); calls GET /search
- **Del** (handler `handleDelete`): asks first: "Confirm Deletion"; calls DELETE /admin/cnc/st/:param -> backend `deleteSurfaceFinishById` (routes/AdminRoute.js): deletes cnc_surface_finish; shows: "Surface finish deleted successfully"; "Unable to delete surface finish"
- **&times;** (handler `setIsModalOpen`): changes what is shown on the screen (isModalOpen)
- **Previous** (handler `handlePrev`)
- **Next** (handler `handleNext`): shows: "Surface finish name is required"
- **Submit** (handler `handleSubmit`): calls GET /company; shows: "Surface finish is required"; "Unable to add surface finish "

## SurfaceFinishComponent screen (MAKE (ERP)) - fields and columns

- Surface Finish = `cnc_surface_finish`
- Description = `cnc_sf_desc`
- Color = `cnc_sf_colour`
- Review = `cnc_sf_review`

## SurfaceFinishComponent screen (MAKE (ERP)) - data loaded

- GET /api/v2/common/masters/cnc/get-all-sf
