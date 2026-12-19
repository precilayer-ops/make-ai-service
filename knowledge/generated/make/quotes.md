# quotes (MAKE (ERP))

Data entity `quotes` in the MAKE (ERP) application. Defined in `models/new/QuoteModel.js`. 77 fields.

Summary: Supported actions: activateTargetCostForUser; callBackToSaveEmailTrackingInfo; changeLoggedInStatusOfQuotation; changeQuoteAdminOwner; changeSelectedShippingMethod; checkQuotationAccess; convertAmount; createInvoice. Shown in the UI by: QuoteSummarySection (inside CostCalculator); Quotes (inside App); ThreeDQuoteSummarySection (inside ThreeDCostCalculator); MyQuotes (inside App).

## quotes (MAKE (ERP)) - fields

| Field | Shown in the UI as | Type | Meaning | Notes |
| --- | --- | --- | --- | --- |
| userId |  | Types |  | links to User |
| RefId |  | String |  |  |
| selectedProcess |  | Number |  |  |
| myorders |  | Boolean |  |  |
| isCancelled |  | Boolean |  |  |
| isEmailSent |  | Boolean |  |  |
| isActive |  | Boolean |  |  |
| isSent |  | Boolean |  |  |
| price1 |  | Number |  |  |
| price2 |  | Number |  |  |
| price3 |  | Number |  |  |
| certificationTax1Label |  | String |  |  |
| certificationZohoTax1Id |  | String |  |  |
| certificationTax1 |  | Number |  |  |
| certificationTax2Label |  | String |  |  |
| certificationZohoTax2Id |  | String |  |  |
| certificationTax2 |  | Number |  |  |
| shippingTax1Label |  | String |  |  |
| shippingZohoTax1Id |  | String |  |  |
| shippingTax1 |  | Number |  |  |
| shippingTax2Label |  | String |  |  |
| shippingZohoTax2Id |  | String |  |  |
| shippingTax2 |  | Number |  |  |
| currencySnapshot |  | Number |  | required |
| currencyChangeRecord |  | array |  |  |
| selectedShipMethod |  | Number |  |  |
| sameForAllField |  | Boolean |  |  |
| leadTime1 |  | Number |  |  |
| leadTime2 |  | Number |  |  |
| leadTime3 |  | Number |  |  |
| isInvalidFiles |  | Boolean |  |  |
| version |  | Number |  |  |
| isRepeatOrderQuotation |  | Boolean |  |  |
| projectName |  | String |  |  |
| shippingCharge1 |  | Number |  |  |
| shippingCharge2 |  | Number |  |  |
| shippingCharge3 |  | Number |  |  |
| shippingDays1 |  | Number |  |  |
| shippingDays2 |  | Number |  |  |
| shippingDays3 |  | Number |  |  |
| paymentLink1 |  | String |  |  |
| paymentLink2 |  | String |  |  |
| paymentLink3 |  | String |  |  |
| paymentLinkId1 |  | String |  |  |
| paymentLinkId2 |  | String |  |  |
| paymentLinkId3 |  | String |  |  |
| orderCertificationsCost |  | Number |  |  |
| orderCheckTotalOrderWeightKgs |  | Boolean |  |  |
| orderCheckTotalCost |  | Boolean |  |  |
| orderCheckLineItemQty |  | Boolean |  |  |
| orderCheckShowCost |  | Boolean |  |  |
| orderWeightKg |  | Number |  |  |
| isTargetCostActivated |  | Boolean |  |  |
| userTargetCost |  | Number |  |  |
| isTargetCostUpdatedByAdmin |  | Boolean |  |  |
| certifications |  | array |  |  |
| quoteEmailRecord |  | array |  |  |
| isUpdatedByAdmin |  | Boolean |  |  |
| adminComments |  | array |  | links to User |
| quotationSentDate |  | Date |  |  |

## quotes (MAKE (ERP)) - status changes

- `callBackToSaveEmailTrackingInfo` sets status to succeed / refunded (only when status is succeeded)
- `createInvoice` sets status to draft
- `handleShippingCharge` sets status to succeeded / succeed / disabled

