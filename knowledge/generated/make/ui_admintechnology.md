# AdminTechNology screen (MAKE (ERP))

User interface file `Admin/3dComponent/AdminTechNology.jsx` in the MAKE (ERP) application.
Shown inside: App.
Works with data: threeDLeadTime, threeDMetalCC.

## AdminTechNology screen (MAKE (ERP)) - buttons and actions

- **Add Technology** (handler `setIsTechModalOpen`): opens a dialog or panel (isTechModalOpen)
- **Technology Submit** (handler `handleTechnologySubmit`): calls GET /companies
- **&times;** (handler `onClose`)
- **Submit** (handler `handleSubmit`): calls GET /company; shows: "Failed to save post processing. Please try again."
- **Remove** (handler `removeRow`)
- **Add Row** (handler `addRow`)
- **Update** (handler `setIsUpdateModalOpen`): opens Modal
- **Configure** (handler `setShowMetalCCModal`): opens a dialog or panel (showMetalCCModal)
- **Metal CCSave** (handler `onMetalCCSave`): calls POST /admin/update-metal-cc-for-material -> backend `updateMetalCCForMaterial` (routes/AdminRoute.js): saves changes to threeDMetalCC; shows: "Data updated succesfully"
- **Update** (handler `setIdUpdateModalOpen`): opens a dialog or panel (idUpdateModalOpen)
- **Lead Time Save** (handler `onLeadTimeSave`): calls POST /admin/update-leadtime-data-for-post-processing -> backend `updateLeadTimeDataForPostProcessing` (routes/AdminRoute.js): saves changes to threeDLeadTime; shows: "LeadTime updated succesfully"; "Failed to update Leadtime"

## AdminTechNology screen (MAKE (ERP)) - fields and columns

- Name = `name`
- Color = `color`
- Cost per CC1 = `costPerCC1`
- Cost per CC2 = `costPerCC2`
- Cost per CC3 = `costPerCC3`
- Description = `description`
- Density (g/cc) = `density`
- Technology Type = `technologyType`
- Dimensions = `xDim`

## AdminTechNology screen (MAKE (ERP)) - data loaded

- GET /admin/get-3d-machine-by-id/:param
- GET /api/v2/common/masters/get-3dtechnology
- GET /api/v2/common/masters/get-3d-material-by-id/:param
- GET /api/v2/common/masters/get-metal-cc-data-for-material/:param
- GET /admin/get-3d-technology-by-id/:param
- GET /admin/get-3d-process-data/:param
- GET /api/v2/common/masters/get-leadtime-data-for-post-processing/:param
