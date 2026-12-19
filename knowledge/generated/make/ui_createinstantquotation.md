# CreateInstantQuotation screen (MAKE (ERP))

User interface file `routes/CreateInstantQuotation/CreateInstantQuotation.jsx` in the MAKE (ERP) application.
Page route: `/`.
Shown inside: App.

## CreateInstantQuotation screen (MAKE (ERP)) - buttons and actions

- **Go to Quotation**
- **Start a New Quote**
- **Cancel** (handler `setShowQuoteUpdateModal`): changes what is shown on the screen (showQuoteUpdateModal)
- **Save as New Version** (handler `handleQuoteCreateUpdate`): opens a dialog or panel (showUserModal); goes to page /get-instant-quote/checkout, /saved-quote; calls POST /:param; shows: "A quotation must have at least one line item to be updated. Please add a line item before updating."; "Quotation updated"
- **Update Current Quotation** (handler `handleQuoteCreateUpdate`): opens a dialog or panel (showUserModal); goes to page /get-instant-quote/checkout, /saved-quote; calls POST /:param; shows: "A quotation must have at least one line item to be updated. Please add a line item before updating."; "Quotation updated"

## CreateInstantQuotation screen (MAKE (ERP)) - data loaded

- GET /comman/get-all-users
- GET /get-company-info/:param
- GET /check-is-admin/:param
- GET /comman/fetch-quote-byId/:param
- GET /api/v2/common/masters/get-3dtechnology
- GET /api/v2/common/masters/cnc/get-all-machine-with-population
- GET /:param
