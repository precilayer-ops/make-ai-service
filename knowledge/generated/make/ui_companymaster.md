# CompanyMaster screen (MAKE (ERP))

User interface file `Admin/Users/CompanyMaster.js` in the MAKE (ERP) application.
Shown inside: App.
Works with data: Company.

## CompanyMaster screen (MAKE (ERP)) - buttons and actions

- **Sync Now** (handler `handleImportZoho`): opens ImportZohoCompaniesModal
- **Sync from Zoho** (handler `handleImportZoho`): opens ImportZohoCompaniesModal
- **Billing** (handler `setAddressModal`): changes what is shown on the screen (addressModal)
- **Shipping** (handler `setAddressModal`): changes what is shown on the screen (addressModal)
- **Resync** (handler `setActiveActionDropdown`): calls POST /api/v2/admin/masters/zoho/sync-company/:param -> backend `syncCompanyWithZoho` (routes/admin/adminMastersRoutes.js): sets status to ORPHANED_CONTACT; syncs with Zoho
- **❌ Delink from Zoho** (handler `handleDelink`): calls PATCH /api/v2/admin/company/:param -> backend `updateCompany` (routes/admin/AdminV2Route.js): saves changes to Company; syncs with Zoho; shows: "Error delinking company"
- **🔗 Connect with Other Customer** (handler `handleShowCustomerList`): calls GET /api/v2/admin/masters/zoho/unconfigured-customers -> backend `getUnconfiguredZohoCustomers` (routes/admin/adminMastersRoutes.js): syncs with Zoho; shows: "No unconfigured customers found in Zoho"; "Error loading customer list"
- **Back** (handler `setOrphanedContactModal`): changes what is shown on the screen (orphanedContactModal)
- **Relink Customer** (handler `handleRelinkCustomer`): calls POST /api/v2/admin/company/:param/zoho/relink -> backend `relinkCompanyToZoho` (routes/admin/AdminV2Route.js): saves changes to Company; syncs with Zoho; shows: "Error linking company"
- **Cancel** (handler `setOrphanedContactModal`): changes what is shown on the screen (orphanedContactModal)

## CompanyMaster screen (MAKE (ERP)) - fields and columns

- Company Name = `name`
- Site = `site`
- Country = `country`

## CompanyMaster screen (MAKE (ERP)) - data loaded

- GET /api/v2/common/masters/get-all-company
