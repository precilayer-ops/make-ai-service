# User (MAKE (ERP))

Data entity `User` in the MAKE (ERP) application. Defined in `models/UserModel.js`. 34 fields.

Summary: Supported actions: activateTargetCostForUser; attachUsersToCompany; callBackToSaveEmailTrackingInfo; changeAdminOwnerInvoice; changeDefaultMeasurmentUnit; changeInvoiceAdminOwner; changeQuoteAdminOwner; changeSalesOrderAdminOwner. Shown in the UI by: UserListModal (inside CreateInstantQuotation, CreateInstantQuotationIFrame); AddSupplierUser (inside App); AddUser (inside App); AdminUsers (inside App).

## User (MAKE (ERP)) - fields

| Field | Shown in the UI as | Type | Meaning | Notes |
| --- | --- | --- | --- | --- |
| firstName |  | String |  |  |
| lastName |  | String |  |  |
| email | Email | String |  | required |
| password |  | String |  |  |
| token |  | String |  |  |
| isVerified |  | Boolean |  |  |
| userType |  | String |  | one of: user, admin |
| accountStatus |  | String |  | one of: Active, Inactive |
| companySiteId |  | Types |  | links to Company |
| defaultUnit |  | String |  | required; one of: inch, millimeter |
| phoneNumber |  | String |  |  |
| resetPassId |  | String |  |  |
| userCompanySite |  | String |  |  |
| orderPlacedEmailSub |  | Boolean |  |  |
| partsShippedEmailSub |  | Boolean |  |  |
| partsDeliveredEmailSub |  | Boolean |  |  |
| feedbackEmailSub |  | Boolean |  |  |
| adminQuoteCreatedEmailSub |  | Boolean |  |  |
| adminIssueRaisedEmailSub |  | Boolean |  |  |
| adminReviewTargetCostEmailSub |  | Boolean |  |  |
| adminOrderPlacedEmailSub |  | Boolean |  |  |
| adminStripeEventEmailSub |  | Boolean |  |  |
| adminFeedbackReceivedEmailSub |  | Boolean |  |  |
| adminSoReportEmailSub |  | Boolean |  |  |
| adminRfqEmailSub |  | Boolean |  |  |
| adminOfferEmailSub |  | Boolean |  |  |
| adminEsdChangeEmailSub |  | Boolean |  |  |
| adminAcceptPoEmailSub |  | Boolean |  |  |
| adminBillsCreationEmailSub |  | Boolean |  |  |
| adminExchangeRateEmailSub |  | Boolean |  |  |
| purchaseValueYearToDate |  | Number |  |  |
| lastPoDate |  | Date |  |  |
| isPasswordVerified |  | Boolean |  |  |
| roleId |  | ObjectId |  | links to Role |

## User (MAKE (ERP)) - status changes

- `callBackToSaveEmailTrackingInfo` sets status to succeed / refunded (only when status is succeeded)
- `createInvoice` sets status to draft
- `handleOrderCancel` sets status to cancelled

## User (MAKE (ERP)) - statuses and allowed values

- userType: user, admin
- accountStatus: Active, Inactive
- defaultUnit: inch, millimeter

## User (MAKE (ERP)) - related entities

Referenced by: Address, Invoice, Otp, billingAddress, checkout, quotes, sales_order_expense

## User (MAKE (ERP)) - API endpoints

