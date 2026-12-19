# pl_rfq (MES (shop floor))

Data entity `pl_rfq` in the MES (shop floor) application. Defined in `modules/preci/models/RFQ.ts`. 26 fields.

Summary: Supported actions: addQuote; awardRFQ; cancelRFQ; closeRFQ; createRFQ; generateRQId; getRFQById; getRFQs. type can be RM, Outsource. status can be Draft, Issued, Responses Received, Partially Awarded, Fully Awarded, PO Created, Closed, Cancelled.

## pl_rfq (MES (shop floor)) - fields

| Field | Shown in the UI as | Type | Meaning | Notes |
| --- | --- | --- | --- | --- |
| rqId |  | String |  | required |
| projectId | Project, Job ID | String |  | required |
| jobKey | Job | String |  |  |
| partLineId |  | String |  |  |
| type | Type | String |  | required; one of: RM, Outsource |
| title | Title | String |  | required |
| needByDate |  | Date |  |  |
| currency |  | String |  |  |
| incoterms | Incoterms | String |  |  |
| notes | Notes, Country | String |  |  |
| suppliers |  | array |  |  |
| status | Status | String |  | one of: Draft, Issued, Responses Received, Partially Awarded, Fully Awarded, PO Created, Closed, Cancelled |
| attachments |  | array |  |  |
| lines |  | array |  |  |
| quotes |  | array |  |  |
| linkedPOs |  | array |  |  |
| rev |  | Number |  |  |
| cancelReason |  | String |  |  |
| cancelledAt |  | Date |  |  |
| cancelledBy |  | String |  |  |
| issuedAt |  | Date |  |  |
| issuedBy |  | String |  |  |
| createdBy |  | String |  | required |
| updatedBy |  | String |  |  |
| internalComments |  | array |  |  |
| changelog |  | array |  |  |

## pl_rfq (MES (shop floor)) - status changes

- `addQuote` sets status to Responses Received / Responded (only when status is Issued / Responses Received / Invited)
- `awardRFQ` sets status to Awarded (only when status is Responses Received / Partially Awarded / Fully Awarded)
- `cancelRFQ` sets status to Cancelled
- `closeRFQ` sets status to Closed (only when status is PO Created)
- `createRFQ` sets status to Draft
- `issueRFQ` sets status to Issued
- `linkPO` sets status to PO Created (only when status is Partially Awarded / Fully Awarded)
- `reissueRFQ` sets status to Issued (only when status is Issued / Responses Received)

## pl_rfq (MES (shop floor)) - statuses and allowed values

- type: RM, Outsource
- status: Draft, Issued, Responses Received, Partially Awarded, Fully Awarded, PO Created, Closed, Cancelled

## pl_rfq (MES (shop floor)) - API endpoints

| Method | Path | Handler | Permission | File |
| --- | --- | --- | --- | --- |
| POST | / | createRFQ |  | modules/preci/routes/rfq.ts |
| GET | / | getRFQs |  | modules/preci/routes/rfq.ts |
| GET | /:id | getRFQById |  | modules/preci/routes/rfq.ts |
| PUT | /:id | updateRFQ |  | modules/preci/routes/rfq.ts |
| POST | /:id/issue | issueRFQ |  | modules/preci/routes/rfq.ts |
| POST | /:id/reissue | reissueRFQ |  | modules/preci/routes/rfq.ts |
| POST | /:id/quote | addQuote |  | modules/preci/routes/rfq.ts |
| POST | /:id/award | awardRFQ |  | modules/preci/routes/rfq.ts |
| POST | /:id/link-po | linkPO |  | modules/preci/routes/rfq.ts |
| POST | /:id/cancel | cancelRFQ |  | modules/preci/routes/rfq.ts |
| POST | /:id/close | closeRFQ |  | modules/preci/routes/rfq.ts |

## pl_rfq (MES (shop floor)) - backend logic

- `addQuote` (modules/preci/controllers/rfqController.ts)
- `awardRFQ` (modules/preci/controllers/rfqController.ts)
- `cancelRFQ` (modules/preci/controllers/rfqController.ts)
- `closeRFQ` (modules/preci/controllers/rfqController.ts)
- `createRFQ` (modules/preci/controllers/rfqController.ts)
- `generateRQId` (modules/preci/services/rfqService.ts)
- `getRFQById` (modules/preci/controllers/rfqController.ts)
- `getRFQs` (modules/preci/controllers/rfqController.ts)
- `issueRFQ` (modules/preci/controllers/rfqController.ts)
- `linkPO` (modules/preci/controllers/rfqController.ts)
- `reissueRFQ` (modules/preci/controllers/rfqController.ts)
- `updateRFQ` (modules/preci/controllers/rfqController.ts)
