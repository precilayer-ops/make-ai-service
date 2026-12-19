# iq-stepthree screen (MAKE (ERP))

User interface file `routes/OrderSummary/iq-stepthree.js` in the MAKE (ERP) application.
Shown inside: App.
Works with data: Address, User.

## iq-stepthree screen (MAKE (ERP)) - buttons and actions

- **See all address** (handler `showAddressListHandler`): opens a dialog or panel (showAddressList)
- **+ Add New Address** (handler `addNewHandler`): opens a dialog or panel (showAddressModal)
- **See all address** (handler `handleSeeAllAddressClick`): opens GenericAddressListComponent
- **+ Add New Address** (handler `addNewBillingAddress`): opens GenericAddressComponent
- **Submit and Proceed** (handler `handleSubmit`): goes to page /payments; calls GET /company; shows: "Please enter valid mobile number"; "Please select both a shipping address and a billing address to create your order."
- **Share** (handler `handleShareQuoteModalOpen`): opens Modal
- **Edit**
- **Remove**
- **+ Add New Address**
- **Done** (handler `handleOneClose`)
- **+ Add Email** (handler `handleAddButtonToReceiverList`): shows: "Email already added to receivers list"; "Please enter a valid email"
- **Share** (handler `handleQuotationShare`): calls POST /shareQuoteToEmails -> backend `shareQuoteToEmails` (routes/UserRoute.js): reads Address, User; shows: "Please enter atleast one mail to share the quotation details"; "Quotation details shared successfully"; "Something went wrong while sharing the quote details."

## iq-stepthree screen (MAKE (ERP)) - fields and columns

- Site = `cars`

## iq-stepthree screen (MAKE (ERP)) - data loaded

- GET /comman/fetch-quote-byId/:param
- GET /getAllAddress
- GET /api/v2/common/masters/get-billing-address-by-id/:param
- GET /api/v2/common/masters/get-country
- GET /profile
- GET /api/v2/common/masters/get-billing-address-by-userid/:param
- GET /get-company-info/:param
