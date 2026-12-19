# Otp (MAKE (ERP))

Data entity `Otp` in the MAKE (ERP) application. Defined in `models/OtpModel.js`. 3 fields.

Summary: Supported actions: verifyOTP.

## Otp (MAKE (ERP)) - fields

| Field | Shown in the UI as | Type | Meaning | Notes |
| --- | --- | --- | --- | --- |
| userId |  | Types |  | required; links to User |
| isDeleted |  | Boolean |  |  |
| code |  | String |  |  |

## Otp (MAKE (ERP)) - API endpoints

| Method | Path | Handler | Permission | File |
| --- | --- | --- | --- | --- |
| POST | /login/otp | loginOTP |  | routes/UserRoute.js |
| POST | /login/verify-otp | verifyOTP |  | routes/UserRoute.js |

## Otp (MAKE (ERP)) - backend logic

- `verifyOTP` (controllers/beforelogin/index.js)
