# BatchDownloadButton screen (MAKE (ERP))

User interface file `components/BatchDownloadButton/BatchDownloadButton.jsx` in the MAKE (ERP) application.
Shown inside: AdminQuote, orderDetailsAdmin, OrderTable, QuoteTable, QuoteVersionPriceBox.
Works with data: quotes.

## BatchDownloadButton screen (MAKE (ERP)) - buttons and actions

- **Batch download all technical drawings** (handler `handleClick`): calls POST /api/v2/common/masters/download-batch-file -> backend `downloadBatchFile` (routes/common/commonMastersRoutes.js): can reject with: "Missing quoteId in request body"; "Quote not found"; "No downloadable files found"; shows: "Failed to download batch file"
