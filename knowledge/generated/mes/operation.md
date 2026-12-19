# Operation (MES (shop floor))

Data entity `Operation` in the MES (shop floor) application. Defined in `modules/preci/models/Operation.ts`. 11 fields.

Summary: status can be Todo, InProgress, Blocked, Done. Shown in the UI by: operation-progress (inside App, dev-db-sync-card, dev-publish-card).

## Operation (MES (shop floor)) - fields

| Field | Shown in the UI as | Type | Meaning | Notes |
| --- | --- | --- | --- | --- |
| jobId |  | ObjectId |  | required; links to Job |
| seq |  | Number |  | required |
| workcenter |  | String |  | required |
| kind |  | String |  | required; one of: Milling, Turning, 3DP, VacuumCasting, InjectionMolding, SheetMetal, QA, Outsource, Pack |
| stdTimeMin |  | Number |  |  |
| setupMin |  | Number |  |  |
| programmingMin |  | Number |  |  |
| status | Status | String |  | one of: Todo, InProgress, Blocked, Done |
| outsourced |  | Boolean |  |  |
| vendorId |  | String |  |  |
| params |  | Mixed |  |  |

## Operation (MES (shop floor)) - statuses and allowed values

- kind: Milling, Turning, 3DP, VacuumCasting, InjectionMolding, SheetMetal, QA, Outsource, Pack
- status: Todo, InProgress, Blocked, Done

## Operation (MES (shop floor)) - related entities

Referenced by: Clock, NCR

## Operation (MES (shop floor)) - screens and UI

- `components/admin/operation-progress.tsx` - shown inside: App.tsx, components/admin/dev-db-sync-card.tsx, components/admin/dev-publish-card.tsx
