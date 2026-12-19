# Invoice (MAKE (ERP))

Data entity `Invoice` in the MAKE (ERP) application. Defined in `models/InvoiceModel.js`. 47 fields.

Summary: Supported actions: applyCommonFilters; approveInvoice; callBackToSaveEmailTrackingInfo; changeAdminOwnerInvoice; changeInvoiceAdminOwner; createInvoice; deleteInvoice; downloadDeliveryDocketInvoice. Shown in the UI by: CustomerInvoiceMaster (inside App); InvoiceDetails (inside App); ProformaInvoiceModal (inside orderDetailsAdmin); adminInvoiceApi.

## Invoice (MAKE (ERP)) - fields

| Field | Shown in the UI as | Type | Meaning | Notes |
| --- | --- | --- | --- | --- |
| userId |  | ObjectId |  | links to User |
| invoiceNumber |  | String |  | required |
| erpInvoiceNumber |  | String |  |  |
| zohoInvoiceNumber |  | String |  |  |
| invoiceTotalAmount |  | Number |  | required |
| invoiceAdditionalCost |  | Number |  |  |
| invoiceShippingCharge |  | Number |  |  |
| invoiceShippingTax1 |  | Number |  |  |
| invoiceShippingTax2 |  | Number |  |  |
| invoiceAdjustmentValue |  | Number |  |  |
| invoiceCertificationsCharge |  | Number |  |  |
| invoiceCertificationsTax1 |  | Number |  |  |
| invoiceCertificationsTax2 |  | Number |  |  |
| salesOrderId |  | ObjectId |  | links to checkout |
| isSent |  | Boolean |  |  |
| isShippingEmailSent |  | Boolean |  |  |
| isPaid |  | Boolean |  |  |
| isApproved |  | Boolean |  |  |
| status | Status, Admin Status: | String |  | required |
| paymentTerm |  | Number |  |  |
| sentDate |  | Date |  |  |
| partsData |  | array |  |  |
| deliveryDate |  | Date |  |  |
| shippedDate |  | Date |  |  |
| adminComments |  | array |  | links to User |
| qualityDocuments |  | array |  |  |
| consignmentPhotos |  | array |  |  |
| paymentDate |  | Date |  |  |
| dueDate |  | Date |  |  |
| invoiceEmailRecord |  | array |  |  |
| deliveryTrackingLink |  | String |  |  |
| shippingCarrier |  | String |  |  |
| trackingStatus |  | String |  |  |
| trackingHistory |  | array |  |  |
| zoho_invoice_id |  | String |  |  |
| zoho_sync_status |  | String |  | one of: pending, synced, failed, deleted |
| zoho_sync_error |  | String |  |  |
| zoho_sync_timestamp |  | Date |  |  |
| zoho_sync_retry_count |  | Number |  |  |
| zoho_sync_last_retry_at |  | Date |  |  |
| zoho_sync_next_retry_at |  | Date |  |  |
| zohoLineItemSyncLog |  | new[] |  |  |
| zoho_requires_review |  | Boolean |  |  |
| invoiceCurrencySnapshot |  | Number |  |  |
| createdAt |  | Date |  |  |
| updatedAt |  | Date |  |  |
| adminOwnerId | Sales Owner, Sales owner | String |  |  |

## Invoice (MAKE (ERP)) - status changes

- `createInvoice` sets status to draft
- `handleInvoiceDeleted` sets status to draft
- `handleInvoiceUpdated` sets status to viewed
- `handleTrackingUpdated` sets status to processing / processed / failed
- `markInvoiceAsPaid` sets status to paid / Completed
- `markInvoiceAsSent` sets status to sent / paid
- `markInvoiceStatus` sets status to approved

## Invoice (MAKE (ERP)) - statuses and allowed values

- zoho_sync_status: pending, synced, failed, deleted

## Invoice (MAKE (ERP)) - API endpoints

