# AutomatedProcessLinesUI screen (MAKE (ERP))

User interface file `routes/CreateInstantQuotation/CreateQuoteComponents/AutomatedProcessLinesUI/AutomatedProcessLinesUI.jsx` in the MAKE (ERP) application.
Shown inside: CenterSection.
Works with data: quotes.

## AutomatedProcessLinesUI screen (MAKE (ERP)) - buttons and actions

- **No** (handler `setIsOpenDeleteFileModal`): changes what is shown on the screen (isOpenDeleteFileModal)
- **Yes** (handler `props.onDelete`)
- **Delete Snapshot** (handler `handleDeleteSnapshot`): asks first: "Delete Snapshot?"; calls POST /api/v2/common/quotation/delete-part-snapshot -> backend `deletePartSnapShotData` (routes/common/commonQuotationRoutes.js): saves changes to quotes; shows: "Unable to delete snapshot at the moment."
- **Three DFile Downloading** (handler `handleThreeDFileDownloading`): calls GET /api/v2/s3/get-presigned-url -> backend `getPresignedUrl` (routes/s3Routes.js)
- **Delete2 DFiles** (handler `handleDelete2DFiles`): asks first: "Delete Technical Drawing File"; calls POST /comman/delete-twoD-file -> backend `deleteTwoDfile` (routes/commonRoute.js); shows: "File deleted successfully"; "Failed to delete file. Please try again."
- **Delete** (handler `setIsOpenDeleteFileModal`): opens AntModal

## AutomatedProcessLinesUI screen (MAKE (ERP)) - other labels

Default select example

## AutomatedProcessLinesUI screen (MAKE (ERP)) - data loaded

- GET /:param
- GET /api/v2/s3/get-presigned-url
