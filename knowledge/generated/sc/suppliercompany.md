# SupplierCompany (SC (Supply Chain))

Data entity `SupplierCompany` in the SC (Supply Chain) application. Defined in `model/SupplierCompanyModel.js`. 33 fields.

Summary: Supported actions: approveBill; checkEmail; createBillForPurchaseOrder; createSupplierCompany; createSupplierRFQ; deleteSupplierDocument; findDuplicateSupplierCompany; getAllSuppliers. status can be Active, Inactive.

## SupplierCompany (SC (Supply Chain)) - fields

| Field | Shown in the UI as | Type | Meaning | Notes |
| --- | --- | --- | --- | --- |
| supplierRefId |  | String |  | required |
| companyName |  | String |  | required |
| zohoVendorId |  | String |  |  |
| vatNumber |  | String |  |  |
| taxes |  | Number |  |  |
| taxesLabel |  | String |  |  |
| taxes2 |  | Number |  |  |
| taxes2Label |  | String |  |  |
| zohoTaxId |  | String |  |  |
| zohoTax2Id |  | String |  |  |
| currency |  | String |  |  |
| bankDetails |  | String |  |  |
| typeOfServices |  | array |  |  |
| emailList |  | String |  | required |
| materialsAvailable |  | array |  |  |
| submaterialsAvailable |  | array |  |  |
| surfaceFinishAvailable |  | array |  |  |
| toleranceAvailable |  | array |  |  |
| surfaceTreatmentAvailable |  | array |  |  |
| partMarkingAvaliable |  | array |  |  |
| layerThicknessAvailable |  | array |  |  |
| providesQrTracking |  | Boolean |  |  |
| qrTrackingComment |  | String |  |  |
| providesDimensionalReport |  | Boolean |  |  |
| dimensionalReportComment |  | String |  |  |
| providesConformanceCertificate |  | Boolean |  |  |
| conformanceCertificateComment |  | String |  |  |
| capacity |  | String |  |  |
| status |  | String |  | one of: Active, Inactive |
| documentations |  | array |  |  |
| address |  | Number |  |  |
| configurationStatus |  | Boolean |  |  |
| paymentTerm |  | Number |  | required |

## SupplierCompany (SC (Supply Chain)) - statuses and allowed values

- status: Active, Inactive

## SupplierCompany (SC (Supply Chain)) - related entities

Referenced by: Bill, SupplierUser, purchaseOrder, supplierRfqOffer

## SupplierCompany (SC (Supply Chain)) - API endpoints

| Method | Path | Handler | Permission | File |
| --- | --- | --- | --- | --- |
| POST | /admin/create-supplier-company | createSupplierCompany |  | routes/AdminRoute.js |
| POST | /admin/import-suppliers-from-zoho | importSuppliersFromZoho |  | routes/AdminRoute.js |
| GET | /admin/unconfigured-suppliers | getUnconfiguredSuppliersCount |  | routes/AdminRoute.js |
| GET | /admin/linked-vendor-ids | getLinkedZohoVendorIds |  | routes/AdminRoute.js |
| GET | /admin/zoho/status | getZohoIntegrationStatus |  | routes/AdminRoute.js |
| GET | /admin/get-all-suppliers | getAllSuppliers |  | routes/AdminRoute.js |
| GET | /admin/get-supplier-by-supplier-id/:id | getSupplierById |  | routes/AdminRoute.js |
| PUT | /admin/update-supplier-company | updateSupplierCompany |  | routes/AdminRoute.js |
| POST | /admin/create-supplier-rfq | createSupplierRFQ |  | routes/AdminRoute.js |
| PUT | /admin/approve-bill | approveBill |  | routes/AdminRoute.js |
| DELETE | /admin/delete-supplier-document | deleteSupplierDocument |  | routes/AdminRoute.js |
| POST | /check-email | checkEmail |  | routes/UserRoute.js |
| POST | /create-bill-for-po | createBillForPurchaseOrder |  | routes/UserRoute.js |

## SupplierCompany (SC (Supply Chain)) - backend logic

- `approveBill` (controllers/admin/index.js)
- `checkEmail` (controllers/beforeLogin/index.js)
- `createBillForPurchaseOrder` (controllers/afterLogin/index.js)
- `createSupplierCompany` (controllers/admin/index.js)
- `createSupplierRFQ` (controllers/admin/index.js)
- `deleteSupplierDocument` (controllers/admin/index.js)
- `findDuplicateSupplierCompany` (controllers/admin/index.js)
- `getAllSuppliers` (controllers/admin/index.js)
- `getLinkedZohoVendorIds` (controllers/admin/index.js): Get list of already-linked Zoho vendor IDs
- `getSupplierById` (controllers/admin/index.js)
- `getUnconfiguredSuppliersCount` (controllers/admin/index.js): Get count of unconfigured suppliers from Zoho (via Make backend)
- `getZohoIntegrationStatus` (controllers/admin/index.js)
- `importSuppliersFromZoho` (controllers/admin/index.js): ==================================================================================== ZOHO SUPPLIER IMPORT ====================================================================================
- `mapZohoAddress` (controllers/admin/index.js)
- `syncBillToZoho` (services/ZohoBillSyncService.js): Sync bill to Zoho Books Makes a request to make_backend which handles the actual Zoho sync @param {String} billId - Local bill MongoDB ID @returns {Object} { success, zoho_bill_id, error }
- `updateSupplierCompany` (controllers/admin/index.js)
