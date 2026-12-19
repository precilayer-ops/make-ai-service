# QuoteVersionPriceBox screen (MAKE (ERP))

User interface file `components/QuoteVersionPriceBox/QuoteVersionPriceBox.jsx` in the MAKE (ERP) application.
Shown inside: QuoteTable.
Works with data: Address, User.

## QuoteVersionPriceBox screen (MAKE (ERP)) - buttons and actions

- **Add Certifications** (handler `setIsCertificationModalOpen`): opens a dialog or panel (isCertificationModalOpen)
- **x** (handler `handleSelect`)
- **Forward To Purchaser** (handler `setIsForwardToPurchaserModalOpen`): opens a dialog or panel (isForwardToPurchaserModalOpen)
- **Submit Target Cost** (handler `setIsTargetCostModalOpen`): opens a dialog or panel (isTargetCostModalOpen)
- **Target Cost Submitted** (handler `setIsTargetCostModalOpen`): opens a dialog or panel (isTargetCostModalOpen)
- **Proceed to checkout** (handler `handleProceedToCheckout`): asks first: "Order Already Created"; goes to page /get-instant-quote/checkout, /get-instant-quote/checkout; calls POST /comman/create-quote-from-ordered-quotation -> backend `createQuoteFromOrderedQuotation` (routes/commonRoute.js); calls POST /comman/updateQuoteShipMethod -> backend `updateQuoteShipMethod` (routes/commonRoute.js); shows: "Unable to checkout "; "Something went wrong while updating quote information"; "Unable to proceed To Checkout"
- **Team** (handler `handleTeamModal`): opens a dialog or panel (teamMemberModalShow)
- **Edit Quotation** (handler `handleEditClicked`): asks first: "Order Already Created"; goes to page /create-instant-quotation/:param, /create-instant-quotation; calls POST /comman/create-quote-from-ordered-quotation -> backend `createQuoteFromOrderedQuotation` (routes/commonRoute.js); shows: "Unable to checkout "
- **Download Quotation** (handler `handleQMShowClick`): opens DownloadQuotationModal; shows: "Select a cost for which you want to download the quote."
- **Move To Progress** (handler `handleMoveToProgress`): calls PUT /comman/move-quote-to-progress -> backend `moveQuoteToProgressStatus` (routes/commonRoute.js); shows: "Something went wrong.Please try again later!"
- **Archive** (handler `handleArchiveQuotation`): asks first: "Archive Quotation Version"; calls PUT /comman/cancel-quote -> backend `handleQuoteCancel` (routes/commonRoute.js); shows: "Quotation is already archived"; "This quotation cannot be archived as the order has already been created."; "Quotation achieved successfully."
- **+ Add Email** (handler `handleAddButtonToReceiverList`): shows: "Email already added to receivers list"; "Please enter a valid email"
- **Share** (handler `handleQuotationShare`): calls POST /shareQuoteToEmails -> backend `shareQuoteToEmails` (routes/UserRoute.js): reads Address, User; shows: "Please enter atleast one mail to share the quotation details"; "Quotation details shared successfully"; "Something went wrong while sharing the quote details."

## QuoteVersionPriceBox screen (MAKE (ERP)) - data loaded

- GET /comman/get-order-for-quotation-id/:param
- GET /getAllAddress