| Method | Path | Handler | Permission | File |
| --- | --- | --- | --- | --- |
| GET | /masters/check-is-admin/:id | checkIsAdmin |  | routes/admin/adminMastersRoutes.js |
| GET | /masters/get-all-users-list | getAllUsers |  | routes/admin/adminMastersRoutes.js |
| POST | /masters/zoho/attach-users-to-company | attachUsersToCompany |  | routes/admin/adminMastersRoutes.js |
| GET | /admin/update/completeStatus | updateCompleteStatus |  | routes/AdminRoute.js |
| POST | /admin/mail/delivery-update | updateDeliveryMail |  | routes/AdminRoute.js |
| POST | /admin/mail/shipped-update | updateShippedDateMail |  | routes/AdminRoute.js |
| PUT | /admin/cancel-order | handleOrderCancel |  | routes/AdminRoute.js |
| GET | /admin/download-user-data | handleDownloadUsersData |  | routes/AdminRoute.js |
| POST | /admin/change-quote-admin-owner | changeQuoteAdminOwner |  | routes/AdminRoute.js |
| POST | /admin/change-sales-order-admin-owner | changeSalesOrderAdminOwner |  | routes/AdminRoute.js |
| GET | /admin/getUsers | getUsers |  | routes/AdminRoute.js |
| GET | /admin/getAdminUsers | getAdminUsers |  | routes/AdminRoute.js |
| DELETE | /admin/roles/:id | deleteRole | permissions_matrix | routes/AdminRoute.js |
| GET | /admin/my-permissions | getMyPermissions |  | routes/AdminRoute.js |
| POST | /admin/createUser | createUser |  | routes/AdminRoute.js |
| POST | /admin/updateUser | updateUser |  | routes/AdminRoute.js |
| GET | /admin/getUserAddressAdmin/:id | getUserAddressAdmin |  | routes/AdminRoute.js |
| POST | /admin/createCompany | createCompany |  | routes/AdminRoute.js |
| GET | /admin/get-quotes-for-ref-id-search/:id | fetchQuotesForRefIdSearch |  | routes/AdminRoute.js |
| POST | /admin/create-invoice | createInvoice |  | routes/AdminRoute.js |
| POST | /admin/send-invoice-to-customer | sendInvoiceToCustomer |  | routes/AdminRoute.js |
| POST | /admin/change-invoice-admin-owner | changeAdminOwnerInvoice |  | routes/AdminRoute.js |
| POST | /admin/mail/invoice-delivery-update | sendInvoiceDeliveryEmail |  | routes/AdminRoute.js |
| POST | /admin/mail/invoice-shipping-update | sendInvoiceShippingEmail |  | routes/AdminRoute.js |
| PUT | /admin/activate-target-cost-for-user/:id | activateTargetCostForUser |  | routes/AdminRoute.js |
| GET | /masters/get-billing-address-by-userid/:userId | getBillingAddressByUserId |  | routes/common/commonMastersRoutes.js |
| GET | /masters/get-all-shipping-address-by-userid/:userId | getAllShippingAddressByUserId |  | routes/common/commonMastersRoutes.js |
| GET | /comman/get-all-users | getAllUsers |  | routes/commonRoute.js |
| GET | /comman/fetch-users-from-same-company/:id | fetchUsersFromSameCompany |  | routes/commonRoute.js |
| GET | /comman/get-admin-users-for-supplier | getAdminUsersForSupplier |  | routes/commonRoute.js |
| POST | /comman/handle-admin-add-address-for-user | handleCommonAddAddressForUser |  | routes/commonRoute.js |
| DELETE | /comman/handle-admin-delete-address-for-user/:id | handleCommonDeleteAddressForUser |  | routes/commonRoute.js |
| POST | /comman/handle-admin-edit-address-for-user | handleCommonEditAddressForUser |  | routes/commonRoute.js |
| GET | /comman/getAddressByUserId/:id | getAddressByUserId |  | routes/commonRoute.js |
| GET | /comman/get-address-by-user-id/:userId | getAddressByUserId |  | routes/commonRoute.js |
| GET | /comman/search-user-by-email | searchUserByEmail |  | routes/commonRoute.js |
| GET | /comman/get-users-followers/:id | getUserFollowers |  | routes/commonRoute.js |
| GET | /masters/get-user-details-by-id/:id | getUserDetailsById |  | routes/user/userMastersRouter.js |
| POST | /masters/update-mobile-number | updateMobileNumber |  | routes/user/userMastersRouter.js |
| GET | /masters/get-admin-emails | getAdminEmails |  | routes/user/userMastersRouter.js |

