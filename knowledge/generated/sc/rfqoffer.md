# rfqOffer (SC (Supply Chain))

Data entity `rfqOffer` in the SC (Supply Chain) application. Defined in `model/RfqOfferModel.js`. 22 fields.

Summary: Supported actions: ReturnSubmitQuotations; buildRFQsForExport; callBackToSaveEmailTrackingInfo; cancelRFQ; cancelRFQForQuotation; cancelRFQStatus; changeRFQAdminOwner; changeRfqStatus. type can be offer, rfq, null.

## rfqOffer (SC (Supply Chain)) - fields

| Field | Shown in the UI as | Type | Meaning | Notes |
| --- | --- | --- | --- | --- |
| quotationId |  | String |  | required |
| quotationRefId |  | String |  | required |
| certifications |  | array |  |  |
| selectedProcess |  | Number |  | required |
| rfqOfferStatus |  | String |  |  |
| projectName |  | String |  | required |
| poCreationDate |  | Date |  |  |
| hsn_sac_type |  | String |  | one of: HSN, SAC, null |
| adminComments |  | array |  | links to User |
| type |  | String |  | one of: offer, rfq, null |
| rfqOfferEmailRecord |  | array |  |  |
| leadTime1 |  | Number |  |  |
| leadTime2 |  | Number |  |  |
| leadTime3 |  | Number |  |  |
| totalAmount1 |  | Number |  |  |
| totalAmount2 |  | Number |  |  |
| totalAmount3 |  | Number |  |  |
| partsData |  | array |  | links to threeDTechnology |
| adminOwnerId |  | String |  |  |
| Import3D |  | Boolean |  |  |
| Import2D |  | Boolean |  |  |
| currencyChangeRecord |  | array |  |  |

## rfqOffer (SC (Supply Chain)) - status changes

- `ReturnSubmitQuotations` sets status to Under Review
- `cancelRFQ` sets status to Cancelled
- `cancelRFQForQuotation` sets status to Cancelled
- `changeRfqStatus` sets status to Pending for Quotation
- `createPurchaseOfferOrder` sets status to Active Order / Completed / Not Available
- `createPurchaseOrder` sets status to Active Order / Draft / Unapproved / Not Available
- `createPurchaseOrderOffer` sets status to Draft / Active Order / Not Available
- `createSupplierRFQ` sets status to Pending for Quotation / Offer Pending Acceptance
- `declinePurchaseOfferOrder` sets status to Decline Offer
- `handleDeleteDraftOrder` sets status to Offer Pending Acceptance
- `handlePOCancel` sets status to Cancelled / Unapproved / Offer Pending Acceptance / Not Available / Pending for Quotation
- `submitRFQ` sets status to Under Review
- `updateRFQ` sets status to Under Review

## rfqOffer (SC (Supply Chain)) - statuses and allowed values

- hsn_sac_type: HSN, SAC, null
- type: offer, rfq, null

## rfqOffer (SC (Supply Chain)) - related entities

Referenced by: supplierRfqOffer

## rfqOffer (SC (Supply Chain)) - API endpoints

