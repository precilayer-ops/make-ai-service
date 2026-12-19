# EmailRecordModal screen (MAKE (ERP))

User interface file `components/EmailRecord/EmailRecordModal.jsx` in the MAKE (ERP) application.
Shown inside: AdminQuote, OffersDetails, PurchaseOrderDetails, RFQDetails, orderDetailsAdmin.

## EmailRecordModal screen (MAKE (ERP)) - buttons and actions

- **Download file** (handler `originalname.endsWith`): calls GET /api/v2/s3/get-presigned-url -> backend `getPresignedUrl` (routes/s3Routes.js)
- **Close** (handler `handleClose`)

## EmailRecordModal screen (MAKE (ERP)) - data loaded

- GET /api/v2/s3/get-presigned-url
