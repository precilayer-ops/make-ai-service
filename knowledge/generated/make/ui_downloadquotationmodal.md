# DownloadQuotationModal screen (MAKE (ERP))

User interface file `components/DownloadQuotationComponent/DownloadQuotationModal.jsx` in the MAKE (ERP) application.
Shown inside: MyQuoteTable, QuoteVersionPriceBox, CreateInstantQuotation, CreateInstantQuotationIFrame, RightSection.
Works with data: billingAddress.

## DownloadQuotationModal screen (MAKE (ERP)) - buttons and actions

- **Edit** (handler `editHandler`): opens a dialog or panel (showAddressModal)
- **Delete** (handler `deleteData`): asks first: "Confirmation"; opens Modal; calls DELETE /comman/handle-admin-delete-address-for-user/:param -> backend `handleCommonDeleteAddressForUser` (routes/commonRoute.js); shows: "Delete data"
- **Edit** (handler `handleEditBillingAddress`): opens a dialog or panel (genericAddressModal)
- **Delete** (handler `deleteBilllingAddress`): calls DELETE /api/v2/common/masters/delete-billing-address/:param -> backend `deleteBillingAddressById` (routes/common/commonMastersRoutes.js): deletes billingAddress; shows: "Billing address added successfully"
- **Download Quotation** (handler `handleDownload`): calls POST /api/v2/common/quotation/download-quotation-pdf -> backend `downloadQuotationPdf` (routes/common/commonQuotationRoutes.js): can reject with: "Invalid request parameters"; shows: "Please select a valid shipping address to download quotation."; "Please select a valid billing address to download quotation."; "Please select a valid shipping price to download quotation."
- **Close** (handler `setShow`): changes what is shown on the screen (show)

## DownloadQuotationModal screen (MAKE (ERP)) - data loaded

- GET /getAllAddress
- GET /api/v2/common/masters/get-billing-address-by-id/:param
- GET /api/v2/common/masters/get-billing-address-by-userid/:param
- GET /get-company-info/:param
