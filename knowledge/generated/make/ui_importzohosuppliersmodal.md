# ImportZohoSuppliersModal screen (MAKE (ERP))

User interface file `Admin/Users/ImportZohoSuppliersModal.js` in the MAKE (ERP) application.
Shown inside: SupplierCompanyMaster.

## ImportZohoSuppliersModal screen (MAKE (ERP)) - buttons and actions

- **Cancel** (handler `handleClose`)
- **Import** (handler `handleImport`): calls POST /admin/import-suppliers-from-zoho

## ImportZohoSuppliersModal screen (MAKE (ERP)) - data loaded

- GET /api/v2/admin/masters/zoho/vendors
- GET /api/v2/common/masters/organization
- GET /admin/linked-vendor-ids
