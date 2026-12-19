# SignInModal screen (MAKE (ERP))

User interface file `components/LoggedInModal/SignInModal.jsx` in the MAKE (ERP) application.
Shown inside: header, CreateInstantQuotation, CreateInstantQuotationIFrame.
Works with data: User.

## SignInModal screen (MAKE (ERP)) - buttons and actions

- **Click here** (handler `triggerSetPassword`): calls POST /resendForgotEmail -> backend `sendResetPsswordEmail` (routes/UserRoute.js): saves changes to User; sends an email
- **Resend OTP** (handler `triggerOTP`): opens a dialog or panel (showOtp); calls POST /login/otp -> backend `loginOTP` (routes/UserRoute.js): sends an email
- **Set password** (handler `triggerSetPassword`): calls POST /resendForgotEmail -> backend `sendResetPsswordEmail` (routes/UserRoute.js): saves changes to User; sends an email
- **Login via OTP** (handler `triggerOTP`): opens a dialog or panel (showOtp); calls POST /login/otp -> backend `loginOTP` (routes/UserRoute.js): sends an email
- **Submit**
- **Submitt**

## SignInModal screen (MAKE (ERP)) - fields and columns

- Enter OTP = `exampleInputPassword1`

## SignInModal screen (MAKE (ERP)) - data loaded

- GET /get-company-info/:param