## User (MAKE (ERP)) - backend logic

- `activateTargetCostForUser` (controllers/admin/index.js)
- `attachUsersToCompany` (controllers/admin/zohoController.js)
- `callBackToSaveEmailTrackingInfo` (controllers/commanController.js)
- `callBackToSaveEmailTrackingInfo` (controllers/user/index.js)
- `changeAdminOwnerInvoice` (controllers/admin/index.js)
- `changeDefaultMeasurmentUnit` (controllers/afterlogin/index.js)
- `changeInvoiceAdminOwner` (controllers/admin/index.js)
- `changeQuoteAdminOwner` (controllers/admin/index.js)
- `changeSalesOrderAdminOwner` (controllers/admin/index.js)
- `checkEmail` (controllers/beforelogin/index.js)
- `checkGenericUser` (Services/QuotationService.js)
- `checkIsAdmin` (controllers/admin/mastersController.js)
- `checkQuotationAccess` (Services/QuotationService.js)
- `createCompany` (controllers/admin/index.js): Code for creating the company details start
- `createInvoice` (controllers/admin/index.js)
- `createSampleQuotationForSelectedPart` (controllers/user/userQuotationController.js)
- `createUser` (controllers/admin/index.js): Code for creating the user details start
- `deleteRole` (controllers/admin/roleController.js)
- `fetchQuotesForRefIdSearch` (controllers/admin/index.js)
- `filterRecipients` (Services/EmailService.js)
- `forgetPassword` (controllers/beforelogin/index.js): forgetPassword
- `getAdminEmails` (controllers/user/UserMasterController.js)
- `getAdminUsers` (controllers/admin/index.js): Code for getting all user detials in the user master start
- `getAllActiveAdminEmails` (utils/utilsFunction.js)
- `getAllActiveAdminWithFlagActivated` (utils/utilsFunction.js)
- `getAllUsers` (controllers/admin/mastersController.js)
- `getMyPermissions` (controllers/admin/roleController.js)
- `getProfileDetails` (controllers/afterlogin/index.js)
- `getUserDetails` (dailyschedular.js)
- `getUserDetails` (Services/QuotationService.js)

## User (MAKE (ERP)) - screens and UI

- `Admin/AllUserListModal/UserListModal.jsx` - shown inside: routes/CreateInstantQuotation/CreateInstantQuotation.jsx, routes/CreateInstantQuotation/CreateInstantQuotationIFrame.jsx
- `Admin/Users/AddSupplierUser.js` - shown inside: App.js
- `Admin/Users/AddUser.js` - shown inside: App.js
- `Admin/Users/AdminUsers.js` - shown inside: App.js
- `Admin/Users/EditAdminUser.js` - shown inside: App.js
- `Admin/Users/SupplierUserMaster.js` - shown inside: App.js
- `Admin/Users/UserMaster.js` - shown inside: App.js
- `api/customer/master/userMasterApi.js` - shown inside: Admin/Users/AddressModal/AddressModal.js, components/AddressModal/AddressModal.js, components/CommanAddressModal/AddressModal.js, components/GenericAddressComponent/GenericAddressComponent.jsx, features/users/user.service.js
- `api/customer/quotation/userQuotationApi.js` - shown inside: Admin/Orders/AdminQuote.js, components/LoggedInModal/SignInModal.jsx
- `components/TargetCostUserModal/TargetCostUserModal.jsx` - shown inside: components/QuoteVersionPriceBox/QuoteVersionPriceBox.jsx, routes/CreateInstantQuotation/CreateInstantQuotation.jsx, routes/CreateInstantQuotation/CreateInstantQuotationIFrame.jsx
- `context/user.context.js`
- `features/users/user.service.js`
- `features/users/user.store.js`
- `utils/actions/userActions.js` - shown inside: App.js, components/DownloadQuotationComponent/DownloadQuotationModal.jsx, components/Header/header.js, components/LoggedInModal/SignInModal.jsx, components/MyOrdersTable/MyOrdersTable.jsx
