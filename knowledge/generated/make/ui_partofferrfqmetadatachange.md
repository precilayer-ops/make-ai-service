# PartOfferRfqMetaDataChange screen (MAKE (ERP))

User interface file `components/OfferRfqDetails/PartOfferRfqMetaDataChange.jsx` in the MAKE (ERP) application.
Works with data: quotes.

## PartOfferRfqMetaDataChange screen (MAKE (ERP)) - buttons and actions

- **Edit** (handler `handleOpenModal`)
- **Save** (handler `handleSave`): opens a dialog or panel (isApplyToAllPartConfirmationModalVisible); calls POST /api/v2/admin/quotation/update-meta-data-for-part -> backend `updateQuotationMetaDataForPart` (routes/admin/adminQuotationRoutes.js): saves changes to quotes; shows: "Part metadata updated successfully"; "Failed to save meta : "

## PartOfferRfqMetaDataChange screen (MAKE (ERP)) - other labels

Default select example
