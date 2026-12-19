# Address (MAKE (ERP))

Data entity `Address` in the MAKE (ERP) application. Defined in `models/AddressModel.js`. 12 fields.

Summary: Supported actions: addBillingAddress; callBackToSaveEmailTrackingInfo; code for deleting address; deleteAddress; deleteBillingAddressById; getAddress; getAddressDetails; getAllAddress. Shown in the UI by: OrganizationAddressMaster (inside App); AddressModal (inside AdminQuote, AddUser, App); AllAddress; AddressList (inside iq-stepthree).

## Address (MAKE (ERP)) - fields

| Field | Shown in the UI as | Type | Meaning | Notes |
| --- | --- | --- | --- | --- |
| defaultSelected |  | Boolean |  |  |
| userId |  | Types |  | required; links to User |
| firstName |  | String |  | required |
| lastName |  | String |  | required |
| dialCode |  | Number |  |  |
| phoneNo |  | Number |  |  |
| addressLineOne | Address: | String |  | required |
| addressLineTwo |  | String |  |  |
| postalCode |  | String |  |  |
| city |  | String |  | required |
| state |  | String |  |  |
| country | Country | String |  | required |

## Address (MAKE (ERP)) - status changes

- `callBackToSaveEmailTrackingInfo` sets status to succeed / refunded (only when status is succeeded)

## Address (MAKE (ERP)) - API endpoints

| Method | Path | Handler | Permission | File |
| --- | --- | --- | --- | --- |
| GET | /masters/get-organization-address | getOrganizationAddress |  | routes/admin/adminMastersRoutes.js |
| POST | /masters/create-organization-address | createOrganizationAddress |  | routes/admin/adminMastersRoutes.js |
| POST | /masters/update-organization-address | updateOrganizationAddress |  | routes/admin/adminMastersRoutes.js |
| DELETE | /masters/delete-organization-address/:id | deleteOrganizationAddress |  | routes/admin/adminMastersRoutes.js |
| POST | /masters/set-default-organization-address | setDefaultOrganizationAddress |  | routes/admin/adminMastersRoutes.js |
| GET | /masters/get-organization-default-address | getDefaultOrganizationAddress |  | routes/admin/adminMastersRoutes.js |
| GET | /masters/get-all-billing-address | getAllBillingAddress |  | routes/admin/adminMastersRoutes.js |
| POST | /admin/updateUser | updateUser |  | routes/AdminRoute.js |
| GET | /admin/getallAddressAdmin | getallAddressAdmin |  | routes/AdminRoute.js |
| GET | /admin/getUserAddressAdmin/:id | getUserAddressAdmin |  | routes/AdminRoute.js |
| POST | /admin/change-shipping-address-for-so | changeShippingAddressForSO |  | routes/AdminRoute.js |
| POST | /admin/change-billing-address-for-so | changeBillingAddressForSo |  | routes/AdminRoute.js |
| POST | /masters/add-billing-address | addBillingAddress |  | routes/common/commonMastersRoutes.js |
| GET | /masters/get-billing-address-by-userid/:userId | getBillingAddressByUserId |  | routes/common/commonMastersRoutes.js |
| PUT | /masters/update-billing-address/:id | updateBilingAddress |  | routes/common/commonMastersRoutes.js |
| DELETE | /masters/delete-billing-address/:id | deleteBillingAddressById |  | routes/common/commonMastersRoutes.js |
| PUT | /masters/mark-billing-address-as-default/:id | markBillingAddressAsDefault |  | routes/common/commonMastersRoutes.js |
| GET | /masters/get-billing-address-by-id/:id | getBillingAddressById |  | routes/common/commonMastersRoutes.js |
| GET | /masters/get-all-shipping-address-by-userid/:userId | getAllShippingAddressByUserId |  | routes/common/commonMastersRoutes.js |
| POST | /comman/handle-admin-add-address-for-user | handleCommonAddAddressForUser |  | routes/commonRoute.js |
| DELETE | /comman/handle-admin-delete-address-for-user/:id | handleCommonDeleteAddressForUser |  | routes/commonRoute.js |
| POST | /comman/handle-admin-edit-address-for-user | handleCommonEditAddressForUser |  | routes/commonRoute.js |
| GET | /comman/getAddressByUserId/:id | getAddressByUserId |  | routes/commonRoute.js |
| GET | /comman/get-address-by-user-id/:userId | getAddressByUserId |  | routes/commonRoute.js |
| POST | /saveAddress | saveAddress |  | routes/UserRoute.js |
| GET | /getAllAddress | getAllAddress |  | routes/UserRoute.js |
| PUT | /updateAddress | updateAddress |  | routes/UserRoute.js |
| GET | /getAddress | getAddress |  | routes/UserRoute.js |
| DELETE | /deleteAddress | deleteAddress |  | routes/UserRoute.js |
| POST | /shareQuoteToEmails | shareQuoteToEmails |  | routes/UserRoute.js |
| PUT | /mark-default-address/:addressId | changeDefaultAddress |  | routes/UserRoute.js |

