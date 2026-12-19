# SupplierBillsMaster screen (MAKE (ERP))

User interface file `Admin/InvoiceBill/SupplierBillsMaster.jsx` in the MAKE (ERP) application.
Shown inside: App.

## SupplierBillsMaster screen (MAKE (ERP)) - buttons and actions

- **All Bills** (handler `handleBucketFilterClick`): calls DELETE /page
- **Pending For Approval** (handler `handleBucketFilterClick`): calls DELETE /page
- **Approved** (handler `handleBucketFilterClick`): calls DELETE /page
- **Paid** (handler `handleBucketFilterClick`): calls DELETE /page
- **Rejected** (handler `handleBucketFilterClick`): calls DELETE /page
- **Export** (handler `setShowExportModal`): opens ExportModal
- **Bill Ref** (handler `handleSort`): calls GET /sortField
- **Supplier Bill No** (handler `handleSort`): calls GET /sortField
- **PO#** (handler `handleSort`): calls GET /sortField
- **Supplier** (handler `handleSort`): calls GET /sortField
- **Amount** (handler `handleSort`): calls GET /sortField
- **Bill Date** (handler `handleSort`): calls GET /sortField
- **Due Date** (handler `handleSort`): calls GET /sortField

## SupplierBillsMaster screen (MAKE (ERP)) - fields and columns

- Admin owner = `owner`
- Supplier Bill Number = `billNumber`
- Ref ID = `refId`
- Supplier Filter = `supplierFilter`
- PO# = `po`
- Created From = `createdFrom`
- Created To = `createdTo`

## SupplierBillsMaster screen (MAKE (ERP)) - other labels

Default select example

## SupplierBillsMaster screen (MAKE (ERP)) - data loaded

- GET /admin/get-all-suppliers
- GET /admin/get-bill-for-bill-number-search/:param
- GET /admin/fetch-filtered-bills
- GET /admin/getAdminUsers
