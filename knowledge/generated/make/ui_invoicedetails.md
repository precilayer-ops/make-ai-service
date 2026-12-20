# InvoiceDetails screen (MAKE (ERP))

User interface file `Admin/InvoiceBill/InvoiceDetails.jsx` in the MAKE (ERP) application.
Shown inside: App.
Works with data: Company, Invoice, NvGrooves_table, User, checkout, feature_axisbores_table.

## InvoiceDetails screen (MAKE (ERP)) - buttons and actions

- **Download Delivery Docket** (handler `handleDownloadDeliveryDocket`): calls POST /download-delivery-docket-invoice; shows: "Something went wrong while downloading delivery docket."
- **Close** (handler `invoiceDetailsDispatch`)
- **Yes** (handler `setIsPreConsignmentPhotoModalOn`): changes what is shown on the screen (isPreConsignmentPhotoModalOn)
- **No** (handler `setIsPreConsignmentPhotoModalOn`): changes what is shown on the screen (isPreConsignmentPhotoModalOn)
- **User shipping address** (handler `handleShippingAddressChange`): calls POST /admin/change-shipping-address-for-so -> backend `changeShippingAddressForSO` (routes/AdminRoute.js): saves changes to checkout
- **User billing address** (handler `handleBillingAddressChange`): calls POST /admin/change-billing-address-for-so -> backend `changeBillingAddressForSo` (routes/AdminRoute.js): saves changes to checkout
- **Send Invoice To Customer** (handler `handleSendInvoiceToCustomer`): asks first: "Resend Invoice?"; calls POST /admin/send-invoice-to-customer -> backend `sendInvoiceToCustomer` (routes/AdminRoute.js): reads Invoice, User, checkout; calls PUT /admin/invoice-mark-paid -> backend `markInvoiceAsPaid` (routes/AdminRoute.js): saves changes to Invoice, checkout; sets status to paid / Completed; calls GET /admin/data-for-invoice-details/:param -> backend `getDetailsForInvoiceDetailsPage` (routes/AdminRoute.js): reads Invoice, NvGrooves_table, checkout, feature_axisbores_table, feature_holes_table, feature_shafts_table, semantic_codes_warning; shows: "Please enter email address"; "Please enter valid email address"
- **Close** (handler `handleCloseShowSendInvoiceModal`)
- **Change shipping address** (handler `invoiceDetailsDispatch`)
- **Change billing address** (handler `invoiceDetailsDispatch`)
- **Go To Quotation** (handler `navigate`): goes to page /admin/admin-quote/:param
- **Go To SO** (handler `navigate`): goes to page /admin/orders/:param
- **Add quality document** (handler `handleAddQualityDoc`)
- **Track** (handler `handleDeliveryTrackingNumber`): shows: "Please enter valid tracking details"
- **Remove tracking** (handler `handleRemoveDeliveryLink`)
- **Track External** (handler `handleDeliveryTrackingNumber`): shows: "Please enter valid tracking details"
- **Sync Status** (handler `handleSyncTracking`): calls POST /admin/invoice/sync-tracking -> backend `syncInvoiceTracking` (routes/AdminRoute.js): saves changes to Invoice; can reject with: "This shipment does not have external tracking carrier to sync"; "No tracking number associated with this invoice"; calls GET /admin/data-for-invoice-details/:param -> backend `getDetailsForInvoiceDetailsPage` (routes/AdminRoute.js): reads Invoice, NvGrooves_table, checkout, feature_axisbores_table, feature_holes_table, feature_shafts_table, semantic_codes_warning; shows: "Failed to sync tracking status. Please try again later."
- **Track Shipment Logs** (handler `setIsTrackingModalOpen`): opens Modal
- **Send Shipping Email** (handler `toast.error`): asks first: "Send Pre-Consignment Photo"; shows: "Invoice must be approved before sending the shipping email."; "Enter shipping date"; "Please update order before sending shipping email."
- **Send Delivery Email** (handler `toast.error`): shows: "Invoice must be approved before sending the delivery email."; "Invoice email must be sent before sending the delivery email."; "Shipping email must be sent before sending the delivery email."
- **Mark As Paid** (handler `handleMarkInvoiceAsPaid`): shows: "Enter shipping date"
- **Update Invoice** (handler `handleInvoiceUpdate`): asks first: "Confirm Update"; calls POST /admin/update/invoice/qualitydoc -> backend `updateInvoiceQualityDocs` (routes/AdminRoute.js): saves changes to Invoice; calls POST /admin/update/invoice/consignmentPhoto -> backend `invoiceConsignMentPictureUpload` (routes/AdminRoute.js): saves changes to Invoice; calls POST /admin/update/invoice/deliveryLink -> backend `invoiceDeliveryLinkUpdate` (routes/AdminRoute.js): saves changes to Invoice; shows: "Order is already cancelled."; "You need to select payment date to mark the order as paid."; "Delivery date cannot come before shipped date"
- **Delete Invoice** (handler `handleDeleteInvoice`): asks first: "Delete Invoice?"; goes to page /admin/customer-invoices; calls DELETE /admin/delete-draft-invoice/:param -> backend `deleteInvoice` (routes/AdminRoute.js): deletes Invoice
- **Approve** (handler `handleApproveInvoice`): asks first: "Approve Invoice?"; calls PUT /admin/approve-invoice -> backend `approveInvoice` (routes/AdminRoute.js): syncs with Zoho; can reject with: "Invoice not found"; "Invoice cannot be approved: Zoho configuration issues found."; shows: "Please update the invoice shipping date is changed"; "Please enter shipped date"
- **Send Invoice** (handler `handleShowSendInvoiceModal`): shows: "Please approve the invoice before sending the email."; "Enter shipping date"
- **Send To Email** (handler `handleSendInvoideToEmailGenericUser`): asks first: "Confirm Invoice Resend"; calls POST /admin/send-invoice-to-customer -> backend `sendInvoiceToCustomer` (routes/AdminRoute.js): reads Invoice, User, checkout; calls GET /admin/data-for-invoice-details/:param -> backend `getDetailsForInvoiceDetailsPage` (routes/AdminRoute.js): reads Invoice, NvGrooves_table, checkout, feature_axisbores_table, feature_holes_table, feature_shafts_table, semantic_codes_warning; shows: "Please approve the invoice before sending the email."; "Enter shipping date"; "Unable to sent invoice to sustomer"
- **Mark as Sent** (handler `handleMarkInvoiceAsSent`): asks first: "Mark Invoice as Sent"; calls POST /admin/mark-invoice-as-sent -> backend `markInvoiceAsSent` (routes/AdminRoute.js): saves changes to Invoice; sets status to sent / paid; calls GET /admin/data-for-invoice-details/:param -> backend `getDetailsForInvoiceDetailsPage` (routes/AdminRoute.js): reads Invoice, NvGrooves_table, checkout, feature_axisbores_table, feature_holes_table, feature_shafts_table, semantic_codes_warning; shows: "Please approve the invoice first."; "Enter shipping date"; "Something went wrong"
- **Show Email Record** (handler `invoiceDetailsDispatch`)
- **Download COC** (handler `handleDownloadCOC`): calls GET /download-cert-of-conformance-invoice/:param -> backend `handleDownloadCocForInvoice` (routes/common/commonInvoiceRoutes.js): reads Invoice, checkout; shows: "Something went wrong while downloading the pdf file."
- **Download Invoice** (handler `handleDownloadInvoice`): calls GET /comman/download-individual-invoice/:param -> backend `handleDownloadIndividualInvoice` (routes/commonRoute.js); shows: "Failed to download invoice!"
- **Back** (handler `handleBack`): asks first: "Are you sure you want to go back?"

## InvoiceDetails screen (MAKE (ERP)) - data loaded

- GET /comman/get-address-by-user-id/:param
- GET /comman/get-all-payments
- GET /admin/couriers
- GET /admin/data-for-invoice-details/:param
- GET /comman/get-invoices-for-sales-order/:param
- GET /admin/get-issue-for-sales-order/:param
- GET /api/v2/s3/get-presigned-url
- GET /api/v2/common/masters/get-billing-address-by-userid/:param
