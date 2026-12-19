# index screen (MAKE (ERP))

User interface file `components/ForwardToPurchaserModal/index.js` in the MAKE (ERP) application.
Shown inside: AdminCommentsSection, MyOrdersTable, MyQuoteTable, CreateInstantQuotation, CreateInstantQuotationIFrame.

## index screen (MAKE (ERP)) - buttons and actions

- **Send** (handler `handleSend`): calls GET /comman/get-users-followers/:param -> backend `getUserFollowers` (routes/commonRoute.js); calls POST /comman/send-forward-to-purchaser-email -> backend `sendForwardToPurchaserQuotationEmail` (routes/commonRoute.js)

## index screen (MAKE (ERP)) - data loaded

- GET /comman/get-users-followers/:param
- GET /comman/search-user-by-email