| Method | Path | Handler | Permission | File |
| --- | --- | --- | --- | --- |
| POST | /admin/create-rfq | createRFQ |  | routes/AdminRoute.js |
| POST | /admin/create-purchase-order | createPurchaseOrder |  | routes/AdminRoute.js |
| GET | /admin/fetch-rfq-by-id/:id | fetchRFQById |  | routes/AdminRoute.js |
| GET | /admin/fetch-rfq-by-quote-id/:id | fetchRFQForQuotation |  | routes/AdminRoute.js |
| GET | /admin/fetch-offer-by-quote-id/:id | fetchOfferForQuotation |  | routes/AdminRoute.js |
| PUT | /admin/update-rfq | updateRFQ |  | routes/AdminRoute.js |
| PUT | /admin/update-rfq-parts-data | updateRFQPartsData |  | routes/AdminRoute.js |
| PUT | /admin/update-offer-parts-data | updateOfferPartsData |  | routes/AdminRoute.js |
| GET | /admin/send-rfq-to-supplier/:id | sendRFQToSupplier |  | routes/AdminRoute.js |
| GET | /admin/send-offer-to-supplier/:id | sendOfferToSupplier |  | routes/AdminRoute.js |
| DELETE | /admin/delete-rfq/:refId | deleteRFQ |  | routes/AdminRoute.js |
| GET | /admin/check-offer-by-quote/:id | checkOfferWithQuoteId |  | routes/AdminRoute.js |
| PUT | /admin/cancel-purchase-order | handlePOCancel |  | routes/AdminRoute.js |
| PUT | /admin/cancel-rfq-for-quotation | cancelRFQForQuotation |  | routes/AdminRoute.js |
| POST | /admin/create-supplier-rfq | createSupplierRFQ |  | routes/AdminRoute.js |
| POST | /admin/update-rfq-admin-comment | updateRFQAdminComment |  | routes/AdminRoute.js |
| DELETE | /admin/cancel-rfq/:rfqOfferId | cancelRFQ |  | routes/AdminRoute.js |
| PATCH | /admin/cancel-rfq-status/:rfqOfferId | cancelRFQStatus |  | routes/AdminRoute.js |
| PUT | /admin/activate-rfq/:rfqOfferId | changeRfqStatus |  | routes/AdminRoute.js |
| POST | /admin/change-rfq-admin-owner | changeRFQAdminOwner |  | routes/AdminRoute.js |
| POST | /admin/upload-file-to-rfq | uploadFileToRFQ |  | routes/AdminRoute.js |
| POST | /admin/delete-file-to-rfq | deleteFileFromRFQ |  | routes/AdminRoute.js |
| POST | /admin/delete-draft-po | handleDeleteDraftOrder |  | routes/AdminRoute.js |
| GET | /admin/get-dashboard-data-supplier | fetchDashboardDataForSupplier |  | routes/AdminRoute.js |
| GET | /admin/fetch-filtered-rfqs | fetchFilteredRFQs |  | routes/AdminRoute.js |
| GET | /admin/get-rfq-for-project-name-search/:projectName | fetchRfqForProjectNameSearch |  | routes/AdminRoute.js |
| POST | /admin/update-project-name-rfq-offer | updateProjectNameRFQOffer |  | routes/AdminRoute.js |
| POST | /admin/update-part-snapshot | uploadPartSnapShot |  | routes/AdminRoute.js |
| DELETE | /admin/delete-part-snapshot | deletePartSnapShotData |  | routes/AdminRoute.js |
| GET | /admin/get-other-offer-rfq-from-quoteId | getOtherOfferRfqFromQuoteId |  | routes/AdminRoute.js |
| GET | /admin/search | globalSearchBasedOnProjectName |  | routes/AdminRoute.js |
| POST | /common/download-batch-rfq-offer | downloadBatchFile |  | routes/CommonRoute.js |
| POST | /submit-rfq | submitRFQ |  | routes/UserRoute.js |
| POST | /create-purchase-offer-order | createPurchaseOfferOrder |  | routes/UserRoute.js |
| POST | /create-purchase-order-offer | createPurchaseOrderOffer |  | routes/UserRoute.js |
| POST | /decline-purchase-offer-order | declinePurchaseOfferOrder |  | routes/UserRoute.js |
| POST | /return-submit-quotations-offer | ReturnSubmitQuotations |  | routes/UserRoute.js |

## rfqOffer (SC (Supply Chain)) - backend logic

- `ReturnSubmitQuotations` (controllers/afterLogin/index.js)
- `buildRFQsForExport` (controllers/admin/exportController.js)
- `callBackToSaveEmailTrackingInfo` (controllers/admin/index.js)
- `cancelRFQ` (controllers/admin/index.js)
- `cancelRFQForQuotation` (controllers/admin/index.js)
- `cancelRFQStatus` (controllers/admin/index.js)
- `changeRFQAdminOwner` (controllers/admin/index.js)
- `changeRfqStatus` (controllers/admin/index.js)
- `checkOfferWithQuoteId` (controllers/admin/index.js)
- `createPurchaseOfferOrder` (controllers/afterLogin/index.js)
- `createPurchaseOrder` (controllers/admin/index.js)
- `createPurchaseOrderOffer` (controllers/afterLogin/index.js)
- `createRFQ` (controllers/admin/index.js)
- `createSupplierRFQ` (controllers/admin/index.js)
- `declinePurchaseOfferOrder` (controllers/afterLogin/index.js)
- `deleteFileFromRFQ` (controllers/admin/index.js)
- `deletePartSnapShotData` (controllers/admin/index.js)
- `deleteRFQ` (controllers/admin/index.js)
- `downloadBatchFile` (controllers/common/index.js)
- `fetchDashboardDataForSupplier` (controllers/admin/index.js)
- `fetchFilteredRFQs` (controllers/admin/index.js)
- `fetchOfferForQuotation` (controllers/admin/index.js)
- `fetchRFQById` (controllers/admin/index.js)
- `fetchRFQForQuotation` (controllers/admin/index.js)
- `fetchRfqForProjectNameSearch` (controllers/admin/index.js)
- `getOtherOfferRfqFromQuoteId` (controllers/admin/index.js)
- `globalSearchBasedOnProjectName` (controllers/admin/index.js)
- `handleDeleteDraftOrder` (controllers/admin/index.js)
- `handlePOCancel` (controllers/admin/index.js)
- `sendOfferToSupplier` (controllers/admin/index.js)
