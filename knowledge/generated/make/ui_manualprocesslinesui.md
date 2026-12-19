# ManualProcessLinesUI screen (MAKE (ERP))

User interface file `routes/CreateInstantQuotation/CreateQuoteComponents/ManualProcessLinesUI/ManualProcessLinesUI.jsx` in the MAKE (ERP) application.
Shown inside: CenterSection.
Works with data: quotes.

## ManualProcessLinesUI screen (MAKE (ERP)) - buttons and actions

- **Upload Snapshot**
- **Delete Snapshot** (handler `handleDeleteSnapshot`): asks first: "Delete Snapshot?"; calls POST /api/v2/common/quotation/delete-part-snapshot -> backend `deletePartSnapShotData` (routes/common/commonQuotationRoutes.js): saves changes to quotes; shows: "Snapshot deleted successfully!"; "Failed to delete snapshot."; "An error occurred while deleting the snapshot."
- **Delete2 DFiles** (handler `handleDelete2DFiles`): asks first: "Delete Technical Drawing File"; calls POST /comman/delete-twoD-file -> backend `deleteTwoDfile` (routes/commonRoute.js); shows: "Failed to delete file. Please try again."; "File deleted successfully"
- **Delete** (handler `props.onDelete`)
- **Download** (handler `onDownload`)

## ManualProcessLinesUI screen (MAKE (ERP)) - other labels

Download

## ManualProcessLinesUI screen (MAKE (ERP)) - data loaded

- GET /api/v2/s3/get-presigned-url
