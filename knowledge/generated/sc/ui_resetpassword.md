# ResetPassword screen (SC (Supply Chain))

User interface file `routes/ResetPassword/ResetPassword.jsx` in the SC (Supply Chain) application.
Page route: `/:id/verifyEmail/`.
Shown inside: App.
Works with data: SupplierUser.

## ResetPassword screen (SC (Supply Chain)) - buttons and actions

- **Update Password** (handler `handleSubmit`): goes to page /dashboard; calls POST /forgetPassword -> backend `forgetPassword` (routes/UserRoute.js): saves changes to SupplierUser; shows: "New password does not match with your confirm password!"; "Password reset "

## ResetPassword screen (SC (Supply Chain)) - fields and columns

- New Password = `exampleInputEmail1`
