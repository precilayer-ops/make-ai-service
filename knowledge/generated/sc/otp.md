# Otp (SC (Supply Chain))

Data entity `Otp` in the SC (Supply Chain) application. Defined in `model/OtpModel.js`. 3 fields.

Summary: Supported actions: verifyOTP.

## Otp (SC (Supply Chain)) - fields

| Field | Shown in the UI as | Type | Meaning | Notes |
| --- | --- | --- | --- | --- |
| supplierUserId |  | Types |  | required; links to SupplierUser |
| isDeleted |  | Boolean |  |  |
| code |  | String |  |  |

## Otp (SC (Supply Chain)) - API endpoints

| Method | Path | Handler | Permission | File |
| --- | --- | --- | --- | --- |
| POST | /login/otp | loginOTP |  | routes/UserRoute.js |
| POST | /login/verify-otp | verifyOTP |  | routes/UserRoute.js |

## Otp (SC (Supply Chain)) - backend logic

- `verifyOTP` (controllers/beforeLogin/index.js)
