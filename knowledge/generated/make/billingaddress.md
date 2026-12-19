# billingAddress (MAKE (ERP))

Data entity `billingAddress` in the MAKE (ERP) application. Defined in `models/BillingAddressModel.js`. 12 fields.

Summary: Supported actions: addBillingAddress; callBackToSaveEmailTrackingInfo; deleteBillingAddress; deleteBillingAddressById; getAllBillingAddress; getBillingAddressById; getBillingAddressByUserId; getBillingAddressDetails.

## billingAddress (MAKE (ERP)) - fields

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

## billingAddress (MAKE (ERP)) - status changes

- `callBackToSaveEmailTrackingInfo` sets status to succeed / refunded (only when status is succeeded)

## billingAddress (MAKE (ERP)) - API endpoints

| Method | Path | Handler | Permission | File |
| --- | --- | --- | --- | --- |
| GET | /masters/get-all-billing-address | getAllBillingAddress |  | routes/admin/adminMastersRoutes.js |
| POST | /admin/updateUser | updateUser |  | routes/AdminRoute.js |
| POST | /admin/change-billing-address-for-so | changeBillingAddressForSo |  | routes/AdminRoute.js |
| POST | /masters/add-billing-address | addBillingAddress |  | routes/common/commonMastersRoutes.js |
| GET | /masters/get-billing-address-by-userid/:userId | getBillingAddressByUserId |  | routes/common/commonMastersRoutes.js |
| PUT | /masters/update-billing-address/:id | updateBilingAddress |  | routes/common/commonMastersRoutes.js |
| DELETE | /masters/delete-billing-address/:id | deleteBillingAddressById |  | routes/common/commonMastersRoutes.js |
| PUT | /masters/mark-billing-address-as-default/:id | markBillingAddressAsDefault |  | routes/common/commonMastersRoutes.js |
| GET | /masters/get-billing-address-by-id/:id | getBillingAddressById |  | routes/common/commonMastersRoutes.js |

## billingAddress (MAKE (ERP)) - backend logic

- `addBillingAddress` (controllers/common/commonMastersController.js)
- `callBackToSaveEmailTrackingInfo` (controllers/user/index.js)
- `deleteBillingAddress` (controllers/admin/index.js)
- `deleteBillingAddressById` (controllers/common/commonMastersController.js)
- `getAllBillingAddress` (controllers/admin/mastersController.js)
- `getBillingAddressById` (controllers/common/commonMastersController.js)
- `getBillingAddressByUserId` (controllers/common/commonMastersController.js)
- `getBillingAddressDetails` (Services/AddressService.js)
- `markBillingAddressAsDefault` (controllers/common/commonMastersController.js)
- `saveBillingAddress` (controllers/admin/index.js)
- `updateBilingAddress` (controllers/common/commonMastersController.js)
- `updateBillingAddress` (controllers/admin/index.js)
- `updateUser` (controllers/admin/index.js): Code for edit/ updating the user details start
