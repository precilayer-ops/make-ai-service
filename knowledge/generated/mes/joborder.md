# JobOrder (MES (shop floor))

Data entity `JobOrder` in the MES (shop floor) application. Defined in `schemas/jobOrder.ts`. 23 fields.

Summary: priority can be low, normal, high, urgent. status can be pending, on_hold, scheduled, in_production, quality_hold, completed, shipped, cancelled.

## JobOrder (MES (shop floor)) - fields

| Field | Shown in the UI as | Type | Meaning | Notes |
| --- | --- | --- | --- | --- |
| jobNumber |  | String |  | required |
| salesOrderId |  | ObjectId |  | links to SalesOrder |
| quoteId |  | ObjectId |  | links to Quote |
| customerId | Customer | String |  | required |
| customerPONumber |  | String |  |  |
| itemId |  | ObjectId |  | required; links to Part |
| quantity | Quantity * | Number |  | required |
| unitPrice |  | Number |  |  |
| totalPrice |  | Number |  |  |
| dueDate | Due, Due Date | Date |  |  |
| priority | Priority | String |  | one of: low, normal, high, urgent |
| status | Status | String |  | required; one of: pending, on_hold, scheduled, in_production, quality_hold, completed, shipped, cancelled |
| assignedTo | Assigned To | ObjectId |  | links to User |
| workOrderNumber |  | String |  |  |
| notes | Notes, Country | String |  |  |
| estimatedCost | Estimated Cost ($) | Number |  |  |
| actualCost |  | Number |  |  |
| estimatedHours |  | Number |  |  |
| actualHours |  | Number |  |  |
| requiresFAI |  | Boolean |  |  |
| requiresInspection |  | Boolean |  |  |
| qualityStatus |  | String |  | one of: pending, passed, failed, waived |
| createdBy |  | ObjectId |  | links to User |

## JobOrder (MES (shop floor)) - statuses and allowed values

- priority: low, normal, high, urgent
- status: pending, on_hold, scheduled, in_production, quality_hold, completed, shipped, cancelled
- qualityStatus: pending, passed, failed, waived

## JobOrder (MES (shop floor)) - related entities

Referenced by: ProductionTask
