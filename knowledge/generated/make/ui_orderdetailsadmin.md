# orderDetailsAdmin screen (MAKE (ERP))

User interface file `Admin/Orders/orderDetailsAdmin.js` in the MAKE (ERP) application.
Shown inside: App.
Works with data: Invoice, User, checkout, quotes.

## orderDetailsAdmin screen (MAKE (ERP)) - buttons and actions

- **Download Packaging Slip** (handler `handleDownloadPackagingSlip`): calls POST /api/v2/common/sales-order/download-packaging-slip -> backend `downloadPackagingSlipSalesOrder` (routes/common/commonSalesOrdersRoutes.js): reads checkout; shows: "Something went wrong while downloading packaging slip."
- **Close** (handler `setShowPackagingSlipModal`): changes what is shown on the screen (showPackagingSlipModal)
- **Put on Hold** (handler `handleHoldToggle`): asks first: "Release Hold"; opens Modal; calls PUT /admin/toggle-hold-order -> backend `toggleHoldOrder` (routes/AdminRoute.js): saves changes to checkout; can reject with: "Order not found"; shows: "Something went wrong"
- **Release Hold** (handler `handleHoldToggle`): asks first: "Release Hold"; opens Modal; calls PUT /admin/toggle-hold-order -> backend `toggleHoldOrder` (routes/AdminRoute.js): saves changes to checkout; can reject with: "Order not found"; shows: "Something went wrong"
- **User shipping address**
- **User billing address**
- **Change shipping address** (handler `orderDetailsDispatch`)
- **Change billing address** (handler `orderDetailsDispatch`)
- **Go To Quotation** (handler `navigate`): goes to page /admin/admin-quote/:param
- **Push all remaining unpushed line items to MES** (handler `handlePushToMes`): asks first: "Confirm Push to MES"; calls POST /admin/update/order/push-to-mes -> backend `pushSalesOrderPartsToMes` (routes/AdminRoute.js): saves changes to checkout; sets status to succeeded; shows: "Sales Order MES integration is disabled for this organization."; "Please save all unsaved changes before pushing to MES."; "Customer expected delivery date (CEDD) is required to push to MES."
- **Push To Mes** (handler `handlePushToMes`): asks first: "Confirm Push to MES"; calls POST /admin/update/order/push-to-mes -> backend `pushSalesOrderPartsToMes` (routes/AdminRoute.js): saves changes to checkout; sets status to succeeded; shows: "Sales Order MES integration is disabled for this organization."; "Please save all unsaved changes before pushing to MES."; "Customer expected delivery date (CEDD) is required to push to MES."
- **Add Line Item** (handler `handleAddLineItem`)
- **Download Invoice** (handler `handleDownloadInvoice`): calls GET /comman/download-individual-invoice/:param -> backend `handleDownloadIndividualInvoice` (routes/commonRoute.js); shows: "Failed to download invoice!"
- **Delete Invoice** (handler `handleDeleteInvoice`): asks first: "Delete Invoice"; calls DELETE /admin/delete-draft-invoice/:param -> backend `deleteInvoice` (routes/AdminRoute.js): deletes Invoice
- **Close Issue** (handler `orderDetailsDispatch`)
- **Create Draft Invoice** (handler `handleShowDraftInvoiceModal`): shows: "Please invoice at least one item"
- **Cancel** (handler `handleCancelSendToInvoice`): asks first: "Cancel Invoice Creation"
- **Update Order** (handler `handleOrderUpdate`): asks first: "Update Shipping Date"; calls POST /admin/update/order/po -> backend `updateOrderPON` (routes/AdminRoute.js): saves changes to checkout; calls POST /admin/update/order/currency-rate -> backend `updateOrderCurrencySnapshot` (routes/AdminRoute.js): saves changes to checkout, quotes; can reject with: "Invalid request parameters"; "Conversion rate cannot be updated once a Sales Order has been created"; "Record not found"; calls POST /admin/update/order/partsdata -> backend `updateOrderPartsData` (routes/AdminRoute.js): saves changes to checkout, quotes; shows: "Order is already cancelled."; "Delivery date cannot come before shipped date"; "Shipped date and delivered date cannot be before order creation date."
- **Send to Invoice** (handler `handleSendToInvoiceClick`): shows: "You do not have permission to create invoices."; "There are some unsaved changes in the order. Please save before sending invoice."; "Purchase order number is not updated."
- **Send Acknowledgment** (handler `toast.error`): opens OrderEmailRecipientModal; shows: "Some of the information in order is changed, please update the order to send acknowledgment."; "Purchase order number and document need to be updated before sending the acknowledgment."; "There are some unsaved changes, please update order before sending the acknowledgment."
- **Send Email Confirmation** (handler `toast.error`): opens OrderEmailRecipientModal; shows: "Some of the information in order is changed, please update the order to send email confirmation."; "There are some unsaved changes,please update order before sending the email confirmation."
- **Download Sales Order Pdf** (handler `handleDownloadSalesOrderPdf`): calls POST /api/v2/common/sales-order/download-sales-order-pdf -> backend `downloadSalesOrderPdf` (routes/common/commonSalesOrdersRoutes.js): can reject with: "Invalid request parameters"; shows: "Please set the Customer Expected Delivery Date before downloading the sales order PDF."; "Failed to download Sales Order PDF."
- **Show Email Record** (handler `orderDetailsDispatch`)
- **Cancel Order** (handler `handleCancelOrder`): asks first: "Cancel Order"; calls PUT /admin/cancel-order -> backend `handleOrderCancel` (routes/AdminRoute.js): saves changes to User, checkout; sets status to cancelled; shows: "An order linked to one or more invoices cannot be canceled."; "Order is already cancelled"; "Order which is already shipped cannot be cancelled."
- **Back** (handler `handleBack`): asks first: "Confirm Navigation"
- **Cancel** (handler `setShowHoldModal`): changes what is shown on the screen (showHoldModal)
- **Put on Hold** (handler `submitHoldAction`): calls PUT /admin/toggle-hold-order -> backend `toggleHoldOrder` (routes/AdminRoute.js): saves changes to checkout; can reject with: "Order not found"; shows: "Something went wrong"
- **Cancel** (handler `handleCancel`)
- **Save** (handler `handleSave`)

## orderDetailsAdmin screen (MAKE (ERP)) - data loaded

- GET /comman/get-address-by-user-id/:param
- GET /admin/getAdminUsers
- GET /api/v2/common/masters/cnc/get-all-machine-with-population
- GET /comman/get-all-payments
- GET /api/v2/common/masters/get-3dtechnology
- GET /comman/get-invoices-for-sales-order/:param
- GET /admin/get-issue-for-sales-order/:param
- GET /api/v2/s3/get-presigned-url
