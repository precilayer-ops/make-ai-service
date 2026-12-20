# checkout (MAKE (ERP))

Data entity `checkout` in the MAKE (ERP) application. Defined in `models/CheckoutModel.js`. 39 fields.

Summary: Supported actions: addDeliveryComment; Add Expense; Add Milestone; applyCommonFilters; buildOrdersForExport; callBackToSaveEmailTrackingInfo; changeBillingAddressForSo; changeSalesOrderAdminOwner.

## checkout (MAKE (ERP)) - fields

| Field | Shown in the UI as | Type | Meaning | Notes |
| --- | --- | --- | --- | --- |
| userId |  | ObjectId |  | links to User |
| quoteId |  | ObjectId |  | links to quotes |
| RefId |  | String |  |  |
| poDocumentFile |  | String |  |  |
| purchaseOrderNumber |  | String |  |  |
| isCompleted |  | Boolean |  |  |
| isCancelled |  | Boolean |  |  |
| completedOn |  | Date |  |  |
| orderNumberLater |  | Boolean |  |  |
| tax |  | Number |  |  |
| tax2 |  | Number |  |  |
| subTotal |  | Number |  |  |
| customerExpectedDeliveryDate |  | Date |  |  |
| currencySnapshot |  | Number |  | required |
| currencyChangeRecord |  | array |  |  |
| shippingAddress |  | String |  |  |
| billingAddress |  | String |  |  |
| adminComments |  | array |  | links to User |
| shippingCharge |  | Number |  |  |
| orderCertificationsCost |  | Number |  |  |
| mesIntegration |  | String |  | one of: pending, succeeded, failed, disabled |
| quoteSelectedShipMethod |  | Number |  | required |
| transactionId |  | ObjectId |  | links to transactions |
| qualityRating |  | Number |  |  |
| valueForMoneyRating |  | Number |  |  |
| overAllRating |  | Number |  |  |
| feedBackComment |  | String |  |  |
| customerUniquePaymentIntentId |  | String |  |  |
| status | Status, Admin Status: | String |  |  |
| holdReason |  | String |  |  |
| holdRemarks |  | String |  |  |
| purchaseOrderId |  | String |  |  |
| adminOwnerId | Sales Owner, Sales owner | String |  |  |
| adjustmentValue |  | Number |  |  |
| isConfirmationSent |  | Boolean |  |  |
| isAcknowledgmentSent |  | Boolean |  |  |
| confirmationEmailRecord |  | array |  |  |
| paymentDetails |  | String |  |  |
| refundAmount |  | Number |  |  |

## checkout (MAKE (ERP)) - status changes

- `addMilestone` sets status to Active
- `callBackToSaveEmailTrackingInfo` sets status to succeed / refunded (only when status is succeeded)
- `createInvoice` sets status to draft
- `handleOrderCancel` sets status to cancelled
- `handleShippingCharge` sets status to succeeded / succeed / disabled
- `markInvoiceAsPaid` sets status to paid / Completed
- `pushSalesOrderPartsToMes` sets status to succeeded

## checkout (MAKE (ERP)) - statuses and allowed values

- mesIntegration: pending, succeeded, failed, disabled

## checkout (MAKE (ERP)) - related entities

Referenced by: Invoice, issue, milestone, sales_order_expense

## checkout (MAKE (ERP)) - API endpoints

