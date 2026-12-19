# SpendDashboard screen (MAKE (ERP))

User interface file `Admin/SpendDashboard/SpendDashboard.jsx` in the MAKE (ERP) application.
Shown inside: App.

## SpendDashboard screen (MAKE (ERP)) - buttons and actions

- **Reset Filters** (handler `handleResetFilters`)

## SpendDashboard screen (MAKE (ERP)) - fields and columns

- Company Name = `companyName`
- Orders Count = `orderCount`
- Total Spend (Ex. Tax) = `totalExTax`
- Total Spend (Inc. Tax) = `totalIncTax`
- Total Purchase Spend = `totalSpend`
- PO Value = `poValue`
- Ext Processes Value = `extProcessValue`
- Logistics Value = `logisticsValue`
- GP = `gp`
- GP % = `gpPct`

## SpendDashboard screen (MAKE (ERP)) - data loaded

- GET /admin/ytd-spend
- GET /admin/get-all-suppliers
- GET /admin/process-timing
- GET /api/v2/common/masters/get-all-company
- GET /api/v2/admin/sales-order/gp-analysis
- GET /admin/sales-conversion
- GET /admin/ytd-quotes-mapping
