# supplierRfqOffer (SC (Supply Chain))

Data entity `supplierRfqOffer` in the SC (Supply Chain) application. Defined in `model/SupplierRfqOfferModel.js`. 23 fields.

Summary: Supported actions: ReturnSubmitQuotations; buildRFQsForExport; cancelRFQ; cancelRFQForQuotation; cancelRFQStatus; changeRfqStatus; checkOfferWithQuoteId; createPurchaseOfferOrder. type can be offer, rfq, null.

## supplierRfqOffer (SC (Supply Chain)) - fields

| Field | Shown in the UI as | Type | Meaning | Notes |
| --- | --- | --- | --- | --- |
| supplierId |  | Types |  | links to SupplierCompany |
| rfqOfferId |  | Types |  | links to rfqOffer |
| type |  | String |  | one of: offer, rfq, null |
| selectedOfferMethod |  | Number |  |  |
| supplierRFQRefId |  | String |  | required |
| isSelected |  | Boolean |  |  |
| isReceived |  | Boolean |  |  |
| isOfferDeclined |  | Boolean |  |  |
| receivedDate |  | Date |  |  |
| price |  | Number |  |  |
| offerPrice |  | Number |  |  |
| leadTime |  | Number |  | required |
| status |  | String |  |  |
| isDeclined |  | Boolean |  |  |
| declineReason |  | String |  |  |
| declineDescription |  | String |  |  |
| quoteSubmitDate |  | Date |  |  |
| poCreationDate |  | Date |  |  |
| hsn_sac_type |  | String |  | one of: HSN, SAC, null |
| currencySnapshot |  | Number |  | required |
| rfqOfferDocument |  | String |  |  |
| partsData |  | array |  | links to threeDTechnology |
| currencyChangeRecord |  | array |  |  |

## supplierRfqOffer (SC (Supply Chain)) - status changes

- `ReturnSubmitQuotations` sets status to Under Review
- `cancelRFQForQuotation` sets status to Cancelled
- `changeRfqStatus` sets status to Pending for Quotation
- `createPurchaseOfferOrder` sets status to Active Order / Completed / Not Available
- `createPurchaseOrder` sets status to Active Order / Draft / Unapproved / Not Available
- `createPurchaseOrderOffer` sets status to Draft / Active Order / Not Available
- `createSupplierRFQ` sets status to Pending for Quotation / Offer Pending Acceptance
- `getOrderForSupplierNew` sets status to Closed (only when status is Unapproved / Closed / active / billed)
- `handleDeclineRFQ` sets status to Declined
- `handleDeleteDraftOrder` sets status to Offer Pending Acceptance
- `handlePOCancel` sets status to Cancelled / Unapproved / Offer Pending Acceptance / Not Available / Pending for Quotation
- `submitRFQ` sets status to Under Review
- `updateRFQ` sets status to Under Review

## supplierRfqOffer (SC (Supply Chain)) - statuses and allowed values

- type: offer, rfq, null
- hsn_sac_type: HSN, SAC, null

## supplierRfqOffer (SC (Supply Chain)) - related entities

Referenced by: purchaseOrder

## supplierRfqOffer (SC (Supply Chain)) - API endpoints

