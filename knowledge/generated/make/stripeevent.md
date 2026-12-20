# StripeEvent (MAKE (ERP))

Data entity `StripeEvent` in the MAKE (ERP) application. Defined in `models/StripeEventsModel.js`. 9 fields.

Summary: Supported actions: callBackToSaveEmailTrackingInfo.

## StripeEvent (MAKE (ERP)) - fields

| Field | Shown in the UI as | Type | Meaning | Notes |
| --- | --- | --- | --- | --- |
| eventId |  | String |  |  |
| eventType |  | String |  |  |
| status | Status, Admin Status: | String |  |  |
| customerId |  | String |  |  |
| amount |  | Number |  |  |
| paymentMethodId |  | String |  |  |
| amountReceived |  | Number |  |  |
| metadata |  | Object |  |  |
| createdAt |  | Date |  |  |

## StripeEvent (MAKE (ERP)) - status changes

- `callBackToSaveEmailTrackingInfo` sets status to succeed / refunded (only when status is succeeded)

## StripeEvent (MAKE (ERP)) - backend logic

- `callBackToSaveEmailTrackingInfo` (controllers/user/index.js)
