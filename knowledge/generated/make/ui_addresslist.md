# AddressList screen (MAKE (ERP))

User interface file `components/AddressModal/AddressList.js` in the MAKE (ERP) application.
Shown inside: iq-stepthree.
Works with data: Address.

## AddressList screen (MAKE (ERP)) - buttons and actions

- **Delete** (handler `deleteData`): calls DELETE /deleteAddress -> backend `deleteAddress` (routes/UserRoute.js): deletes Address; shows: "something went wrong"; "Address deleted successfully"

## AddressList screen (MAKE (ERP)) - data loaded

- GET /getAllAddress
