# SupplierCompanyMaster screen (MAKE (ERP))

User interface file `Admin/Users/SupplierCompanyMaster.js` in the MAKE (ERP) application.
Shown inside: App.

## SupplierCompanyMaster screen (MAKE (ERP)) - buttons and actions

- **Sync Now** (handler `handleImportZoho`): opens ImportZohoSuppliersModal
- **Sync from Zoho** (handler `handleImportZoho`): opens ImportZohoSuppliersModal
- **Create Supplier Company** (handler `navigate`): goes to page /admin/add-supplier-company
- **Resync** (handler `setActiveActionDropdown`): calls GET /api/v2/admin/masters/zoho/vendors/:param -> backend `getZohoVendorById` (routes/admin/adminMastersRoutes.js): syncs with Zoho; calls PUT /admin/update-supplier-company; calls GET /companies

## SupplierCompanyMaster screen (MAKE (ERP)) - fields and columns

- Supplier Name = `name`
- Supplier Ref ID = `refId`
- Country = `country`

## SupplierCompanyMaster screen (MAKE (ERP)) - data loaded

- GET /admin/get-all-suppliers
- GET /admin/unconfigured-suppliers
- GET /api/v2/admin/masters/zoho/vendors/:param
