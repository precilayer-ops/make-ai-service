# PurchaseOrders screen (MAKE (ERP))

User interface file `Admin/Orders/PurchaseOrders.js` in the MAKE (ERP) application.
Shown inside: App.

## PurchaseOrders screen (MAKE (ERP)) - buttons and actions

- **Select** (handler `setShowSalesOrderModal`): calls POST /admin/associate-so-to-po; calls GET /companies
- **NOPO** (handler `handleAddNoPo`): asks first: "Attach NOPO"; calls POST /admin/associate-so-to-po; calls GET /companies; shows: "You do not have permission to attach NOPO."
- **Close** (handler `handleClose`)
- **All Purchase Order** (handler `handleBucketFilterClick`): calls DELETE /page
- **Draft** (handler `handleBucketFilterClick`): calls DELETE /page
- **Awaiting PO Acceptance** (handler `handleBucketFilterClick`): calls DELETE /page
- **Order Processing** (handler `handleBucketFilterClick`): calls DELETE /page
- **Shipped** (handler `handleBucketFilterClick`): calls DELETE /page
- **Completed** (handler `handleBucketFilterClick`): calls DELETE /page
- **Issues** (handler `handleBucketFilterClick`): calls DELETE /page
- **Cancelled** (handler `handleBucketFilterClick`): calls DELETE /page
- **Export** (handler `setShowExportModal`): opens ExportModal
- **Purchase Order ID** (handler `handleSort`): calls GET /sortField
- **Projectname** (handler `handleSort`): calls GET /sortField
- **Sales Order ID** (handler `handleSort`): calls GET /sortField
- **Admin Owner** (handler `handleSort`): calls GET /sortField
- **Supplier** (handler `handleSort`): calls GET /sortField
- **PO#/Card** (handler `handleSort`): calls GET /sortField
- **PO Created at** (handler `handleSort`): calls GET /sortField
- **Shipped Date** (handler `handleSort`): calls GET /sortField
- **Total Price** (handler `handleSort`): calls GET /sortField
- **Dissociate SO** (handler `handleDissociateSO`): asks first: "Dissociate Sales Order"; calls POST /admin/associate-so-to-po; calls GET /companies; shows: "You do not have permission to dissociate sales orders."
- **Dissociate NOPO** (handler `handleDissociateNoPO`): asks first: "Dissociate NOPO"; calls POST /admin/associate-so-to-po; calls GET /companies; shows: "You do not have permission to dissociate NOPO."
- **Associate SO** (handler `handleAssociateSO`): opens Modal; shows: "You do not have permission to associate sales orders."

## PurchaseOrders screen (MAKE (ERP)) - fields and columns

- Admin owner = `owner`
- Ref ID = `refId`
- Supplier Filter = `supplierFilter`
- PO# = `po`
- ESD = `esd`
- Created From = `createdFrom`
- Created To = `createdTo`

## PurchaseOrders screen (MAKE (ERP)) - other labels

Default select example

## PurchaseOrders screen (MAKE (ERP)) - data loaded

- GET /admin/get-all-suppliers
- GET /admin/get-orders-for-ref-id-search/:param
- GET /admin/get-purchase-orders-for-ref-id-search/:param
- GET /admin/fetch-filtered-pos
- GET /admin/getAdminUsers
