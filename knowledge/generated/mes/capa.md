# CAPA (MES (shop floor))

Data entity `CAPA` in the MES (shop floor) application. Defined in `schemas/capa.ts`. 20 fields.

Summary: type can be corrective, preventive, both. priority can be low, medium, high, critical. status can be open, in_progress, verification, closed, cancelled. Shown in the UI by: capa-detail-page; capas-page.

## CAPA (MES (shop floor)) - fields

| Field | Shown in the UI as | Type | Meaning | Notes |
| --- | --- | --- | --- | --- |
| capaNumber | CAPA # | String |  | required |
| ncrId |  | ObjectId |  | links to NonConformance |
| isStandalone |  | Boolean |  | required |
| title | Title | String |  | required |
| type | Type | String |  | required; one of: corrective, preventive, both |
| priority | Priority | String |  | required; one of: low, medium, high, critical |
| status | Status | String |  | required; one of: open, in_progress, verification, closed, cancelled |
| description | Description | String |  | required |
| rootCause |  | String |  | required |
| proposedAction |  | String |  | required |
| responsiblePerson |  | ObjectId |  | required; links to User |
| targetDate | Target | Date |  | required |
| completionDate |  | Date |  |  |
| verification |  | String |  | required |
| verifiedBy |  | ObjectId |  | links to User |
| verificationDate |  | Date |  |  |
| effectiveness |  | String |  | one of: effective, ineffective, pending |
| cost |  | Number |  |  |
| attachments |  | array |  |  |
| createdBy |  | ObjectId |  | links to User |

## CAPA (MES (shop floor)) - statuses and allowed values

- type: corrective, preventive, both
- priority: low, medium, high, critical
- status: open, in_progress, verification, closed, cancelled
- effectiveness: effective, ineffective, pending

## CAPA (MES (shop floor)) - related entities

Referenced by: NonConformance

## CAPA (MES (shop floor)) - API endpoints

| Method | Path | Handler | Permission | File |
| --- | --- | --- | --- | --- |
| GET | /ncr-capa/capas | inline |  | modules/preci/routes/ncr-capa.ts |
| GET | /ncr-capa/capas/:id | inline |  | modules/preci/routes/ncr-capa.ts |
| POST | /ncr-capa/capas | inline |  | modules/preci/routes/ncr-capa.ts |
| PATCH | /ncr-capa/capas/:id | inline |  | modules/preci/routes/ncr-capa.ts |

## CAPA (MES (shop floor)) - screens and UI

- `pages/capa-detail-page.tsx`
- `pages/capas-page.tsx`
