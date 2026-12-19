# RFQDetails screen (SC (Supply Chain))

User interface file `routes/RFQDetails/RFQDetails.jsx` in the SC (Supply Chain) application.
Page route: `/rfq-details/:id`.
Shown inside: App.
Works with data: rfqOffer, supplierRfqOffer.

## RFQDetails screen (SC (Supply Chain)) - buttons and actions

- **Decline** (handler `handleDeclineRFQClick`): asks first: "Decline Quotation"; goes to page /my-orders; calls POST /decline-rfq -> backend `handleDeclineRFQ` (routes/UserRoute.js): saves changes to supplierRfqOffer; sets status to Declined
- **Close** (handler `setShowDeclineModal`): changes what is shown on the screen (showDeclineModal)
- **Edit** (handler `setShowReviewQuoteModal`): changes what is shown on the screen (showReviewQuoteModal)
- **Submit Quote** (handler `handleSubmitQuote`): opens Modal; goes to page /my-orders, /my-orders; calls POST /submit-rfq -> backend `submitRFQ` (routes/UserRoute.js): saves changes to rfqOffer, supplierRfqOffer; sets status to Under Review; shows: "Item price and delivery date are required field."
- **Batch download all technical drawings** (handler `handleBatchDownloadClick`): calls POST /common/download-batch-rfq-offer -> backend `downloadBatchFile` (routes/CommonRoute.js): can reject with: "No downloadable files found"; shows: "Failed to download batch file at the moment"

## RFQDetails screen (SC (Supply Chain)) - data loaded

- GET /admin/get-3dtechnology
- GET /get-rfqs-by-rfq-id/:param
- GET /s3/get-presigned-url
- GET /api/v2/common/masters/materials-list
