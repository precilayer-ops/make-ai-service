# OfferEdit screen (SC (Supply Chain))

User interface file `routes/OfferDetails/OfferEdit.jsx` in the SC (Supply Chain) application.
Page route: `/offer-edit/:id`.
Shown inside: App.
Works with data: rfqOffer, supplierRfqOffer.

## OfferEdit screen (SC (Supply Chain)) - buttons and actions

- **Yes, Submit Quotation** (handler `setShowDeclineModal`): opens a dialog or panel (showReviewQuoteModal)
- **Decline Offer** (handler `handleDeclineWithoutQuotation`): calls POST /decline-purchase-offer-order -> backend `declinePurchaseOfferOrder` (routes/UserRoute.js): saves changes to rfqOffer; sets status to Decline Offer; shows: "Offer declined"; "Failed to decline offer."
- **Submit Quotation** (handler `handleSubmitQuote`): goes to page /my-orders, /my-orders; calls POST /return-submit-quotations-offer -> backend `ReturnSubmitQuotations` (routes/UserRoute.js): saves changes to rfqOffer, supplierRfqOffer; sets status to Under Review; shows: "Quotation is submitted successfully."; "An error occurred while submitting the quote."

## OfferEdit screen (SC (Supply Chain)) - data loaded

- GET /admin/get-eightx-address
- GET /s3/get-presigned-url
- GET /get-rfqs-by-rfq-ref-id/:param
