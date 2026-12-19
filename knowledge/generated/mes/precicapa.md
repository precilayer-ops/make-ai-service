# PreciCAPA (MES (shop floor))

Data entity `PreciCAPA` in the MES (shop floor) application. Defined in `modules/preci/models/CAPA.ts`. 20 fields.

Summary: Supported actions: userInfo. status can be open, investigating, implemented, verifying, closed, cancelled.

## PreciCAPA (MES (shop floor)) - fields

| Field | Shown in the UI as | Type | Meaning | Notes |
| --- | --- | --- | --- | --- |
| capaNumber | CAPA # | String |  |  |
| title | Title | String |  | required |
| description | Description | String |  |  |
| ncrIds |  | array |  | links to NCR |
| rootCause |  | String |  |  |
| correctiveAction |  | String |  |  |
| preventiveAction |  | String |  |  |
| targetDate | Target | Date |  |  |
| effectivenessVerificationDate |  | Date |  |  |
| effectivenessVerificationNotes |  | String |  |  |
| effectivenessVerified |  | Boolean |  |  |
| severity | Severity | String |  | one of: Minor, Major, Critical |
| status | Status | String |  | required; one of: open, investigating, implemented, verifying, closed, cancelled |
| ownerId |  | ObjectId |  | links to User |
| createdById |  | ObjectId |  | links to User |
| approvers |  | ApproverSchema[] |  |  |
| signedOffById |  | ObjectId |  | links to User |
| signedOffAt |  | Date |  |  |
| closedDate | Closed | Date |  |  |
| auditTrail |  | AuditEntrySchema[] |  |  |

## PreciCAPA (MES (shop floor)) - status changes

- `userInfo` sets status to closed (only when status is closed)

## PreciCAPA (MES (shop floor)) - statuses and allowed values

- severity: Minor, Major, Critical
- status: open, investigating, implemented, verifying, closed, cancelled

## PreciCAPA (MES (shop floor)) - related entities

Referenced by: NCR

## PreciCAPA (MES (shop floor)) - backend logic

- `userInfo` (modules/preci/routes/qms.capas.ts)
