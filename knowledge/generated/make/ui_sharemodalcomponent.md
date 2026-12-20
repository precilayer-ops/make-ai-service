# ShareModalComponent screen (MAKE (ERP))

User interface file `components/ShareComponent/ShareModalComponent.jsx` in the MAKE (ERP) application.
Shown inside: CreateInstantQuotation, CreateInstantQuotationIFrame.
Works with data: Address, User.

## ShareModalComponent screen (MAKE (ERP)) - buttons and actions

- **+ Add Email** (handler `handleAddButtonToReceiverList`): shows: "Email already added to receivers list"; "Please enter a valid email"
- **Share** (handler `handleQuotationShare`): calls POST /shareQuoteToEmails -> backend `shareQuoteToEmails` (routes/UserRoute.js): reads Address, User; shows: "Please enter atleast one mail to share the quotation details"; "Quotation details shared successfully"; "An error occurred. Please try again later."
