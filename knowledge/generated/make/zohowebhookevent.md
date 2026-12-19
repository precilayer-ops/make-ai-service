# ZohoWebhookEvent (MAKE (ERP))

Data entity `ZohoWebhookEvent` in the MAKE (ERP) application. Defined in `models/ZohoWebhookEventModel.js`. 10 fields.

Summary: Supported actions: ======================================================================; registerWebhookEvent; updateWebhookEventState. status can be processing, processed, failed.

## ZohoWebhookEvent (MAKE (ERP)) - fields

| Field | Shown in the UI as | Type | Meaning | Notes |
| --- | --- | --- | --- | --- |
| eventKey |  | String |  | required |
| eventType |  | String |  | required |
| entityType |  | String |  | required |
| zohoEntityId |  | String |  |  |
| payloadHash |  | String |  | required |
| status | Status, Admin Status: | String |  | one of: processing, processed, failed |
| errorMessage |  | String |  |  |
| duplicateCount |  | Number |  |  |
| lastSeenAt |  | Date |  |  |
| processedAt |  | Date |  |  |

## ZohoWebhookEvent (MAKE (ERP)) - status changes

- `registerWebhookEvent` sets status to processing

## ZohoWebhookEvent (MAKE (ERP)) - statuses and allowed values

- status: processing, processed, failed

## ZohoWebhookEvent (MAKE (ERP)) - API endpoints

| Method | Path | Handler | Permission | File |
| --- | --- | --- | --- | --- |
| GET | /api/v2/admin/zoho/status | getZohoIntegrationStatus |  | routes/admin/AdminV2Route.js |

## ZohoWebhookEvent (MAKE (ERP)) - backend logic

- `getZohoIntegrationStatus` (controllers/admin/zohoController.js): ============================================================================= ZOHO INTEGRATION STATUS & DEFAULTS =============================================================================
- `registerWebhookEvent` (controllers/webhooks/ZohoWebhookController.js)
- `updateWebhookEventState` (controllers/webhooks/ZohoWebhookController.js)
