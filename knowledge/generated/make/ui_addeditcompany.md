# AddEditCompany screen (MAKE (ERP))

User interface file `Admin/Users/AddEditCompany.js` in the MAKE (ERP) application.
Shown inside: App.
Works with data: Company.

## AddEditCompany screen (MAKE (ERP)) - buttons and actions

- **Add Site** (handler `addSite`)
- **Delete Site** (handler `removeSite`)
- **Resync Company** (handler `handleResyncCompany`): calls POST /api/v2/admin/masters/zoho/sync-company/:param -> backend `syncCompanyWithZoho` (routes/admin/adminMastersRoutes.js): sets status to ORPHANED_CONTACT; syncs with Zoho; shows: "Invalid company selected for resync"
- **Clear Zoho Link** (handler `handleClearZohoLink`)
- **Submit** (handler `handleSubmit`): goes to page /admin/company-master; calls GET /company; shows: "Company updated successfully"; "Company created successfully"

## AddEditCompany screen (MAKE (ERP)) - data loaded

- GET /api/v2/admin/masters/currencies
- GET /api/v2/admin/masters/zoho/linked-customer-ids
- GET /api/v2/admin/masters/zoho/customers
- GET /api/v2/admin/masters/zoho/customers/:param
- GET /api/v2/common/masters/get-country
- GET /admin/get-company-by-id/:param
- GET /api/v2/admin/masters/zoho/taxes
