# Clock (MES (shop floor))

Data entity `Clock` in the MES (shop floor) application. Defined in `modules/preci/models/Clock.ts`. 9 fields.

Summary: no endpoints or screens were linked to this entity.

## Clock (MES (shop floor)) - fields

| Field | Shown in the UI as | Type | Meaning | Notes |
| --- | --- | --- | --- | --- |
| jobId |  | ObjectId |  | required; links to Job |
| operationId |  | ObjectId |  | links to Operation |
| operationSeq |  | Number |  |  |
| userId |  | String |  | required |
| startAt |  | Date |  | required |
| stopAt |  | Date |  |  |
| goodQty |  | Number |  |  |
| scrapQty |  | Number |  |  |
| reasonCode |  | String |  |  |
