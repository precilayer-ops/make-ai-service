# SupplierUser (SC (Supply Chain))

Data entity `SupplierUser` in the SC (Supply Chain) application. Defined in `model/SupplierUserModel.js`. 12 fields.

Summary: Supported actions: checkEmail; createSupplierUser; forgetPassword; getAllSupplierUserForFirebase; getAllSupplierUsers; getSupplierDataByUserId; getSupplierUserById; getUserByEmail.

## SupplierUser (SC (Supply Chain)) - fields

| Field | Shown in the UI as | Type | Meaning | Notes |
| --- | --- | --- | --- | --- |
| firstName |  | String |  | required |
| lastName |  | String |  |  |
| email |  | String |  | required |
| password |  | String |  | required |
| token |  | String |  |  |
| isVerified |  | Boolean |  |  |
| userType |  | String |  | required; one of: user, admin |
| role |  | String |  | required; one of: general, admin |
| accountStatus |  | String |  | required; one of: Active, Inactive |
| supplierId |  | Types |  | required; links to SupplierCompany |
| phoneNumber |  | String |  |  |
| resetPassId |  | String |  |  |

## SupplierUser (SC (Supply Chain)) - statuses and allowed values

- userType: user, admin
- role: general, admin
- accountStatus: Active, Inactive

## SupplierUser (SC (Supply Chain)) - related entities

Referenced by: Otp

## SupplierUser (SC (Supply Chain)) - API endpoints

| Method | Path | Handler | Permission | File |
| --- | --- | --- | --- | --- |
| POST | /admin/create-supplier-user | createSupplierUser |  | routes/AdminRoute.js |
| PUT | /admin/update-supplier-user | updateSupplierUser |  | routes/AdminRoute.js |
| GET | /admin/get-all-supplier-users | getAllSupplierUsers |  | routes/AdminRoute.js |
| GET | /admin/get-supplier-user-by-id/:id | getSupplierUserById |  | routes/AdminRoute.js |
| GET | /admin/send-offer-to-supplier/:id | sendOfferToSupplier |  | routes/AdminRoute.js |
| POST | /admin/send-email-confirmation | sendEmailForPurchaseOrder |  | routes/AdminRoute.js |
| GET | /common/user-details-by-email/:email | getUserByEmail |  | routes/CommonRoute.js |
| GET | /common/get-all-supplier-users-for-firebase | getAllSupplierUserForFirebase |  | routes/CommonRoute.js |
| GET | /common/get-supplier-data-by-userid/:id | getSupplierDataByUserId |  | routes/CommonRoute.js |
| POST | /create-supplier-user | createSupplierUser |  | routes/SupplierAdminRoute.js |
| POST | /check-email | checkEmail |  | routes/UserRoute.js |
| POST | /resendForgotEmail | sendResetPsswordEmail |  | routes/UserRoute.js |
| POST | /login/otp | loginOTP |  | routes/UserRoute.js |
| POST | /login/password | loginPassword |  | routes/UserRoute.js |
| POST | /login/verify-otp | verifyOTP |  | routes/UserRoute.js |
| POST | /forgetPassword | forgetPassword |  | routes/UserRoute.js |

## SupplierUser (SC (Supply Chain)) - backend logic

- `checkEmail` (controllers/beforeLogin/index.js)
- `createSupplierUser` (controllers/admin/index.js)
- `forgetPassword` (controllers/beforeLogin/index.js)
- `getAllSupplierUserForFirebase` (controllers/common/index.js)
- `getAllSupplierUsers` (controllers/admin/index.js)
- `getSupplierDataByUserId` (controllers/common/index.js)
- `getSupplierUserById` (controllers/admin/index.js)
- `getUserByEmail` (controllers/common/index.js)
- `loginOTP` (controllers/beforeLogin/index.js)
- `loginPassword` (controllers/beforeLogin/index.js)
- `sendEmailForPurchaseOrder` (controllers/admin/index.js)
- `sendOfferToSupplier` (controllers/admin/index.js)
- `sendResetPsswordEmail` (controllers/beforeLogin/index.js)
- `updateSupplierUser` (controllers/admin/index.js)
- `verifyOTP` (controllers/beforeLogin/index.js)
