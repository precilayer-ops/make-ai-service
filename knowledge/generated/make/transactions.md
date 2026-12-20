# transactions (MAKE (ERP))

Data entity `transactions` in the MAKE (ERP) application. Defined in `models/TransactionModel.js`. 6 fields.

Summary: Supported actions: callBackToSaveEmailTrackingInfo; handleShippingCharge; showPricingAccordingToCurrency; submitRaiseIssue.

## transactions (MAKE (ERP)) - fields

| Field | Shown in the UI as | Type | Meaning | Notes |
| --- | --- | --- | --- | --- |
| orderId |  | ObjectId |  | required; links to quotes |
| status | Status, Admin Status: | String |  | required |
| customer | Select Customer | String |  | required |
| paymentMethod |  | String |  | required |
| amount |  | Number |  | required |
| amountReceived |  | Number |  | required |

## transactions (MAKE (ERP)) - status changes

- `callBackToSaveEmailTrackingInfo` sets status to succeed / refunded (only when status is succeeded)

## transactions (MAKE (ERP)) - related entities

Referenced by: checkout

## transactions (MAKE (ERP)) - API endpoints

| Method | Path | Handler | Permission | File |
| --- | --- | --- | --- | --- |
| POST | /submitRaiseIssue | submitRaiseIssue |  | routes/UserRoute.js |

## transactions (MAKE (ERP)) - backend logic

- `callBackToSaveEmailTrackingInfo` (controllers/commanController.js)
- `callBackToSaveEmailTrackingInfo` (controllers/user/index.js)
- `handleShippingCharge` (controllers/user/index.js)
- `showPricingAccordingToCurrency` (controllers/user/index.js)
- `submitRaiseIssue` (controllers/afterlogin/index.js)
