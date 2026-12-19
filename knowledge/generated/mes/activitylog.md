# ActivityLog (MES (shop floor))

Data entity `ActivityLog` in the MES (shop floor) application. Defined in `modules/preci/middleware/activityLog.ts`. 6 fields.

Summary: Supported actions: Build the Mongo filter for the paginated NCRs grid, mirroring the page.

## ActivityLog (MES (shop floor)) - fields

| Field | Shown in the UI as | Type | Meaning | Notes |
| --- | --- | --- | --- | --- |
| who |  | String |  | required |
| action |  | String |  | required |
| entity |  | String |  | required |
| entityId |  | String |  |  |
| before |  | Mixed |  |  |
| after |  | Mixed |  |  |

## ActivityLog (MES (shop floor)) - backend logic

- `buildNcrsListFilter` (modules/preci/routes/qms.ncrs.ts): Build the Mongo filter for the paginated NCRs grid, mirroring the page's current client-side filters + free-text search (same fields, same semantics).
