# PurchaseOrderDetails screen (MAKE (ERP))

User interface file `Admin/Orders/PurchaseOrderDetails.js` in the MAKE (ERP) application.
Shown inside: App.
Works with data: checkout, purchaseOrderIssue.

## PurchaseOrderDetails screen (MAKE (ERP)) - buttons and actions

- **Close** (handler `setShowExpectedDateModal`): changes what is shown on the screen (showExpectedDateModal)
- **Process** (handler `handleProceedAcceptPOClick`): calls PUT /common/accept-po; calls GET /admin/get-purchase-order-by-id/:param; calls GET /comman/getPurchaseOrderRelatedIssue -> backend `getPurchaseOrderRelatedIssue` (routes/commonRoute.js): reads purchaseOrderIssue; shows: "Please selected expected shipping date."; "Please enter reason to change the Expected Shipping date."; "Something went wrong while accepting PO"
- **Close** (handler `handleCloseESDAcceptPOModal`)
- **Send to entered email** (handler `handleAddEmail`): opens a dialog or panel (showCaptchaModal); calls POST /admin/send-email-confirmation
- **Close** (handler `AntModal.error`)
- **Send to Selected Emails** (handler `handleSentEmailClickInModal`): opens a dialog or panel (showCaptchaModal); calls POST /admin/send-email-confirmation
- **Organization shipping address**
- **Contact Customer Service**
- **Back** (handler `handleRaiseIssueBack`)
- **Raise Issue Next** (handler `handleRaiseIssueNext`): asks first: "Submit Issue"; calls POST /admin/submit-issue-for-po; shows: "Issue description is required."; "If there is no issue in any parts, kindly select the not a part issue option"
- **Proceed** (handler `handleUpdateESD`): calls PUT /update-esd; shows: "Expected Shipping date updated successfully"; "Something went wrong while updating expected shipping date"
- **Close** (handler `handleCloseESDChangeModal`)
- **Change organization shipping address** (handler `handleChangeAddress`): opens PreviewAddressModal
- **View ESD Record** (handler `setShowExpectedDateModal`): opens Modal
- **Show email record** (handler `setShowEmailRecord`): opens EmailRecordModal
- **Rating** (handler `handleRating`): calls PUT /admin/order-rating
- **Submit** (handler `handleFeedBackSubmit`): calls POST /admin/submit-feed-back; shows: "Feedback submitted successfully"; "Something went wrong while submitting feedback"
- **Close Issue** (handler `setOrderIssue`): changes what is shown on the screen (orderIssue)
- **Update PO Note & TnC** (handler `handleUpdatePONotesAndTnc`): calls POST /admin/update-po-notes
- **Create Bill** (handler `handleCreateBill`): asks first: "Send for Approval"; goes to page /admin/bill-details/:param; calls POST /create-bill-for-po; shows: "Cannot create bill for draft order."; "Order need to be accepted in order to create bill."; "Purchase order number is not updated."
- **Batch download all technical drawings** (handler `setIsBatchFileDownloading`): calls POST /common/download-batch-rfq-offer; shows: "Failed to download batch file at the moment"
- **Cancel** (handler `handleCancelCreateBill`)
- **Update Order** (handler `handleOrderUpdate`): asks first: "Confirm Update"; calls POST /admin/update-order-charges -> backend `updateOrderCharges` (routes/AdminRoute.js): saves changes to checkout; calls PUT /admin/update-purchase-order-po-number-by-id; calls POST /admin/update/order/qr-information-update; shows: "Order is already cancelled"; "Purchase order number is mandatory."; "Delivery date cannot come before shipped date"
- **Change ESD** (handler `setEsdChangeModalVisible`): opens Modal
- **Approve Final PO** (handler `handleApprovePOClick`)
- **Delete Order** (handler `handleDeleteOrderClick`): asks first: "Delete Draft Order"; goes to page /admin/purchase-orders; calls POST /admin/delete-draft-po
- **Chat** (handler `showDrawer`)
- **Send Email Confirmation** (handler `setIsModalVisible`): opens EmailModal
- **Download PO** (handler `handlePODownloadClick`): calls POST /common/download-po-pdf; shows: "Purchase order number is mandatory to use this functionality."; "Please update order to use this functionality."
- **Create New Bill** (handler `handleCreateNewBillClick`)
- **Raise Issue** (handler `setRaiseIssueModal`): opens Modal
- **Accept PO For Supplier** (handler `handleAcceptPOClick`)
- **Back** (handler `handleBack`): asks first: "Confirm Navigation"
- **Cancel Order** (handler `handleCancelPurchaseOrder`): asks first: "Confirm Order Cancellation"; opens Modal; goes to page /admin/purchase-orders; calls PUT /admin/cancel-purchase-order; calls POST /admin/delete-draft-po; shows: "An order linked to one or more bills cannot be canceled."; "Order is already cancelled"; "Something went wrong"

## PurchaseOrderDetails screen (MAKE (ERP)) - other labels

Select All

## PurchaseOrderDetails screen (MAKE (ERP)) - data loaded

- GET /api/v2/common/masters/cnc/get-all-machine-with-population
- GET /api/v2/common/masters/materials-list
- GET /api/v2/common/masters/get-3dtechnology
- GET /common/bills/purchase-order/:param
- GET /common/get-all-po-issue
- GET /get-organization-address
- GET /api/v2/s3/get-presigned-url
- GET /admin/get-purchase-order-by-id/:param