## quotes (MAKE (ERP)) - statuses and allowed values

- quotationOutcome: WON, HOLD, LOST
- hsn_sac_type: HSN, SAC

## quotes (MAKE (ERP)) - related entities

Referenced by: checkout, transactions

## quotes (MAKE (ERP)) - API endpoints

| Method | Path | Handler | Permission | File |
| --- | --- | --- | --- | --- |
| GET | /masters/search | globalSearchBasedOnProjectName |  | routes/admin/adminMastersRoutes.js |
| POST | /quotation/update-meta-data-for-part | updateQuotationMetaDataForPart |  | routes/admin/adminQuotationRoutes.js |
| POST | /export/quotes | exportQuotes |  | routes/admin/exportRoutes.js |
| POST | /admin/update/order/currency-rate | updateOrderCurrencySnapshot |  | routes/AdminRoute.js |
| POST | /admin/update/order/partsdata | updateOrderPartsData |  | routes/AdminRoute.js |
| POST | /admin/mail/delivery-update | updateDeliveryMail |  | routes/AdminRoute.js |
| POST | /admin/mail/shipped-update | updateShippedDateMail |  | routes/AdminRoute.js |
| POST | /admin/update-quote-comment | updateQuoteAdminComment |  | routes/AdminRoute.js |
| POST | /admin/change-quote-admin-owner | changeQuoteAdminOwner |  | routes/AdminRoute.js |
| POST | /admin/update-quotation-notes | updateQuotationNotesAndTnc |  | routes/AdminRoute.js |
| POST | /admin/update-quote-hsn-sac-type | updateQuoteHsnSacType |  | routes/AdminRoute.js |
| POST | /admin/update-quote-createdAt | updateQuoteCreatedAt |  | routes/AdminRoute.js |
| POST | /admin/handle-mark-as-send | handleMarkAsSend |  | routes/AdminRoute.js |
| POST | /admin/update-quote-admin | updateQuoteAdmin |  | routes/AdminRoute.js |
| POST | /admin/update-quotation-outcome | updateQuotationOutcome |  | routes/AdminRoute.js |
| PUT | /admin/update-parts-data | updatePartsData |  | routes/AdminRoute.js |
| DELETE | /admin/delete-files-quote | deleteFileQuoteAdmin |  | routes/AdminRoute.js |
| GET | /admin/fetch-filtered-quotes | fetchFilteredQuotes |  | routes/AdminRoute.js |
| GET | /admin/get-quotes-for-ref-id-search/:id | fetchQuotesForRefIdSearch |  | routes/AdminRoute.js |
| GET | /admin/get-dashboard-data-make | fetchDashboardDataForMake |  | routes/AdminRoute.js |
| GET | /admin/sales-conversion | getYtdConversionData |  | routes/AdminRoute.js |
| POST | /admin/create-invoice | createInvoice |  | routes/AdminRoute.js |
| POST | /admin/fetch-quotations-for-rfqs | fetchQuotationDataForRFQ |  | routes/AdminRoute.js |
| PUT | /admin/activate-target-cost-for-user/:id | activateTargetCostForUser |  | routes/AdminRoute.js |
| GET | /admin/ytd-quotes-mapping | getYtdQuotesMapping |  | routes/AdminRoute.js |
| GET | /admin/process-timing | getProcessTimingData |  | routes/AdminRoute.js |
| POST | /masters/download-batch-file | downloadBatchFile |  | routes/common/commonMastersRoutes.js |
| PUT | /quotation/update-shipping-method | changeSelectedShippingMethod |  | routes/common/commonQuotationRoutes.js |
| DELETE | /quotation/delete/:quoteId | deleteQuotationById |  | routes/common/commonQuotationRoutes.js |
| GET | /quotation/get-quote-parts-data/:id | getQuotationPartsDataById |  | routes/common/commonQuotationRoutes.js |
| POST | /quotation/update-version-quote/:quoteId | updateQuoteVerionName |  | routes/common/commonQuotationRoutes.js |
| POST | /quotation/upload-part-snapshot | uploadPartSnapShotData |  | routes/common/commonQuotationRoutes.js |
| POST | /quotation/delete-part-snapshot | deletePartSnapShotData |  | routes/common/commonQuotationRoutes.js |
| POST | /comman/updateQuoteShipMethod | updateQuoteShipMethod |  | routes/commonRoute.js |
| PUT | /quotation/change-logged-status/:id | changeLoggedInStatusOfQuotation |  | routes/user/userQuotationRouter.js |
| POST | /shareQuoteToEmails | shareQuoteToEmails |  | routes/UserRoute.js |
| GET | /fetch-quote-for-parameters | fetchQuotesForParameters |  | routes/UserRoute.js |
| POST | /set-logged-flag-in-quotes | setLoggedFlagInQuotes |  | routes/UserRoute.js |
| POST | /webhooks/zoho/invoice-updated | handleInvoiceUpdated |  | routes/webhooks.js |

