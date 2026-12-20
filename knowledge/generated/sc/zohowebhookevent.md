# ZohoWebhookEvent (SC (Supply Chain))

Data entity `ZohoWebhookEvent` in the SC (Supply Chain) application. Defined in `model/ZohoWebhookEventModel.js`. 10 fields.

Summary: Supported actions: getZohoIntegrationStatus; registerWebhookEvent; updateWebhookEventState. status can be processing, processed, failed.

## ZohoWebhookEvent (SC (Supply Chain)) - fields

| Field | Shown in the UI as | Type | Meaning | Notes |
| --- | --- | --- | --- | --- |
| eventKey |  | String |  | required |
| eventType |  | String |  | required |
| entityType |  | String |  | required |
| zohoEntityId |  | String |  |  |
| payloadHash |  | String |  | required |
| status |  | String |  | one of: processing, processed, failed |
| errorMessage |  | String |  |  |
| duplicateCount |  | Number |  |  |
| lastSeenAt |  | Date |  |  |
| processedAt |  | Date |  |  |

## ZohoWebhookEvent (SC (Supply Chain)) - status changes

- `registerWebhookEvent` sets status to processing

## ZohoWebhookEvent (SC (Supply Chain)) - statuses and allowed values

- status: processing, processed, failed

## ZohoWebhookEvent (SC (Supply Chain)) - API endpoints

| Method | Path | Handler | Permission | File |
| --- | --- | --- | --- | --- |
| GET | /admin/zoho/status | getZohoIntegrationStatus |  | routes/AdminRoute.js |

## ZohoWebhookEvent (SC (Supply Chain)) - backend logic

- `getZohoIntegrationStatus` (controllers/admin/index.js)
- `registerWebhookEvent` (controllers/webhooks/ZohoWebhookController.js)
- `updateWebhookEventState` (controllers/webhooks/ZohoWebhookController.js)
