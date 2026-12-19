# TeamCollaboration screen (MAKE (ERP))

User interface file `components/TeamCollaboration/TeamCollaboration.jsx` in the MAKE (ERP) application.
Shown inside: AdminQuote, MyOrdersTable, MyQuoteTable, QuoteVersionPriceBox, CreateInstantQuotation.

## TeamCollaboration screen (MAKE (ERP)) - buttons and actions

- **Add to team** (handler `handleSendInvitation`): asks first: "Confirm"; calls POST /comman/handle-send-invitation-to-email -> backend `handleSendInvitationToEmail` (routes/commonRoute.js)
- **Send Invitation** (handler `handleSendInvitation`): asks first: "Confirm"; calls POST /comman/handle-send-invitation-to-email -> backend `handleSendInvitationToEmail` (routes/commonRoute.js)

## TeamCollaboration screen (MAKE (ERP)) - data loaded

- GET /comman/search-user-by-email
