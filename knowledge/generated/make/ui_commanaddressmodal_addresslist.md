# AddressList screen (MAKE (ERP))

User interface file `components/CommanAddressModal/AddressList.js` in the MAKE (ERP) application.
Shown inside: iq-stepthree.
Works with data: Address.

## AddressList screen (MAKE (ERP)) - buttons and actions

- **Edit** (handler `editHandler`): opens a dialog or panel (showAddressModal)
- **Delete** (handler `deleteData`): calls DELETE /deleteAddress -> backend `deleteAddress` (routes/UserRoute.js): deletes Address; shows: "something went wrong"; "Address deleted successfully"
- **+ Add New Address** (handler `addNewHandler`): opens a dialog or panel (showAddressModal)
- **Done** (handler `setShowAddressList`): changes what is shown on the screen (showAddressList)

## AddressList screen (MAKE (ERP)) - data loaded

- GET /getAllAddress
