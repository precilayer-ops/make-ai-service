# Order screen (MAKE (ERP))

User interface file `Admin/Orders/Order.js` in the MAKE (ERP) application.
Shown inside: App.

## Order screen (MAKE (ERP)) - buttons and actions

- **All Sales Order** (handler `handleBucketFilterClick`): calls DELETE /page
- **In Progress** (handler `handleBucketFilterClick`): calls DELETE /page
- **Hold** (handler `handleBucketFilterClick`): calls DELETE /page
- **Shipped** (handler `handleBucketFilterClick`): calls DELETE /page
- **Delivered** (handler `handleBucketFilterClick`): calls DELETE /page
- **Completed** (handler `handleBucketFilterClick`): calls DELETE /page
- **Issues** (handler `handleBucketFilterClick`): calls DELETE /page
- **Cancelled** (handler `handleBucketFilterClick`): calls DELETE /page
- **Export** (handler `setShowExportModal`): opens ExportModal
- **Order ID** (handler `handleSort`): calls GET /sortField
- **Project Name** (handler `handleSort`): calls GET /sortField
- **PO#/Card** (handler `handleSort`): calls GET /sortField
- **SO Date** (handler `handleSort`): calls GET /sortField
- **Hold Reason** (handler `handleSort`): calls GET /sortField
- **CEDD** (handler `handleSort`): calls GET /sortField
- **UserName** (handler `handleSort`): calls GET /sortField
- **Total Price** (handler `handleSort`): calls GET /sortField

## Order screen (MAKE (ERP)) - fields and columns

- Sales Owner = `adminOwnerId`
- Ref ID = `refId`
- Company Filter = `company`
- User Filter = `user`
- PO Number = `po`
- Created From = `createdFrom`
- Created To = `createdTo`
- CEDD = `cedd`

## Order screen (MAKE (ERP)) - data loaded

- GET /comman/get-all-users
- GET /admin/fetch-filtered-orders
- GET /admin/get-orders-for-ref-id-search/:param
- GET /api/v2/common/masters/get-all-company
- GET /admin/getAdminUsers
