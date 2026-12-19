# ShippingRates screen (MAKE (ERP))

User interface file `Admin/CncComponent/ShippingRates.jsx` in the MAKE (ERP) application.
Shown inside: App.

## ShippingRates screen (MAKE (ERP)) - buttons and actions

- **Create A Row** (handler `addRow`)
- **Delete** (handler `shippingRatesArray.filter`)
- **Submit** (handler `handleSubmit`): calls GET /company; shows: "Data Inserted Succesfully"; "Failed to save shipping rates."

## ShippingRates screen (MAKE (ERP)) - data loaded

- GET /api/v2/common/masters/sp/get-all
