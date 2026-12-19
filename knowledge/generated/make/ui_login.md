# login screen (MAKE (ERP))

User interface file `routes/Login/login.js` in the MAKE (ERP) application.
Shown inside: App.
Works with data: User.

## login screen (MAKE (ERP)) - buttons and actions

- **Click here** (handler `triggerSetPassword`): calls POST /resendForgotEmail -> backend `sendResetPsswordEmail` (routes/UserRoute.js): saves changes to User; sends an email
- **Resend OTP** (handler `triggerOTP`): opens a dialog or panel (showOtp); calls POST /login/otp -> backend `loginOTP` (routes/UserRoute.js): sends an email
- **Login via OTP** (handler `triggerOTP`): opens a dialog or panel (showOtp); calls POST /login/otp -> backend `loginOTP` (routes/UserRoute.js): sends an email
- **Terms of Services**

## login screen (MAKE (ERP)) - fields and columns

- Email = `exampleInputEmail1`
- Enter OTP = `exampleInputPassword1`
