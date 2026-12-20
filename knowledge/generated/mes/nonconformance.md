# NonConformance (MES (shop floor))

Data entity `NonConformance` in the MES (shop floor) application. Defined in `schemas/nonConformance.ts`. 21 fields.

Summary: type can be internal, supplier, customer. status can be open, investigating, action_pending, closed.

## NonConformance (MES (shop floor)) - fields

| Field | Shown in the UI as | Type | Meaning | Notes |
| --- | --- | --- | --- | --- |
| ncrNumber | NCR # | String |  | required |
| jobOrderId |  | ObjectId |  | links to pl_job_order |
| itemId |  | ObjectId |  | links to Part |
| supplierId |  | ObjectId |  | links to Supplier |
| reportedBy |  | ObjectId |  | links to User |
| reportedDate | Reported | Date |  | required |
| type | Type | String |  | required; one of: internal, supplier, customer |
| severity | Severity | String |  | required; one of: minor, major, critical |
| status | Status | String |  | required; one of: open, investigating, action_pending, closed |
| description | Description | String |  | required |
| rootCause |  | String |  |  |
| containmentAction |  | String |  |  |
| correctiveAction |  | String |  |  |
| preventiveAction |  | String |  |  |
| responsiblePerson |  | ObjectId |  | links to User |
| dueDate | Due, Due Date | Date |  |  |
| closedDate | Closed | Date |  |  |
| verification |  | String |  |  |
| cost |  | Number |  |  |
| attachments |  | array |  |  |
| capaId |  | ObjectId |  | links to CAPA |

## NonConformance (MES (shop floor)) - statuses and allowed values

- type: internal, supplier, customer
- severity: minor, major, critical
- status: open, investigating, action_pending, closed

## NonConformance (MES (shop floor)) - related entities

Referenced by: CAPA