| Method | Path | Handler | Permission | File |
| --- | --- | --- | --- | --- |
| POST | /admin/create-purchase-order | createPurchaseOrder |  | routes/AdminRoute.js |
| GET | /admin/fetch-rfq-by-id/:id | fetchRFQById |  | routes/AdminRoute.js |
| PUT | /admin/update-rfq | updateRFQ |  | routes/AdminRoute.js |
| PATCH | /admin/update-supplier-rfq-line-items | updateSupplierRFQLineItems |  | routes/AdminRoute.js |
| PUT | /admin/update-offer | updateOffer |  | routes/AdminRoute.js |
| PUT | /admin/update-rfq-parts-data | updateRFQPartsData |  | routes/AdminRoute.js |
| PUT | /admin/update-offer-parts-data | updateOfferPartsData |  | routes/AdminRoute.js |
| GET | /admin/send-rfq-to-supplier/:id | sendRFQToSupplier |  | routes/AdminRoute.js |
| GET | /admin/send-offer-to-supplier/:id | sendOfferToSupplier |  | routes/AdminRoute.js |
| DELETE | /admin/delete-rfq/:refId | deleteRFQ |  | routes/AdminRoute.js |
| GET | /admin/check-offer-by-quote/:id | checkOfferWithQuoteId |  | routes/AdminRoute.js |
| POST | /admin/update-order-partsdata | updateOrderPartsDataForPO |  | routes/AdminRoute.js |
| PUT | /admin/cancel-purchase-order | handlePOCancel |  | routes/AdminRoute.js |
| PUT | /admin/cancel-rfq-for-quotation | cancelRFQForQuotation |  | routes/AdminRoute.js |
| POST | /admin/create-supplier-rfq | createSupplierRFQ |  | routes/AdminRoute.js |
| GET | /admin/get-supplier-rfq-for-rfq-id/:id | getSupplierRFQsForRFQ |  | routes/AdminRoute.js |
| POST | /admin/update-po-rate | updatePoRate |  | routes/AdminRoute.js |
| POST | /admin/update-rfq-rate | updateRfqRate |  | routes/AdminRoute.js |
| DELETE | /admin/cancel-rfq/:rfqOfferId | cancelRFQ |  | routes/AdminRoute.js |
| PATCH | /admin/cancel-rfq-status/:rfqOfferId | cancelRFQStatus |  | routes/AdminRoute.js |
| PUT | /admin/activate-rfq/:rfqOfferId | changeRfqStatus |  | routes/AdminRoute.js |
| POST | /admin/upload-file-to-rfq | uploadFileToRFQ |  | routes/AdminRoute.js |
| POST | /admin/delete-file-to-rfq | deleteFileFromRFQ |  | routes/AdminRoute.js |
| POST | /admin/delete-draft-po | handleDeleteDraftOrder |  | routes/AdminRoute.js |
| POST | /admin/upload-rfq-document-by-admin | uploadRFQDocumentByAdmin |  | routes/AdminRoute.js |
| GET | /admin/mark-rfq-as-sent/:id | markRFQAsSent |  | routes/AdminRoute.js |
| GET | /admin/get-dashboard-data-supplier | fetchDashboardDataForSupplier |  | routes/AdminRoute.js |
| GET | /admin/fetch-filtered-rfqs | fetchFilteredRFQs |  | routes/AdminRoute.js |
| GET | /admin/get-other-offer-rfq-from-quoteId | getOtherOfferRfqFromQuoteId |  | routes/AdminRoute.js |
| GET | /common/download-rfq/:id | downloadRfq |  | routes/CommonRoute.js |
| POST | /common/download-batch-rfq-offer | downloadBatchFile |  | routes/CommonRoute.js |
| GET | /get-rfqs-for-supplier/:supplierId | getRFQsForSupplier |  | routes/UserRoute.js |
| GET | /get-rfqs-by-rfq-ref-id/:id | getRFQByRFQRefId |  | routes/UserRoute.js |
| GET | /get-rfqs-by-rfq-id/:id | getRFQByRFQId |  | routes/UserRoute.js |
| POST | /decline-rfq | handleDeclineRFQ |  | routes/UserRoute.js |
| POST | /submit-rfq | submitRFQ |  | routes/UserRoute.js |
| POST | /upload-rfq-document | uploadRFQDocument |  | routes/UserRoute.js |
| DELETE | /delete-rfq-document/:rfqOfferId | deleteRFQDocument |  | routes/UserRoute.js |
| POST | /create-purchase-offer-order | createPurchaseOfferOrder |  | routes/UserRoute.js |
| POST | /create-purchase-order-offer | createPurchaseOrderOffer |  | routes/UserRoute.js |

## supplierRfqOffer (SC (Supply Chain)) - backend logic

- `ReturnSubmitQuotations` (controllers/afterLogin/index.js)
- `buildRFQsForExport` (controllers/admin/exportController.js)
- `cancelRFQ` (controllers/admin/index.js)
- `cancelRFQForQuotation` (controllers/admin/index.js)
- `cancelRFQStatus` (controllers/admin/index.js)
- `changeRfqStatus` (controllers/admin/index.js)
- `checkOfferWithQuoteId` (controllers/admin/index.js)
- `createPurchaseOfferOrder` (controllers/afterLogin/index.js)
- `createPurchaseOrder` (controllers/admin/index.js)
- `createPurchaseOrderOffer` (controllers/afterLogin/index.js)
- `createSupplierRFQ` (controllers/admin/index.js)
- `declinePurchaseOfferOrder` (controllers/afterLogin/index.js)
- `deleteFileFromRFQ` (controllers/admin/index.js)
- `deleteRFQ` (controllers/admin/index.js)
- `deleteRFQDocument` (controllers/afterLogin/index.js)
- `downloadBatchFile` (controllers/common/index.js)
- `downloadRfq` (controllers/common/index.js)
- `fetchDashboardDataForSupplier` (controllers/admin/index.js)
- `fetchFilteredRFQs` (controllers/admin/index.js)
- `fetchRFQById` (controllers/admin/index.js)
- `getOrderForSupplierNew` (controllers/afterLogin/index.js)
- `getOtherOfferRfqFromQuoteId` (controllers/admin/index.js)
- `getRFQByRFQId` (controllers/afterLogin/index.js)
- `getRFQByRFQRefId` (controllers/afterLogin/index.js)
- `getRFQsForSupplier` (controllers/afterLogin/index.js)
- `getSupplierRFQsForRFQ` (controllers/admin/index.js)
- `handleDeclineRFQ` (controllers/afterLogin/index.js)
- `handleDeleteDraftOrder` (controllers/admin/index.js)
- `handlePOCancel` (controllers/admin/index.js)
- `markRFQAsSent` (controllers/admin/index.js)
