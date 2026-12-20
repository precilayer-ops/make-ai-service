# profile screen (MAKE (ERP))

User interface file `routes/Profile/profile.js` in the MAKE (ERP) application.
Shown inside: App.
Works with data: Address, User, billingAddress.

## profile screen (MAKE (ERP)) - buttons and actions

- **Add Card** (handler `onFinish`): calls GET /customer/payment-methods -> backend `getUserpaymentData` (routes/UserRoute.js)
- **User Name Edit** (handler `handleUserNameEdit`): calls PUT /change/user-name -> backend `updateUserName` (routes/UserRoute.js): saves changes to User; shows: "Something went wrong"
- **Remove** (handler `deleteData`): calls DELETE /deleteAddress -> backend `deleteAddress` (routes/UserRoute.js): deletes Address; shows: "Address deleted successfully"; "Something went wrong"
- **Remove** (handler `deleteBilllingAddress`): calls DELETE /api/v2/common/masters/delete-billing-address/:param -> backend `deleteBillingAddressById` (routes/common/commonMastersRoutes.js): deletes billingAddress; shows: "Billing address deleted"
- **Add Payment Method** (handler `handleAddPaymentMethod`): opens a dialog or panel (showPaymentModal); calls GET /customer/create/payment-method -> backend `getSetupIntent` (routes/UserRoute.js); shows: "Error adding payment method"
- **Remove** (handler `handleRemovePayment`): calls DELETE /customer/payment-method/:param -> backend `removePaymentMethod` (routes/UserRoute.js); calls GET /customer/payment-methods -> backend `getUserpaymentData` (routes/UserRoute.js); shows: "Error removing payment method"
- **Change Password** (handler `handleSubmit`): calls GET /company; shows: "Password changed successfully"
- **Send Reset Password Link** (handler `triggerSetPassword`): calls POST /resendForgotEmail -> backend `sendResetPsswordEmail` (routes/UserRoute.js): saves changes to User; sends an email; shows: "Reset password link sent to your email successfully"

## profile screen (MAKE (ERP)) - data loaded

- GET /getAddress
- GET /getAllAddress
- GET /api/v2/common/masters/get-billing-address-by-id/:param
- GET /profile
- GET /customer/create/payment-method
- GET /api/v2/common/masters/get-billing-address-by-userid/:param
- GET /customer/payment-methods