## Address (MAKE (ERP)) - backend logic

- `addBillingAddress` (controllers/common/commonMastersController.js)
- `callBackToSaveEmailTrackingInfo` (controllers/commanController.js)
- `callBackToSaveEmailTrackingInfo` (controllers/user/index.js)
- `deleteAddress` (controllers/admin/index.js): code for deleting address
- `deleteAddress` (controllers/afterlogin/index.js)
- `deleteBillingAddressById` (controllers/common/commonMastersController.js)
- `getAddress` (controllers/afterlogin/index.js)
- `getAddressDetails` (Services/AddressService.js)
- `getAllAddress` (controllers/afterlogin/index.js)
- `getAllShippingAddressByUserId` (controllers/common/commonMastersController.js)
- `getBillingAddressById` (controllers/common/commonMastersController.js)
- `getBillingAddressByUserId` (controllers/common/commonMastersController.js)
- `getUserAddressAdmin` (controllers/admin/index.js)
- `getallAddressAdmin` (controllers/admin/index.js)
- `markBillingAddressAsDefault` (controllers/common/commonMastersController.js)
- `saveAddress` (controllers/admin/index.js): Code for saving address of the user
- `saveAddress` (controllers/afterlogin/index.js)
- `shareQuoteToEmails` (controllers/afterlogin/index.js)
- `updateAddress` (controllers/admin/index.js): Code for editing address
- `updateAddress` (controllers/afterlogin/index.js)
- `updateBilingAddress` (controllers/common/commonMastersController.js)
- `updateUser` (controllers/admin/index.js): Code for edit/ updating the user details start

## Address (MAKE (ERP)) - screens and UI

- `Admin/Masters/OrganizationAddressMaster.js` - shown inside: App.js
- `Admin/Users/AddressModal/AddressModal.js` - shown inside: Admin/Orders/AdminQuote.js, Admin/Users/AddUser.js, App.js, components/AddressModal/AddressList.js, components/CommanAddressModal/AddressList.js (page route /modal)
- `Admin/Users/AddressModal/AllAddress.js`
- `components/AddressModal/AddressList.js` - shown inside: routes/OrderSummary/iq-stepthree.js
- `components/AddressModal/AddressModal.js` - shown inside: Admin/Orders/AdminQuote.js, Admin/Users/AddUser.js, App.js, components/AddressModal/AddressList.js, components/CommanAddressModal/AddressList.js (page route /modal)
- `components/AddressModal/AllAddress.js`
- `components/CommanAddressModal/AddressList.js` - shown inside: routes/OrderSummary/iq-stepthree.js
- `components/CommanAddressModal/AddressModal.js` - shown inside: Admin/Orders/AdminQuote.js, Admin/Users/AddUser.js, App.js, components/AddressModal/AddressList.js, components/CommanAddressModal/AddressList.js (page route /modal)
- `components/CommanAddressModal/AllAddress.js`
- `components/GenericAddressComponent/GenericAddressComponent.jsx` - shown inside: Admin/Orders/AdminQuote.js, Admin/Orders/PurchaseOrderDetails.js, Admin/Orders/orderDetailsAdmin.js, Admin/Users/AddUser.js, components/DownloadQuotationComponent/DownloadQuotationModal.jsx
- `components/GenericAddressComponent/GenericAddressListComponent.jsx` - shown inside: routes/OrderSummary/iq-stepthree.js
- `components/GenericAddressComponent/GenericPreviewAddressComponent.jsx` - shown inside: Admin/Orders/PurchaseOrderDetails.js, Admin/Orders/orderDetailsAdmin.js
