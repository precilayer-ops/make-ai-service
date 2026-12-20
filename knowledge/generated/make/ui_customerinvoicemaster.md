# CustomerInvoiceMaster screen (MAKE (ERP))

User interface file `Admin/InvoiceBill/CustomerInvoiceMaster.jsx` in the MAKE (ERP) application.
Shown inside: App.

## CustomerInvoiceMaster screen (MAKE (ERP)) - buttons and actions

- **All Invoices** (handler `handleBucketFilterClick`): calls DELETE /page
- **Draft** (handler `handleBucketFilterClick`): calls DELETE /page
- **Approved** (handler `handleBucketFilterClick`): calls DELETE /page
- **Shipment notified** (handler `handleBucketFilterClick`): calls DELETE /page
- **Sent** (handler `handleBucketFilterClick`): calls DELETE /page
- **Paid** (handler `handleBucketFilterClick`): calls DELETE /page
- **Export** (handler `setShowExportModal`): opens ExportModal
- **Invoice Number** (handler `handleSort`): calls GET /sortField
- **Invoice Date** (handler `handleSort`): calls GET /sortField
- **Order ID** (handler `handleSort`): calls GET /sortField
- **PO#/Card** (handler `handleSort`): calls GET /sortField
- **Amount** (handler `handleSort`): calls GET /sortField
- **Shipped** (handler `handleSort`): calls GET /sortField
- **Delivered** (handler `handleSort`): calls GET /sortField
- **Due Date** (handler `handleSort`): calls GET /sortField

## CustomerInvoiceMaster screen (MAKE (ERP)) - fields and columns

- Admin owner = `owner`
- Invoice No = `invoiceNo`
- Ref ID = `refId`
- Company Filter = `companyIds`
- User Filter = `usersId`
- PO Number = `po`
- Created From = `createdFrom`
- Created To = `createdTo`

## CustomerInvoiceMaster screen (MAKE (ERP)) - other labels

Default select example

## CustomerInvoiceMaster screen (MAKE (ERP)) - data loaded

- GET /admin/fetch-filtered-invoices
- GET /admin/get-invoice-for-sales-ref-search/:param
- GET /admin/getAdminUsers
- GET /api/v2/common/masters/get-all-company
- GET /comman/get-all-users
