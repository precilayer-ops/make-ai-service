# RFQDetails screen (MAKE (ERP))

User interface file `Admin/Orders/RFQDetails.js` in the MAKE (ERP) application.
Shown inside: App.
Works with data: NvGrooves_table, cnc_heat_treatment, cnc_internal_corner, cnc_machine, cnc_material, cnc_part_marking.

## RFQDetails screen (MAKE (ERP)) - buttons and actions

- **Close** (handler `handleDeclineModalClose`)
- **Delete** (handler `handleDeleteSnapshot`): asks first: "Delete Snapshot?"; calls DELETE /admin/delete-part-snapshot; shows: "Unable to upload snapshot at the moment."
- **Del** (handler `handleDeleteRow`): shows: "At least one line item is required"
- **Clone** (handler `handleClone`)
- **Update RFQ data** (handler `handleUpdateRFQPartData`): asks first: "Move RFQ to In Progress"; calls PUT /admin/activate-rfq/:param; calls PUT /admin/update-rfq-parts-data; calls GET /companies; shows: "Quantity should not be zero"; "Unable to change RFQ status"
- **Go to quotation** (handler `navigate`): goes to page /admin/admin-quote/:param
- **Add line item** (handler `handleLineItemModalClick`)
- **Show email records** (handler `setShowEmailRecords`): opens EmailRecordModal
- **Batch download all technical drawings** (handler `handleBatchClick`): calls POST /common/download-batch-rfq-offer; shows: "Failed to download batch file at the moment"
- **Cancel RFQ** (handler `handleCancelRFQStatus`): asks first: "Confirm Cancel RFQ"; calls PATCH /admin/cancel-rfq-status/:param
- **Delete RFQ** (handler `handleCancelRFQ`): asks first: "Confirm Cancellation"; goes to page /admin/admin-quote/:param; calls DELETE /admin/cancel-rfq/:param
- **Go to linked offer** (handler `navigate`): goes to page /admin/offers-details
- **Add Supplier** (handler `handleAddSupplier`): asks first: "Add Supplier"; calls POST /admin/create-supplier-rfq; shows: "Select a valid supplier"
- **Go to PO** (handler `window.open`)
- **Choose (${selectedPartsCount}/${totalParts})** (handler `handleOpenLineItemsModal`): asks first: "Update Existing Purchase Order"; opens Modal; goes to page /admin/purchase-order-details/:param; calls PATCH /admin/update-supplier-rfq-line-items; calls POST /api/v2/common/masters/get-dfm-info-by-stagning-id-bulk -> backend `getDfmInfoByStagingPartIdBulk` (routes/common/commonMastersRoutes.js): reads NvGrooves_table, feature_axisbores_table, feature_holes_table, feature_shafts_table, master_part_data_cnc, master_parts_data_threeD, semantic_codes_warning, staging_part_data; calls GET /api/v2/common/masters/materials-list -> backend `getAllMaterialsList` (routes/common/commonMastersRoutes.js): reads cnc_heat_treatment, cnc_internal_corner, cnc_machine, cnc_material, cnc_part_marking, cnc_review_my_design, cnc_surface_finish, cnc_tolerance, threeDMaterial, threeDPostProcessing, threeDTechnology; shows: "Please select at least one line item for this supplier."; "Line items updated successfully"; "Something went wrong while updating line items"
- **RFQModel Show** (handler `handleRFQModelShow`): opens Modal; calls POST /api/v2/common/masters/get-dfm-info-by-stagning-id-bulk -> backend `getDfmInfoByStagingPartIdBulk` (routes/common/commonMastersRoutes.js): reads NvGrooves_table, feature_axisbores_table, feature_holes_table, feature_shafts_table, master_part_data_cnc, master_parts_data_threeD, semantic_codes_warning, staging_part_data
- **RFQDownload** (handler `handleRFQDownload`): calls GET /common/download-rfq/:param
- **View Reason** (handler `handleShowDeclinedDetails`): opens Modal
- **Send RFQ** (handler `toast.error`): opens EmailModal; shows: "Purchase order is already created for this supplier."
- **Mark As Sent** (handler `toast.error`): calls GET /admin/mark-rfq-as-sent/:param:param; shows: "Purchase order is already created for this supplier."
- **Delete RFQ** (handler `handleDeleteRFQ`): asks first: "Delete Supplier"; calls DELETE /admin/delete-rfq/:param
- **Select All** (handler `map`)
- **Deselect All** (handler `setTempSelectedPartIndexes`): changes what is shown on the screen (tempSelectedPartIndexes)
- **Cancel** (handler `setShowLineItemsSelectModal`): changes what is shown on the screen (showLineItemsSelectModal)
- **Save Line Items Selection** (handler `handleSaveLineItemsSelection`): asks first: "Update Existing Purchase Order"; calls PATCH /admin/update-supplier-rfq-line-items; shows: "Please select at least one line item for this supplier."; "Line items updated successfully"; "Something went wrong while updating line items"
- **Update RFQ** (handler `handleUpdateRfQClick`): asks first: "Update RFQ Information"; opens Modal; calls PUT /admin/update-rfq; shows: "Item price and lead time are required fields."
- **Close** (handler `handleModalClose`)
- **Add Manually** (handler `handleAddManualClick`)
- **Add from Quote** (handler `handleAddFromQuoteClick`): opens Modal
- **Add** (handler `handleAddItemFromQuoteList`)
- **Close** (handler `handleQuoteListModalClick`)

## RFQDetails screen (MAKE (ERP)) - data loaded

- GET /common/download-rfq/:param
- GET /api/v2/common/masters/organization
- GET /api/v2/admin/masters/hsn-sac:param
- GET /api/v2/common/masters/cnc/get-all-machine-with-population
- GET /api/v2/common/masters/materials-list
- GET /admin/get-all-suppliers
- GET /api/v2/common/masters/get-3dtechnology
- GET /admin/check-offer-by-quote/:param
