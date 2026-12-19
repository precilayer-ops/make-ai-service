# reviewDesignComponent screen (MAKE (ERP))

User interface file `Admin/CncComponent/reviewDesignComponent.jsx` in the MAKE (ERP) application.
Shown inside: App.
Works with data: cnc_review_my_design.

## reviewDesignComponent screen (MAKE (ERP)) - buttons and actions

- **Create New** (handler `setIsModalOpen`): opens a dialog or panel (isModalOpen)
- **Update** (handler `handleUpdate`): opens a dialog or panel (isModalOpen); calls GET /search
- **Delete** (handler `handleDelete`): asks first: "Confirm Deletion"; calls DELETE /admin/cnc/rd/:param -> backend `deleteReviewDesign` (routes/AdminRoute.js): deletes cnc_review_my_design; shows: "Item deleted successfully"; "Unable to delete item at the moment"
- **Close** (handler `setIsModalOpen`): changes what is shown on the screen (isModalOpen)
- **Submit** (handler `handleSubmit`): calls GET /company

## reviewDesignComponent screen (MAKE (ERP)) - data loaded

- GET /api/v2/common/masters/cnc/rd/get-all-rd
