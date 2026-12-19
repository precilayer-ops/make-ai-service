# AddUser screen (MAKE (ERP))

User interface file `Admin/Users/AddUser.js` in the MAKE (ERP) application.
Shown inside: App.

## AddUser screen (MAKE (ERP)) - buttons and actions

- **Edit** (handler `onEdit`)
- **Remove** (handler `onRemove`)
- **Add Shipping Address** (handler `openAddressModalHandler`): opens a dialog or panel (showAddressModal); shows: "You can only add upto 5 Shipping address"
- **Add Billing Address** (handler `addNewBillingAddress`): opens GenericAddressComponent; shows: "You can only add upto 5 billing address"
- **Add Address from Zoho** (handler `handleAddAddressFromZoho`): asks first: "Add Address from Zoho"; calls GET /api/v2/admin/masters/zoho/customers/:param -> backend `getZohoCustomerById` (routes/admin/adminMastersRoutes.js): syncs with Zoho; shows: "Please select a company first"; "Cannot add from Zoho. Max 5 shipping and 5 billing addresses are allowed"; "No Zoho address data found for this company"

## AddUser screen (MAKE (ERP)) - data loaded

- GET /api/v2/common/masters/get-country
- GET /admin/getUserAddressAdmin/:param
- GET /api/v2/common/masters/get-billing-address-by-userid/:param
- GET /api/v2/admin/masters/zoho/customers/:param
