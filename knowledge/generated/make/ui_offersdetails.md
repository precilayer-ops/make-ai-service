# OffersDetails screen (MAKE (ERP))

User interface file `Admin/Orders/OffersDetails.js` in the MAKE (ERP) application.
Shown inside: App.

## OffersDetails screen (MAKE (ERP)) - buttons and actions

- **Update Offer** (handler `handleUpdateOfferClick`): calls PUT /admin/update-offer; shows: "Unable to update offer at the moment"
- **Close** (handler `setShowOfferEditModal`): changes what is shown on the screen (showOfferEditModal)
- **Set Unit Price** (handler `handleSetPrice`)
- **Close** (handler `handleMarginModalClose`)
- **Add Manually** (handler `handleAddManualClick`)
- **Add from Quote** (handler `handleAddFromQuoteClick`): opens Modal
- **Add** (handler `handleAddItemFromQuoteList`)
- **Close** (handler `handleQuoteListModalClick`)
- **Close** (handler `handleDeclineModalClose`)
- **Set Offer Price** (handler `handleSetMargin`): shows: "Please select a valid cost !"; "Margin cannot be negative!"
- **Delete** (handler `handleDeleteSnapshot`): asks first: "Delete Snapshot?"; calls DELETE /admin/delete-part-snapshot; shows: "Unable to upload snapshot at the moment."
- **Del** (handler `handleDeleteRow`): shows: "Po already created"; "At least one line item is required"
- **Clone** (handler `handleClone`)
- **Update offer data** (handler `handleUpdateRFQPartData`): asks first: "Change Offer Status"; calls PUT /admin/activate-rfq/:param; calls PUT /admin/update-offer-parts-data; calls GET /companies; shows: "Quantity should not be zero."; "Unable to change offer status"; "Part name for all line items is a mandatory field."
- **Batch download all technical drawings** (handler `handleBatchClick`): calls POST /common/download-batch-rfq-offer; shows: "Failed to download batch file at the moment"
- **Batch Click** (handler `handleBatchClick`): calls POST /common/download-batch-rfq-offer; shows: "Failed to download batch file at the moment"
- **Go to quotation** (handler `navigate`): goes to page /admin/admin-quote/:param
- **Show email records** (handler `setShowEmailRecords`): opens EmailRecordModal
- **Go to PO** (handler `navigate`): goes to page /admin/purchase-order-details/:param
- **Delete offer** (handler `handleCancelRFQ`): asks first: "Delete Offer and Supplier RFQs"; goes to page /admin/admin-quote/:param; calls DELETE /admin/cancel-rfq/:param; shows: "Purchase order Is Already Created Unable to Cancel"; "The offer is already cancelled"
- **Go to linked rfq** (handler `navigate`): goes to page /admin/rfq-details
- **Add Supplier** (handler `handleAddSupplier`): calls POST /admin/create-supplier-rfq; shows: "Offer cancelled cannot add new suppliers"; "Purchase order is already created for this quotation."; "Select a valid supplier"
- **Send Offer** (handler `toast.error`): opens EmailModal; shows: "Please select valid price "; "Please add default organization address before sending offer."
- **Delete** (handler `handleDeleteRFQ`): asks first: "Delete Supplier?"; calls DELETE /admin/delete-rfq/:param; shows: "Offer deleted succesfully"

## OffersDetails screen (MAKE (ERP)) - data loaded

- GET /api/v2/admin/masters/hsn-sac:param
- GET /api/v2/common/masters/cnc/get-all-machine-with-population
- GET /api/v2/common/masters/materials-list
- GET /admin/get-all-suppliers
- GET /api/v2/common/masters/get-3dtechnology
- GET /get-organization-address
- GET /admin/get-other-offer-rfq-from-quoteId
- GET /admin/get-po-by-rfq-id/:param
