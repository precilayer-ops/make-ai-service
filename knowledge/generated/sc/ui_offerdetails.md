# OfferDetails screen (SC (Supply Chain))

User interface file `routes/OfferDetails/OfferDetails.jsx` in the SC (Supply Chain) application.
Page route: `/offer-details/:id`.
Shown inside: App.
Works with data: purchaseOrder, rfqOffer, supplierRfqOffer.

## OfferDetails screen (SC (Supply Chain)) - buttons and actions

- **Yes, Submit Quotation** (handler `navigate`): goes to page /offer-edit/:param
- **Decline Offer** (handler `handleDeclineWithoutQuotation`): goes to page /my-orders; calls POST /decline-purchase-offer-order -> backend `declinePurchaseOfferOrder` (routes/UserRoute.js): saves changes to rfqOffer; sets status to Decline Offer; shows: "Offer declined "; "Failed to decline offer."
- **Edit** (handler `setShowEditQuoteModal`): opens a dialog or panel (showEditQuoteModal)
- **Submit Quotation** (handler `handleSubmitQuote`): goes to page /my-orders, /my-orders; calls POST /return-submit-quotations-offer -> backend `ReturnSubmitQuotations` (routes/UserRoute.js): saves changes to rfqOffer, supplierRfqOffer; sets status to Under Review; shows: "An error occurred while submitting the quote."
- **Batch download all technical drawings** (handler `handleBatchDownloadClick`): calls POST /common/download-batch-rfq-offer -> backend `downloadBatchFile` (routes/CommonRoute.js): can reject with: "No downloadable files found"; shows: "Failed to download batch file at the moment"
- **Submit Quotation** (handler `validateRFQData`): opens Modal; shows: "Item price and delivery date are required field."
- **Accept Offer** (handler `handleAccepted`): asks first: "Accept Offer"; calls POST /create-purchase-order-offer -> backend `createPurchaseOrderOffer` (routes/UserRoute.js): saves changes to purchaseOrder, rfqOffer, supplierRfqOffer; sets status to Draft / Active Order / Not Available; can reject with: "RFQ Offer not found"
- **Accepted** (handler `handleAccepted`): asks first: "Accept Offer"; calls POST /create-purchase-order-offer -> backend `createPurchaseOrderOffer` (routes/UserRoute.js): saves changes to purchaseOrder, rfqOffer, supplierRfqOffer; sets status to Draft / Active Order / Not Available; can reject with: "RFQ Offer not found"
- **Decline Offer** (handler `setShowDeclineModal`): opens Modal

## OfferDetails screen (SC (Supply Chain)) - data loaded

- GET /admin/get-3dtechnology
- GET /get-rfqs-by-rfq-id/:param
- GET /s3/get-presigned-url
- GET /api/v2/common/masters/materials-list
