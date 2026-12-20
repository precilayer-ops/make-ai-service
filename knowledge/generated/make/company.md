# Company (MAKE (ERP))

Data entity `Company` in the MAKE (ERP) application. Defined in `models/CompanyModel.js`. 26 fields.

Summary: Supported actions: approveInvoice; attachUsersToCompany; checkEmail; Code for creating the company details start; createGenericCompanyMiddleware; Code for creating the user details start; getAllCompanyWithouFilter; Code for getting all company details in company Master Starts. Shown in the UI by: AdminCompanySalesChart (inside AdminCustomerComponentNew, AdminSupplierComponentNew); AddEditCompany (inside App); AddSupplierCompany (inside App); CompanyMaster (inside App).

## Company (MAKE (ERP)) - fields

| Field | Shown in the UI as | Type | Meaning | Notes |
| --- | --- | --- | --- | --- |
| companySite |  | String[] |  |  |
| country | Country | String |  |  |
| domain |  | String |  | required |
| zohoCustomerId |  | String |  |  |
| zohoBillingAddress |  | String |  |  |
| zohoShippingAddress |  | String |  |  |
| zohoGstTreatment |  | String |  |  |
| configurationStatus |  | Boolean |  |  |
| vatNumber |  | String |  |  |
| phoneNumber |  | String |  |  |
| address1 |  | String |  |  |
| address2 |  | String |  |  |
| address3 |  | String |  |  |
| companyInvoiceEmail |  | String |  |  |
| companyEmail |  | String |  |  |
| status | Status, Admin Status: | String |  |  |
| paymentTerm |  | Number |  |  |
| companyName | Company Name, Supplier Name | String |  | required |
| taxes |  | Number |  |  |
| taxesLabel |  | String |  |  |
| taxes2 |  | Number |  |  |
| taxes2Label |  | String |  |  |
| zohoTaxId |  | String |  |  |
| zohoTax2Id |  | String |  |  |
| suffix |  | String |  | required |
| currency |  | String |  | required |

## Company (MAKE (ERP)) - status changes

- `syncCompanyWithZoho` sets status to ORPHANED_CONTACT

## Company (MAKE (ERP)) - related entities

Referenced by: User

## Company (MAKE (ERP)) - API endpoints

| Method | Path | Handler | Permission | File |
| --- | --- | --- | --- | --- |
| GET | /masters/zoho/linked-customer-ids | getLinkedZohoCustomerIds |  | routes/admin/adminMastersRoutes.js |
| GET | /masters/zoho/unconfigured-companies | getUnconfiguredCompaniesCount |  | routes/admin/adminMastersRoutes.js |
| GET | /masters/zoho/unconfigured-customers | getUnconfiguredZohoCustomers |  | routes/admin/adminMastersRoutes.js |
| POST | /masters/zoho/import-companies | importCompaniesFromZoho |  | routes/admin/adminMastersRoutes.js |
| POST | /masters/zoho/sync-company/:id | syncCompanyWithZoho |  | routes/admin/adminMastersRoutes.js |
| POST | /masters/zoho/attach-users-to-company | attachUsersToCompany |  | routes/admin/adminMastersRoutes.js |
| GET | /api/v2/admin/zoho/status | getZohoIntegrationStatus |  | routes/admin/AdminV2Route.js |
| PATCH | /api/v2/admin/company/:id | updateCompany |  | routes/admin/AdminV2Route.js |
| POST | /api/v2/admin/company/:id/zoho/relink | relinkCompanyToZoho |  | routes/admin/AdminV2Route.js |
| POST | /admin/createUser | createUser |  | routes/AdminRoute.js |
| POST | /admin/updateUser | updateUser |  | routes/AdminRoute.js |
| GET | /admin/getCompanies | getCompanies |  | routes/AdminRoute.js |
| GET | /admin/get-company-by-id/:id | getCompanyById |  | routes/AdminRoute.js |
| POST | /admin/updateCompany | updateCompany |  | routes/AdminRoute.js |
| POST | /admin/createCompany | createCompany |  | routes/AdminRoute.js |
| PUT | /admin/approve-invoice | approveInvoice |  | routes/AdminRoute.js |
| GET | /masters/get-all-company | getAllCompanyWithouFilter |  | routes/common/commonMastersRoutes.js |
| GET | /comman/fetch-users-from-same-company/:id | fetchUsersFromSameCompany |  | routes/commonRoute.js |
| POST | /registration | registration |  | routes/UserRoute.js |
| POST | /check-email | checkEmail |  | routes/UserRoute.js |
| GET | /get-company-info/:userId | getCompanyInfoUser |  | routes/UserRoute.js |

## Company (MAKE (ERP)) - backend logic

- `approveInvoice` (controllers/admin/index.js)
- `attachUsersToCompany` (controllers/admin/zohoController.js)
- `checkEmail` (controllers/beforelogin/index.js)
- `createCompany` (controllers/admin/index.js): Code for creating the company details start
- `createGenericCompanyMiddleware` (middleware/users/createGenericCompanyMiddleware.js)
- `createUser` (controllers/admin/index.js): Code for creating the user details start
- `getAllCompanyWithouFilter` (controllers/common/commonMastersController.js)
- `getCompanies` (controllers/admin/index.js): Code for getting all company details in company Master Starts
- `getCompanyById` (controllers/admin/index.js)
- `getLinkedZohoCustomerIds` (controllers/admin/zohoController.js)
- `getUnconfiguredCompaniesCount` (controllers/admin/zohoController.js)
- `getUnconfiguredZohoCustomers` (controllers/admin/zohoController.js)
- `getZohoIntegrationStatus` (controllers/admin/zohoController.js): ============================================================================= ZOHO INTEGRATION STATUS & DEFAULTS =============================================================================
- `importCompaniesFromZoho` (controllers/admin/zohoController.js): ============================================================================= ZOHO COMPANY IMPORT & SYNC =============================================================================
- `mapZohoAddress` (controllers/admin/zohoController.js)
- `preflightZohoSync` (Services/ZohoBillSyncService.js): Pre-flight validation before invoice approval. Returns a list of configuration issues that would cause Zoho sync to fail. @param {String} invoiceId @returns {{ canSync: boolean, disabled?: boolean, alreadySynced?: boolea
- `registration` (controllers/beforelogin/index.js): Registration
- `relinkCompanyToZoho` (controllers/admin/zohoController.js)
- `syncCompanyWithZoho` (controllers/admin/zohoController.js)
- `syncInvoiceToZoho` (Services/ZohoBillSyncService.js): Sync invoice to Zoho Books after approval Maps local invoice data to Zoho invoice structure @param {String} invoiceId - Local invoice MongoDB ID @returns {Object} { success, zoho_invoice_id, error }
- `updateCompany` (controllers/admin/index.js): Code for edit/ updating the company details start
- `updateCompany` (controllers/admin/mastersController.js)
- `updateUser` (controllers/admin/index.js): Code for edit/ updating the user details start

## Company (MAKE (ERP)) - screens and UI

- `Admin/AdminCharts/AdminCompanySalesChart.jsx` - shown inside: Admin/AdminCustomerComponentNew.jsx, Admin/AdminSupplierComponentNew.jsx
- `Admin/Users/AddEditCompany.js` - shown inside: App.js
- `Admin/Users/AddSupplierCompany.js` - shown inside: App.js
- `Admin/Users/CompanyMaster.js` - shown inside: App.js
- `Admin/Users/SupplierCompanyMaster.js` - shown inside: App.js
