# Login screen (SC (Supply Chain))

User interface file `routes/Login/Login.jsx` in the SC (Supply Chain) application.
Shown inside: App.
Works with data: SupplierUser.

## Login screen (SC (Supply Chain)) - buttons and actions

- **Forgot Password ? Click here** (handler `triggerSetPassword`): calls POST /resendForgotEmail -> backend `sendResetPsswordEmail` (routes/UserRoute.js): saves changes to SupplierUser; sends an email
- **Resend OTP** (handler `triggerOTP`): opens a dialog or panel (showOtp); calls POST /login/otp -> backend `loginOTP` (routes/UserRoute.js): sends an email
- **Login via OTP** (handler `triggerOTP`): opens a dialog or panel (showOtp); calls POST /login/otp -> backend `loginOTP` (routes/UserRoute.js): sends an email

## Login screen (SC (Supply Chain)) - fields and columns

- Not your email ? Click here = `exampleInputEmail1`
- Enter OTP = `exampleInputPassword1`

## Login screen (SC (Supply Chain)) - data loaded

- GET /common/get-supplier-data-by-userid/:param
- GET /api/v2/common/masters/organization
