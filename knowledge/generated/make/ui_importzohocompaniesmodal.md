# ImportZohoCompaniesModal screen (MAKE (ERP))

User interface file `Admin/Users/ImportZohoCompaniesModal.js` in the MAKE (ERP) application.
Shown inside: CompanyMaster.
Works with data: Company.

## ImportZohoCompaniesModal screen (MAKE (ERP)) - buttons and actions

- **Cancel** (handler `handleClose`)
- **Sync** (handler `handleSync`): calls POST /zoho/import-companies -> backend `importCompaniesFromZoho` (routes/admin/adminMastersRoutes.js): syncs with Zoho

## ImportZohoCompaniesModal screen (MAKE (ERP)) - data loaded

- GET /api/v2/admin/masters/zoho/linked-customer-ids
- GET /api/v2/admin/masters/zoho/customers
