# AdminQuote screen (MAKE (ERP))

User interface file `Admin/Orders/AdminQuote.js` in the MAKE (ERP) application.
Shown inside: App.
Works with data: NvGrooves_table, billingAddress, feature_axisbores_table, feature_holes_table, feature_shafts_table, master_part_data_cnc.

## AdminQuote screen (MAKE (ERP)) - buttons and actions

- **New Version** (handler `handleUpdateQuote`): asks first: "Confirm"; goes to page /admin/admin-quote/:param; calls POST /admin/update-quote-admin -> backend `updateQuoteAdmin` (routes/AdminRoute.js): saves changes to quotes; calls POST /api/v2/common/masters/get-data/:param -> backend `getData` (routes/common/commonMastersRoutes.js); calls POST /api/v2/common/masters/get-dfm-info-by-stagning-id-bulk -> backend `getDfmInfoByStagingPartIdBulk` (routes/common/commonMastersRoutes.js): reads NvGrooves_table, feature_axisbores_table, feature_holes_table, feature_shafts_table, master_part_data_cnc, master_parts_data_threeD, semantic_codes_warning, staging_part_data; shows: "Please select the value for  version description"; "Price update successfully"
- **Update Existing** (handler `handleUpdateQuote`): asks first: "Confirm"; goes to page /admin/admin-quote/:param; calls POST /admin/update-quote-admin -> backend `updateQuoteAdmin` (routes/AdminRoute.js): saves changes to quotes; calls POST /api/v2/common/masters/get-data/:param -> backend `getData` (routes/common/commonMastersRoutes.js); calls POST /api/v2/common/masters/get-dfm-info-by-stagning-id-bulk -> backend `getDfmInfoByStagingPartIdBulk` (routes/common/commonMastersRoutes.js): reads NvGrooves_table, feature_axisbores_table, feature_holes_table, feature_shafts_table, master_part_data_cnc, master_parts_data_threeD, semantic_codes_warning, staging_part_data; shows: "Please select the value for  version description"; "Price update successfully"
- **Close** (handler `handleClose`)
- **Proceed To Sales Order** (handler `handleProceedToPO`): asks first: "Proceed with Selected Version?"; opens Modal; goes to page /admin/orders; calls POST /comman/updateQuoteShipMethod -> backend `updateQuoteShipMethod` (routes/commonRoute.js); calls POST /create/checkout -> backend `newCheckout` (routes/UserRoute.js); shows: "Something went wrong while placing the order"
- **Close** (handler `handlePoModalClose`)
- **Delete** (handler `deleteData`): calls DELETE /comman/handle-admin-delete-address-for-user/:param -> backend `handleCommonDeleteAddressForUser` (routes/commonRoute.js)
- **Delete** (handler `deleteBilllingAddress`): calls DELETE /api/v2/common/masters/delete-billing-address/:param -> backend `deleteBillingAddressById` (routes/common/commonMastersRoutes.js): deletes billingAddress
- **Download Quotation** (handler `handleDownload`): calls POST /api/v2/common/quotation/download-quotation-pdf -> backend `downloadQuotationPdf` (routes/common/commonQuotationRoutes.js): can reject with: "Invalid request parameters"
- **Send To Email** (handler `setDownloadQuoteModalError`): opens a dialog or panel (showCaptchaModal)
- **Proceed** (handler `setDownloadQuoteModalError`): opens Modal
- **Close** (handler `setShowDQModal`): changes what is shown on the screen (showDQModal)
- **Delete Snapshot** (handler `handleDeleteSnapshot`): asks first: "Delete Snapshot?"; calls POST /api/v2/common/quotation/delete-part-snapshot -> backend `deletePartSnapShotData` (routes/common/commonQuotationRoutes.js): saves changes to quotes; shows: "Unable to delete snapshot at the moment."
- **Open CNC Cost Calculator** (handler `setSelectedLineItemForCalc`): opens a dialog or panel (isCostCalculatorOpen)
- **Open 3D Printing Cost Calculator** (handler `setSelectedThreeDLineItem`): opens AntModal
- **Delete Line Item** (handler `handleDeleteLineItem`): asks first: "Delete Quotation?"; goes to page /admin/quotes; calls DELETE /api/v2/common/quotation/delete/:param -> backend `deleteQuotationById` (routes/common/commonQuotationRoutes.js): deletes quotes; shows: "Quote deleted successfully"
- **Add Line Item** (handler `handleAddLineItem`)
- **Common Notes** (handler `setShowCommonNotesModal`): opens QuotationNotesModal
- **Update Quote Note & TnC** (handler `handleUpdateQuotationNotesAndTnc`): calls POST /admin/update-quotation-notes -> backend `updateQuotationNotesAndTnc` (routes/AdminRoute.js): saves changes to quotes
- **Update** (handler `handleUpdateButtonClick`): opens Modal; shows: "Quote is already cancelled."
- **Edit Quote** (handler `handleEditQuote`)
- **Download Quote** (handler `toast.error`): shows: "Please update the quotation before downloading the quote."
- **Export to Excel** (handler `ErrorCheckHOF`): shows: "You have unsaved changes. Please save or discard them before proceeding."
- **Send To Email** (handler `toast.error`): shows: "Please update the quote."
- **Mark as Sent** (handler `handleQuoteSend`)
- **Team** (handler `handleTeamModalShow`): opens a dialog or panel (showFollowerModal)
- **Show email records** (handler `handleShowEmailRecordsClick`): calls POST /api/v2/common/masters/get-data/:param -> backend `getData` (routes/common/commonMastersRoutes.js); shows: "Unable to fetch email records"; "Failed to fetch email records"
- **Go to SO** (handler `navigate`): goes to page /admin/orders/:param
- **Proceed to SO** (handler `handleProceedToSOModal`)
- **Ask Target Cost** (handler `setIsCaptchModalForAskTargetCost`): opens a dialog or panel (isCaptchModalForAskTargetCost)
- **Chat** (handler `showDrawer`): opens Chat
- **Move out from unlogged state** (handler `setIsLoggedModalOpen`): opens LoggingModalComponent
- **Move in unlogged state** (handler `setIsLoggedModalOpen`): opens LoggingModalComponent
- **Send to Suppliers** (handler `setShowSendtoSupplierModal`): opens Modal
- **Cancel Quote** (handler `handleCancelQuoteClick`): asks first: "Cancel Quotation Version?"; calls PUT /comman/cancel-quote -> backend `handleQuoteCancel` (routes/commonRoute.js); shows: "Quotation is already cancelled"; "Sales order for this quotation is already created."; "Something went wrong.Please try again later!"
- **Batch download all technical drawings** (handler `handleExternalDownload`): shows: "Failed to download batch file at the moment"
- **Create Offer** (handler `handleCreateRFQ`): goes to page /admin/offers-details/:param, /admin/rfq-details/:param; calls POST /admin/create-rfq; shows: "Please update the quotation before downloading the quote."; "Enter valid project name"
- **Create RFQ** (handler `handleCreateRFQ`): goes to page /admin/offers-details/:param, /admin/rfq-details/:param; calls POST /admin/create-rfq; shows: "Please update the quotation before downloading the quote."; "Enter valid project name"
- **Move to Progress** (handler `handleMoveToProgress`): calls PUT /comman/move-quote-to-progress -> backend `moveQuoteToProgressStatus` (routes/commonRoute.js); shows: "Something went wrong.Please try again later!"
- **Back** (handler `handleBack`): asks first: "Confirm Navigation"
- **Cancel** (handler `setIsOutcomeEditing`): changes what is shown on the screen (isOutcomeEditing)

## AdminQuote screen (MAKE (ERP)) - data loaded

- GET /api/v2/admin/export/cnc-quote/:param
- GET /api/v2/common/masters/organization
- GET /comman/fetch-quote-byRefId/:param
- GET /admin/fetch-rfq-by-quote-id/:param
- GET /admin/getAdminUsers
- GET /api/v2/admin/masters/hsn-sac:param
- GET /api/v2/common/masters/cnc/get-all-machine-with-population
- GET /api/v2/common/masters/get-3dtechnology
