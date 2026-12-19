# HeatTreatMent screen (MAKE (ERP))

User interface file `components/CncComponents/HeatTreatMent.jsx` in the MAKE (ERP) application.
Shown inside: App.

## HeatTreatMent screen (MAKE (ERP)) - buttons and actions

- **Create New** (handler `setIsModalOpen`): opens a dialog or panel (isModalOpen)
- **Update** (handler `handleUpdate`): opens a dialog or panel (isModalOpen); calls GET /search; shows: "Unable to get item data "
- **Del** (handler `handleDelete`): asks first: "Confirm Delete"; calls DELETE /comman/cnc/ht/:param -> backend `deleteHeatTreatment` (routes/commonRoute.js); shows: "Item deleted succesfully"; "Unable to delete item at the moment"
- **&times;** (handler `setIsModalOpen`): changes what is shown on the screen (isModalOpen)
- **Previous** (handler `handlePrev`)
- **Next** (handler `handleNext`): shows: "Heat treatment name is required"
- **Submit** (handler `handleSubmit`): calls GET /company; shows: "Heat treatment is required"; "Unable to add heat treatment "

## HeatTreatMent screen (MAKE (ERP)) - data loaded

- GET /comman/cnc/ht/get-all
- GET /comman/cnc/ht/getById/:param
