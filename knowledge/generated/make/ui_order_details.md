# order-details screen (MAKE (ERP))

User interface file `routes/OrderDetails/order-details.js` in the MAKE (ERP) application.
Shown inside: App.
Works with data: Invoice, checkout, issue, transactions.

## order-details screen (MAKE (ERP)) - buttons and actions

- **Download** (handler `originalname.endsWith`): calls GET /api/v2/s3/get-presigned-url -> backend `getPresignedUrl` (routes/s3Routes.js)
- **Download** (handler `handleDownloadCOC`): calls GET /download-cert-of-conformance-invoice/:param -> backend `handleDownloadCocForInvoice` (routes/common/commonInvoiceRoutes.js): reads Invoice, checkout; shows: "Something went wrong while downloading the pdf file."
- **Back** (handler `handleRaiseIssueBack`)
- **Raise Issue Next** (handler `handleRaiseIssueNext`): calls POST /submitRaiseIssue -> backend `submitRaiseIssue` (routes/UserRoute.js): saves changes to checkout, issue; shows: "Issue description is required."; "If there is no issue in any parts, kindly select the not a part issue option"
- **Team** (handler `handleTeamModal`): opens a dialog or panel (teamMemberModalShow)
- **Download Invoice** (handler `handleDownloadInvoice`): calls GET /comman/download-individual-invoice/:param -> backend `handleDownloadIndividualInvoice` (routes/commonRoute.js); shows: "Failed to download invoice!"
- **Issue Raised** (handler `AntModal.error`)
- **Raise an issue** (handler `handleRaiseIssueModal`): opens Modal
- **View Issues** (handler `setShowIssueDetailsModal`): opens Modal
- **Rating** (handler `handleRating`): calls PUT /order-rating -> backend `updateOrderRating` (routes/UserRoute.js): saves changes to checkout
- **Submit** (handler `handleFeedBackSubmit`): calls POST /submit-feed-back -> backend `submitFeedBack` (routes/UserRoute.js); shows: "Feedback submitted successfully"; "Something went wrong while submitting feedback"; "Failed to submit feedback"

## order-details screen (MAKE (ERP)) - data loaded

- GET /api/v2/s3/get-presigned-url
- GET /comman/getIssues
- GET /comman/fetch-order-byId/:param
- GET /comman/get-invoices-for-sales-order/:param
- GET /comman/getPurchaseOrderRelatedIssue
- GET /comman/download-individual-invoice/:param
- GET /download-cert-of-conformance-invoice/:param
- GET /comman/getQualityRelatedIssue
