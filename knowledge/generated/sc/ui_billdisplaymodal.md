# BillDisplayModal screen (SC (Supply Chain))

User interface file `component/BillDisplayModal.jsx` in the SC (Supply Chain) application.
Shown inside: OrderDetails.
Works with data: Bill.

## BillDisplayModal screen (SC (Supply Chain)) - buttons and actions

- **Delete** (handler `handleQualityDocumentDelete`): calls POST /upload-quality-document-by-supplier -> backend `updateQualityDocsFromSupplier` (routes/UserRoute.js): saves changes to Bill; shows: "Quality documents deleted successfully"
- **Update** (handler `handleBillUpdateClick`): calls PUT /common/bill/ship-data -> backend `updateBillShipData` (routes/CommonRoute.js): saves changes to Bill
- **Close** (handler `handleClose`)

## BillDisplayModal screen (SC (Supply Chain)) - fields and columns

- Invoice Number: = `billNumber`
- Shipping Date: = `billShippingDate`
- Shipping Carrier: = `billShippingCarrier`
- Tracking Number: = `billTrackingNumber`
- Invoice Document: = `billDocument`
- Remittance Date: = `remittanceDate`
- Consignment Photos: = `billDate`
- Quality Documents: = `dueDate`

## BillDisplayModal screen (SC (Supply Chain)) - data loaded

- GET /s3/get-presigned-url
