# ThreeDViewerComponent screen (SC (Supply Chain))

User interface file `component/ThreeDViewerComponent/ThreeDViewerComponent.jsx` in the SC (Supply Chain) application.
Shown inside: BillDisplayModal, OfferDetails, OfferEdit, OrderDetails, RFQDetails.

## ThreeDViewerComponent screen (SC (Supply Chain)) - buttons and actions

- **Viewer Click** (handler `handleViewerClick`): opens a dialog or panel (isViewerShow); calls GET /s3/get-presigned-url -> backend `getPresignedUrl` (routes/s3Routes.js); shows: "Failed to fetch quotation"

## ThreeDViewerComponent screen (SC (Supply Chain)) - other labels

Toggle between mm and inch

## ThreeDViewerComponent screen (SC (Supply Chain)) - data loaded

- GET /s3/get-presigned-url
