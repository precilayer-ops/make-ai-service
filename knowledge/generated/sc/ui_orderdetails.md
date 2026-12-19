# OrderDetails screen (SC (Supply Chain))

User interface file `routes/OrderDetails/OrderDetails.jsx` in the SC (Supply Chain) application.
Page route: `/order-details/:id`.
Shown inside: App.
Works with data: Bill, SupplierCompany, purchaseOrder.

## OrderDetails screen (SC (Supply Chain)) - buttons and actions

- **Close** (handler `handleIssueModalClose`)
- **Proceed** (handler `handleProceedAcceptPOClick`): calls PUT /common/accept-po -> backend `handleAcceptPO` (routes/CommonRoute.js): saves changes to purchaseOrder; sets status to Order Processing; calls PUT /update-esd -> backend `updateExpectedShippingDates` (routes/UserRoute.js): saves changes to purchaseOrder; shows: "Please selected expected shipping date."; "Please enter reason to change the Expected Shipping date."; "Something went wrong while accepting PO"
- **Close** (handler `handleClose`)
- **Send For Approval** (handler `handleCreateBill`): asks first: "Send for Approval"; calls POST /create-bill-for-po -> backend `createBillForPurchaseOrder` (routes/UserRoute.js): reads Bill, SupplierCompany, purchaseOrder; shows: "Purchase order number is not updated.Please contact admin"; "Please enter valid shipping details for parts. Bill amount cannot be zero."; "Please upload invoice document"
- **Close** (handler `closeCreateInvoiceModal`)
- **&nbsp; Download PO** (handler `handlePODownloadClick`): calls POST /common/download-po-pdf -> backend `downloadPurchaseOrderPdf` (routes/CommonRoute.js): reads purchaseOrder
- **Accept PO** (handler `handleAcceptPOClick`): opens Modal
- **Download PO** (handler `handlePODownloadClick`): calls POST /common/download-po-pdf -> backend `downloadPurchaseOrderPdf` (routes/CommonRoute.js): reads purchaseOrder
- **&nbsp; Download QR Drawing File** (handler `originalname.endsWith`): calls GET /s3/get-presigned-url -> backend `getPresignedUrl` (routes/s3Routes.js)
- **Create New Invoice** (handler `handleCreateNewInvoiceClick`): opens Modal; shows: "All items for this order are already invoiced"

## OrderDetails screen (SC (Supply Chain)) - fields and columns

- Invoice Document: = `billDocument`
- Consignment Photos: = `billDate`
- Quality Documents: = `dueDate`

## OrderDetails screen (SC (Supply Chain)) - data loaded

- GET /api/v2/common/masters/materials-list
- GET /admin/get-3dtechnology
- GET /common/bills/purchase-order/:param
- GET /common/get-all-po-issue
- GET /get-order-by-id/:param
- GET /s3/get-presigned-url