| Method | Path | Handler | Permission | File |
| --- | --- | --- | --- | --- |
| POST | /sales-order/milestone/add | addMilestone |  | routes/admin/adminSalesOrdersRoutes.js |
| POST | /sales-order/expense | addExpense |  | routes/admin/adminSalesOrdersRoutes.js |
| GET | /sales-order/gp-analysis | getGpAnalysisData |  | routes/admin/adminSalesOrdersRoutes.js |
| POST | /admin/update/order/po | updateOrderPON |  | routes/AdminRoute.js |
| POST | /admin/update/order/currency-rate | updateOrderCurrencySnapshot |  | routes/AdminRoute.js |
| POST | /admin/update/order/partsdata | updateOrderPartsData |  | routes/AdminRoute.js |
| POST | /admin/update/order/push-to-mes | pushSalesOrderPartsToMes |  | routes/AdminRoute.js |
| POST | /admin/update/order/consignmentPhoto | updateOrderConsignmentPictures |  | routes/AdminRoute.js |
| POST | /admin/update/order/qualitydoc | upDateQualityDocs |  | routes/AdminRoute.js |
| GET | /admin/update/completeStatus | updateCompleteStatus |  | routes/AdminRoute.js |
| POST | /admin/update/comment | addDeliveryComment |  | routes/AdminRoute.js |
| POST | /admin/update/order/deliveryLink | updateDeliveryLink |  | routes/AdminRoute.js |
| POST | /admin/mail/delivery-update | updateDeliveryMail |  | routes/AdminRoute.js |
| POST | /admin/mail/shipped-update | updateShippedDateMail |  | routes/AdminRoute.js |
| POST | /admin/update/expected-delivery | updateExpectedDlvryDate |  | routes/AdminRoute.js |
| POST | /admin/update/shipped-date | updateShippedDate |  | routes/AdminRoute.js |
| PUT | /admin/cancel-order | handleOrderCancel |  | routes/AdminRoute.js |
| PUT | /admin/toggle-hold-order | toggleHoldOrder |  | routes/AdminRoute.js |
| POST | /admin/update-order-comment | handleOrderAdminComment |  | routes/AdminRoute.js |
| POST | /admin/update-order-charges | updateOrderCharges |  | routes/AdminRoute.js |
| GET | /admin/download-user-data | handleDownloadUsersData |  | routes/AdminRoute.js |
| POST | /admin/change-sales-order-admin-owner | changeSalesOrderAdminOwner |  | routes/AdminRoute.js |
| POST | /admin/change-cedd | handleChangeCEDD |  | routes/AdminRoute.js |
| POST | /admin/change-shipping-address-for-so | changeShippingAddressForSO |  | routes/AdminRoute.js |
| POST | /admin/change-billing-address-for-so | changeBillingAddressForSo |  | routes/AdminRoute.js |
| GET | /admin/get-sales-order-for-all-quote | getSalesOrdersForAllQuotation |  | routes/AdminRoute.js |
| GET | /admin/get-dashboard-data-make | fetchDashboardDataForMake |  | routes/AdminRoute.js |
| GET | /admin/ytd-spend | getYtdSpendData |  | routes/AdminRoute.js |
| GET | /admin/sales-conversion | getYtdConversionData |  | routes/AdminRoute.js |
| POST | /admin/create-invoice | createInvoice |  | routes/AdminRoute.js |
| POST | /admin/send-invoice-to-customer | sendInvoiceToCustomer |  | routes/AdminRoute.js |
| POST | /admin/mark-invoice-as-sent | markInvoiceAsSent |  | routes/AdminRoute.js |
| GET | /admin/data-for-invoice-details/:invoiceId | getDetailsForInvoiceDetailsPage |  | routes/AdminRoute.js |
| GET | /admin/fetch-filtered-orders | fetchFilteredOrders |  | routes/AdminRoute.js |
| PUT | /admin/invoice-mark-paid | markInvoiceAsPaid |  | routes/AdminRoute.js |
| POST | /admin/mail/invoice-delivery-update | sendInvoiceDeliveryEmail |  | routes/AdminRoute.js |
| POST | /admin/mail/invoice-shipping-update | sendInvoiceShippingEmail |  | routes/AdminRoute.js |
| GET | /admin/get-orders-for-ref-id-search/:id | fetchOrdersForRefIdSearch |  | routes/AdminRoute.js |
| POST | /admin/fetch-attach-sales-orders | fetchAttachSalesOrders |  | routes/AdminRoute.js |
| GET | /invoice/download-cert-of-conformance-invoice/:id | handleDownloadCocForInvoice |  | routes/common/commonInvoiceRoutes.js |

## checkout (MAKE (ERP)) - backend logic

- `addDeliveryComment` (controllers/admin/index.js)
- `addExpense` (controllers/admin/salesOrderExpenseController.js): Add Expense
- `addMilestone` (controllers/admin/salesOrderController.js): Add Milestone
- `applyCommonFilters` (controllers/user/index.js)
- `buildOrdersForExport` (controllers/admin/exportController.js)
- `callBackToSaveEmailTrackingInfo` (controllers/commanController.js)
- `callBackToSaveEmailTrackingInfo` (controllers/user/index.js)
- `changeBillingAddressForSo` (controllers/admin/index.js)
- `changeSalesOrderAdminOwner` (controllers/admin/index.js)
- `changeShippingAddressForSO` (controllers/admin/index.js)
- `checkOut` (controllers/afterlogin/index.js)
- `createInvoice` (controllers/admin/index.js)
- `createdSOPrioriyReport` (cron/soPriorityReportScheduler.js)
- `downloadDeliveryDocketInvoice` (controllers/common/commonInvoiceController.js)
- `downloadPackagingSlipSalesOrder` (controllers/common/commonInvoiceController.js)
- `ensurePeriod` (controllers/admin/index.js)
- `fetchAttachSalesOrders` (controllers/admin/index.js)
- `fetchDashboardDataForMake` (controllers/admin/index.js): =============================================================== Update api calls after implemeting checkIfAdmin middleware ===============================================================
- `fetchFilteredOrders` (controllers/admin/index.js)
- `fetchOrdersForRefIdSearch` (controllers/admin/index.js)
- `getDetailsForInvoiceDetailsPage` (controllers/admin/index.js)
- `getGpAnalysisData` (controllers/admin/salesOrderExpenseController.js): Get GP Analysis Data for Spend Dashboard
- `getPeriodKey` (controllers/admin/index.js)
- `getSalesOrdersForAllQuotation` (controllers/admin/index.js)
- `getYtdConversionData` (controllers/admin/index.js)
- `getYtdSpendData` (controllers/admin/index.js): Intermediate exports removed and consolidated at the end of the file.
- `handleChangeCEDD` (controllers/admin/index.js)
- `handleDownloadCocForInvoice` (controllers/common/commonInvoiceController.js)
- `handleDownloadUsersData` (controllers/admin/index.js)
- `handleOrderAdminComment` (controllers/admin/index.js)
