# PurchaseOrder (MES (shop floor))

Data entity `PurchaseOrder` in the MES (shop floor) application. Defined in `schemas/purchaseOrder.ts`. 12 fields.

Summary: status can be draft, sent, acknowledged, in_progress, completed, cancelled.

## PurchaseOrder (MES (shop floor)) - fields

| Field | Shown in the UI as | Type | Meaning | Notes |
| --- | --- | --- | --- | --- |
| poNumber |  | String |  | required |
| supplierId |  | String |  | required; links to Supplier |
| projectId | Project, Job ID | ObjectId |  | links to Project |
| status | Status | String |  | required; one of: draft, sent, acknowledged, in_progress, completed, cancelled |
| totalAmount |  | Number |  |  |
| dueDate | Due, Due Date | Date |  |  |
| notes | Notes, Country | String |  |  |
| items |  | lineItemSchema[] |  |  |
| lineItems |  | lineItemSchema[] |  |  |
| zohoPoId |  | String |  |  |
| zohoSyncStatus |  | String |  | one of: pending, synced, failed |
| createdBy |  | ObjectId |  | links to User |

## PurchaseOrder (MES (shop floor)) - statuses and allowed values

- status: draft, sent, acknowledged, in_progress, completed, cancelled
- zohoSyncStatus: pending, synced, failed
