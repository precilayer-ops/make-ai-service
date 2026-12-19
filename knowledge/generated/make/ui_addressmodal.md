# AddressModal screen (MAKE (ERP))

User interface file `components/AddressModal/AddressModal.js` in the MAKE (ERP) application.
Page route: `/modal`.
Shown inside: AdminQuote, AddUser, App, AddressList, AddressList.
Works with data: Address, User.

## AddressModal screen (MAKE (ERP)) - buttons and actions

- **Add** (handler `saveData`): calls GET /getAllAddress -> backend `getAllAddress` (routes/UserRoute.js): reads Address; calls POST /saveAddress -> backend `saveAddress` (routes/UserRoute.js): saves changes to Address; shows: "You can only add upto 5 addresses"; "something went wrong"; "Address added successfully"
- **Update** (handler `updatedata`): calls GET /getAllAddress -> backend `getAllAddress` (routes/UserRoute.js): reads Address; calls PUT /updateAddress -> backend `updateAddress` (routes/UserRoute.js): saves changes to Address; shows: "something went wrong"; "Address added successfully "

## AddressModal screen (MAKE (ERP)) - data loaded

- GET /getAddress
- GET /get-user-details-by-id/:param
- GET /api/v2/common/masters/get-country
- GET /getAllAddress
