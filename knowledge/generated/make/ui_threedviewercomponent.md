# ThreeDViewerComponent screen (MAKE (ERP))

User interface file `components/ViewerComponent/ThreeDViewerComponent.jsx` in the MAKE (ERP) application.
Shown inside: AdminQuote, OffersDetails, PurchaseOrderDetails, RFQDetails, orderDetailsAdmin.

## ThreeDViewerComponent screen (MAKE (ERP)) - buttons and actions

- **Viewer Click** (handler `handleViewerClick`): opens a dialog or panel (isViewerShow); calls GET /api/v2/s3/get-presigned-url -> backend `getPresignedUrl` (routes/s3Routes.js); shows: "Failed to fetch quotation"

## ThreeDViewerComponent screen (MAKE (ERP)) - other labels

Toggle between mm and inch

## ThreeDViewerComponent screen (MAKE (ERP)) - data loaded

- GET /api/v2/s3/get-presigned-url