| Method | Path | Handler | Permission | File |
| --- | --- | --- | --- | --- |
| GET | /api/v2/admin/zoho/status | getZohoIntegrationStatus |  | routes/admin/AdminV2Route.js |
| POST | /export/customer-invoices | exportCustomerInvoices |  | routes/admin/exportRoutes.js |
| POST | /admin/update-invoice-comment | updateInvoiceAdminComment |  | routes/AdminRoute.js |
| GET | /admin/get-dashboard-data-make | fetchDashboardDataForMake |  | routes/AdminRoute.js |
| POST | /admin/create-invoice | createInvoice |  | routes/AdminRoute.js |
| DELETE | /admin/delete-draft-invoice/:invoiceId | deleteInvoice |  | routes/AdminRoute.js |
| POST | /admin/send-invoice-to-customer | sendInvoiceToCustomer |  | routes/AdminRoute.js |
| POST | /admin/mark-invoice-as-sent | markInvoiceAsSent |  | routes/AdminRoute.js |
| GET | /admin/data-for-invoice-details/:invoiceId | getDetailsForInvoiceDetailsPage |  | routes/AdminRoute.js |
| POST | /admin/change-invoice-admin-owner | changeAdminOwnerInvoice |  | routes/AdminRoute.js |
| GET | /admin/fetch-filtered-invoices | fetchFilteredInvoices |  | routes/AdminRoute.js |
| POST | /admin/update/invoice/qualitydoc | updateInvoiceQualityDocs |  | routes/AdminRoute.js |
| POST | /admin/update/invoice/consignmentPhoto | invoiceConsignMentPictureUpload |  | routes/AdminRoute.js |
| POST | /admin/update/invoice/deliveryLink | invoiceDeliveryLinkUpdate |  | routes/AdminRoute.js |
| POST | /admin/invoice/sync-tracking | syncInvoiceTracking |  | routes/AdminRoute.js |
| PUT | /admin/invoice/shipped-date | invoiceShippingDateUpdate |  | routes/AdminRoute.js |
| PUT | /admin/invoice/delivery-date | invoiceDeliveryDateUpdate |  | routes/AdminRoute.js |
| PUT | /admin/invoice-mark-paid | markInvoiceAsPaid |  | routes/AdminRoute.js |
| PUT | /admin/approve-invoice | approveInvoice |  | routes/AdminRoute.js |
| GET | /admin/invoice-zoho-preflight/:invoiceId | preflightInvoiceZohoSync |  | routes/AdminRoute.js |
| POST | /admin/mail/invoice-delivery-update | sendInvoiceDeliveryEmail |  | routes/AdminRoute.js |
| POST | /admin/mail/invoice-shipping-update | sendInvoiceShippingEmail |  | routes/AdminRoute.js |
| GET | /admin/get-invoice-for-sales-ref-search/:salesRef | fetchInvoiceForSalesRefSearch |  | routes/AdminRoute.js |
| GET | /admin/process-timing | getProcessTimingData |  | routes/AdminRoute.js |
| GET | /invoice/download-cert-of-conformance-invoice/:id | handleDownloadCocForInvoice |  | routes/common/commonInvoiceRoutes.js |
| POST | /invoice/download-delivery-docket-invoice | downloadDeliveryDocketInvoice |  | routes/common/commonInvoiceRoutes.js |
| POST | /sales-order/download-proforma-invoice-pdf | downloadProformaInvoicePdf |  | routes/common/commonSalesOrdersRoutes.js |
| GET | /comman/get-invoices-for-sales-order/:orderId | getInvoicesForSalesOrder |  | routes/commonRoute.js |
| GET | /comman/download-individual-invoice/:id | handleDownloadIndividualInvoice |  | routes/commonRoute.js |
| POST | /webhooks/zoho/invoice-updated | handleInvoiceUpdated |  | routes/webhooks.js |
| POST | /webhooks/zoho/invoice-deleted | handleInvoiceDeleted |  | routes/webhooks.js |
| POST | /webhooks/shipsagar/tracking-updated | handleTrackingUpdated |  | routes/webhooks.js |

## Invoice (MAKE (ERP)) - backend logic

- `applyCommonFilters` (controllers/user/index.js)
- `approveInvoice` (controllers/admin/index.js)
- `callBackToSaveEmailTrackingInfo` (controllers/admin/index.js)
- `callBackToSaveEmailTrackingInfo` (controllers/commanController.js)
- `changeAdminOwnerInvoice` (controllers/admin/index.js)
- `changeInvoiceAdminOwner` (controllers/admin/index.js)
- `createInvoice` (controllers/admin/index.js)
- `deleteInvoice` (controllers/admin/index.js)
- `downloadDeliveryDocketInvoice` (controllers/common/commonInvoiceController.js)
- `exportCustomerInvoices` (controllers/admin/exportController.js): Export Customer Invoices
- `fetchDashboardDataForMake` (controllers/admin/index.js): =============================================================== Update api calls after implemeting checkIfAdmin middleware ===============================================================
- `fetchFilteredInvoices` (controllers/admin/index.js)
- `fetchInvoiceForSalesRefSearch` (controllers/admin/index.js)
- `getDetailsForInvoiceDetailsPage` (controllers/admin/index.js)
- `getProcessTimingData` (controllers/admin/index.js)
- `getZohoIntegrationStatus` (controllers/admin/zohoController.js): ============================================================================= ZOHO INTEGRATION STATUS & DEFAULTS =============================================================================
- `handleDownloadCocForInvoice` (controllers/common/commonInvoiceController.js)
- `handleInvoiceDeleted` (controllers/webhooks/ZohoWebhookController.js): Handle Zoho Books invoice deleted webhook This is triggered when an invoice is deleted in Zoho Books
- `handleInvoiceUpdated` (controllers/webhooks/ZohoWebhookController.js): Handle Zoho Books invoice updated webhook This is triggered when an invoice is updated in Zoho Books (e.g., paid, sent, etc.)
- `handleTrackingUpdated` (controllers/webhooks/ShipSagarWebhookController.js)
- `invoiceConsignMentPictureUpload` (controllers/admin/index.js)
- `invoiceDeliveryDateUpdate` (controllers/admin/index.js)
- `invoiceDeliveryLinkUpdate` (controllers/admin/index.js)
- `invoiceShippingDateUpdate` (controllers/admin/index.js)
- `markInvoiceAsPaid` (controllers/admin/index.js)
- `markInvoiceAsSent` (controllers/admin/index.js)
- `markInvoiceStatus` (controllers/admin/index.js)
- `preflightZohoSync` (Services/ZohoBillSyncService.js): Pre-flight validation before invoice approval. Returns a list of configuration issues that would cause Zoho sync to fail. @param {String} invoiceId @returns {{ canSync: boolean, disabled?: boolean, alreadySynced?: boolea
- `registerShipmentTracking` (controllers/admin/index.js)
- `runZohoInvoiceRetryCycle` (cron/zohoSyncRetryScheduler.js)

## Invoice (MAKE (ERP)) - screens and UI

- `Admin/InvoiceBill/CustomerInvoiceMaster.jsx` - shown inside: App.js
- `Admin/InvoiceBill/InvoiceDetails.jsx` - shown inside: App.js
- `Admin/Orders/ProformaInvoiceModal.jsx` - shown inside: Admin/Orders/orderDetailsAdmin.js
- `api/customer/invoices/adminInvoiceApi.js`
- `api/customer/invoices/commonInvoiceApi.js` - shown inside: Admin/InvoiceBill/InvoiceDetails.jsx
