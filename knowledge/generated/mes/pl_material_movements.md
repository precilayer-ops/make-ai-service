# pl_material_movements (MES (shop floor))

Data entity `pl_material_movements` in the MES (shop floor) application. Defined in `modules/preci/models/MaterialMovement.ts`. 43 fields.

Summary: Supported actions: Build the Mongo filter for the paginated list; cast; ids; Idempotently recompute a source Outward challan's per-line `qtyReturne; Validate that returning `newReturnLines` against `sourceId` will not p. type can be Inward, Outward.

## pl_material_movements (MES (shop floor)) - fields

| Field | Shown in the UI as | Type | Meaning | Notes |
| --- | --- | --- | --- | --- |
| movementId |  | String |  | required |
| type | Type | String |  | required; one of: Inward, Outward |
| date | Date | Date |  | required |
| lineItems |  | LineItemSchema[] |  |  |
| projectId | Project, Job ID | String |  |  |
| jobId |  | String |  |  |
| description | Description | String |  |  |
| quantity | Quantity * | Number |  |  |
| unit | Unit of Measure | String |  |  |
| location |  | String |  |  |
| partyName |  | String |  |  |
| partyContact |  | String |  |  |
| courierName |  | String |  |  |
| trackingNumber | Tracking # | String |  |  |
| awbNumber |  | String |  |  |
| vehicleNumber |  | String |  |  |
| driverName |  | String |  |  |
| driverContact |  | String |  |  |
| receivedFrom |  | String |  |  |
| dispatchedTo |  | String |  |  |
| receivedBy |  | String |  |  |
| handedOverBy |  | String |  |  |
| notes | Notes, Country | String |  |  |
| poNumber |  | String |  |  |
| returnable |  | Boolean |  |  |
| expectedReturnDate |  | Date |  |  |
| returnStatus |  | String |  | one of: Open, Partially Received, Fully Received |
| sourceMovementRef |  | ObjectId |  | links to pl_material_movements |
| sourceMovementId |  | String |  |  |
| activityLog |  | ActivityLogSchema[] |  |  |
| needsReceivingInspection |  | Boolean |  |  |
| inspectionStatus |  | String |  | one of: Not Required, Pending, Accepted, Rejected |
| inspectionDecision |  | String |  |  |
| inspectionNotes |  | String |  |  |
| inspectedBy |  | String |  |  |
| inspectedAt |  | Date |  |  |
| inspectionDocuments |  | new[] |  |  |
| isArchived |  | Boolean |  |  |
| archivedAt |  | Date |  |  |
| archivedBy |  | String |  |  |
| archiveReason |  | String |  |  |
| createdBy |  | String |  |  |
| updatedBy |  | String |  |  |

## pl_material_movements (MES (shop floor)) - statuses and allowed values

- type: Inward, Outward
- returnStatus: Open, Partially Received, Fully Received
- inspectionStatus: Not Required, Pending, Accepted, Rejected

## pl_material_movements (MES (shop floor)) - related entities

Referenced by: pl_material_movements

## pl_material_movements (MES (shop floor)) - backend logic

- `buildMovementsListFilter` (modules/preci/routes/materialMovements.ts): Build the Mongo filter for the paginated list. Mirrors the page's client-side tab + search logic exactly so server-side results match what the user saw before.
- `cast` (modules/preci/routes/materialMovements.cursor.test.ts)
- `ids` (modules/preci/routes/materialMovements.cursor.test.ts)
- `recomputeSourceReturns` (modules/preci/routes/materialMovements.ts): Idempotently recompute a source Outward challan's per-line `qtyReturned` and overall `returnStatus` from ALL linked return Inwards. Safe to call after a return is created, edited, or deleted — it always reflects the curr
- `validateReturnAgainstSource` (modules/preci/routes/materialMovements.ts): Validate that returning `newReturnLines` against `sourceId` will not push any source line's cumulative returned qty (across ALL linked return Inwards, excluding `excludeReturnId`) beyond what was originally sent. Aggrega
