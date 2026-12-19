# ShipSagarWebhookEvent (MAKE (ERP))

Data entity `ShipSagarWebhookEvent` in the MAKE (ERP) application. Defined in `models/ShipSagarWebhookEventModel.js`. 5 fields.

Summary: Supported actions: handleTrackingUpdated. status can be processing, processed, failed.

## ShipSagarWebhookEvent (MAKE (ERP)) - fields

| Field | Shown in the UI as | Type | Meaning | Notes |
| --- | --- | --- | --- | --- |
| trackingNo |  | String |  | required |
| payload |  | Mixed |  | required |
| status | Status, Admin Status: | String |  | one of: processing, processed, failed |
| errorMessage |  | String |  |  |
| processedAt |  | Date |  |  |

## ShipSagarWebhookEvent (MAKE (ERP)) - status changes

- `handleTrackingUpdated` sets status to processing / processed / failed

## ShipSagarWebhookEvent (MAKE (ERP)) - statuses and allowed values

- status: processing, processed, failed

## ShipSagarWebhookEvent (MAKE (ERP)) - API endpoints

| Method | Path | Handler | Permission | File |
| --- | --- | --- | --- | --- |
| POST | /webhooks/shipsagar/tracking-updated | handleTrackingUpdated |  | routes/webhooks.js |

## ShipSagarWebhookEvent (MAKE (ERP)) - backend logic

- `handleTrackingUpdated` (controllers/webhooks/ShipSagarWebhookController.js)
