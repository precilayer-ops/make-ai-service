# PartMetadataChangeComponent screen (MAKE (ERP))

User interface file `components/PartMetadataChangeComponent/PartMetadataChangeComponent.jsx` in the MAKE (ERP) application.
Shown inside: AdminQuote, OffersDetails, RFQDetails, orderDetailsAdmin.
Works with data: quotes.

## PartMetadataChangeComponent screen (MAKE (ERP)) - buttons and actions

- **Edit** (handler `handleOpenModal`)
- **Save** (handler `handleSave`): opens AntdModal; calls POST /api/v2/admin/quotation/update-meta-data-for-part -> backend `updateQuotationMetaDataForPart` (routes/admin/adminQuotationRoutes.js): saves changes to quotes; shows: "Part metadata updated successfully"; "Failed to save meta : "
- **Apply to all parts** (handler `onApplyToAllPartsClick`): calls GET /token; calls POST /api/v2/admin/quotation/update-meta-data-for-part -> backend `updateQuotationMetaDataForPart` (routes/admin/adminQuotationRoutes.js): saves changes to quotes
- **Update current part** (handler `onUpdateCurrentClick`): asks first: "Apply for current part?"; calls POST /api/v2/admin/quotation/update-meta-data-for-part -> backend `updateQuotationMetaDataForPart` (routes/admin/adminQuotationRoutes.js): saves changes to quotes
- **Cancel** (handler `setIsApplyToAllPartConfirmationModalVisible`): changes what is shown on the screen (isApplyToAllPartConfirmationModalVisible)

## PartMetadataChangeComponent screen (MAKE (ERP)) - other labels

Default select example