## quotes (MAKE (ERP)) - backend logic

- `activateTargetCostForUser` (controllers/admin/index.js)
- `callBackToSaveEmailTrackingInfo` (controllers/admin/index.js)
- `callBackToSaveEmailTrackingInfo` (controllers/commanController.js)
- `callBackToSaveEmailTrackingInfo` (controllers/user/index.js)
- `changeLoggedInStatusOfQuotation` (controllers/user/userQuotationController.js)
- `changeQuoteAdminOwner` (controllers/admin/index.js)
- `changeSelectedShippingMethod` (controllers/common/commonQuotationController.js)
- `checkQuotationAccess` (Services/QuotationService.js)
- `convertAmount` (Services/ZohoBillSyncService.js)
- `createInvoice` (controllers/admin/index.js)
- `deleteFileQuoteAdmin` (controllers/admin/index.js)
- `deletePartSnapShotData` (controllers/common/commonQuotationController.js)
- `deleteQuotationById` (controllers/common/commonQuotationController.js)
- `downloadBatchFile` (controllers/common/commonMastersController.js)
- `ensurePeriod` (controllers/admin/index.js)
- `exportQuotes` (controllers/admin/exportController.js)
- `fetchDashboardDataForMake` (controllers/admin/index.js): =============================================================== Update api calls after implemeting checkIfAdmin middleware ===============================================================
- `fetchFilteredQuotes` (controllers/admin/index.js)
- `fetchQuotationDataForRFQ` (controllers/admin/index.js)
- `fetchQuotesForRefIdSearch` (controllers/admin/index.js)
- `generatePaymentLink` (Services/StripeService.js)
- `getProcessTimingData` (controllers/admin/index.js)
- `getQuotationDetails` (Services/QuotationService.js)
- `getQuotationPartsDataById` (controllers/common/commonQuotationController.js)
- `getYtdConversionData` (controllers/admin/index.js)
- `getYtdQuotesMapping` (controllers/admin/index.js)
- `globalSearchBasedOnProjectName` (controllers/admin/mastersController.js)
- `handleInvoiceUpdated` (controllers/webhooks/ZohoWebhookController.js): Handle Zoho Books invoice updated webhook This is triggered when an invoice is updated in Zoho Books (e.g., paid, sent, etc.)
- `handleMarkAsSend` (controllers/admin/index.js)
- `handleShippingCharge` (controllers/user/index.js)

## quotes (MAKE (ERP)) - screens and UI

- `Admin/CostCalculator/components/QuoteSummarySection.jsx` - shown inside: Admin/CostCalculator/CostCalculator.jsx
- `Admin/Orders/Quotes.js` - shown inside: App.js
- `Admin/ThreeDCostCalculator/components/ThreeDQuoteSummarySection.jsx` - shown inside: Admin/ThreeDCostCalculator/ThreeDCostCalculator.jsx
- `routes/MyQuotes/MyQuotes.js` - shown inside: App.js
