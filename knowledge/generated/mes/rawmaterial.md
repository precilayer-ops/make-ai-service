# RawMaterial (MES (shop floor))

Data entity `RawMaterial` in the MES (shop floor) application. Defined in `modules/preci/models/RawMaterial.ts`. 51 fields.

Summary: Supported actions: applyLotQuarantine; batches; Build the Mongo filter for the paginated NCRs grid, mirroring the page; Aggregate counts + distinct filter options over the FULL collection so; Task #136: load every raw-material lot linked (at order stage or via a; operator, machine, shift, and raw-material lot/heat/batch traceability; collectHistory; ensureCounterInitialized. status can be Ordered, Pending Inspection, In Stock, Partially Used, Fully Used, Returned, Rejected. Shown in the UI by: raw-materials-page.

## RawMaterial (MES (shop floor)) - fields

| Field | Shown in the UI as | Type | Meaning | Notes |
| --- | --- | --- | --- | --- |
| stockId |  | String |  |  |
| material | Material | String |  | required |
| grade |  | String |  | required |
| materialFromMaster |  | Boolean |  |  |
| gradeFromMaster |  | Boolean |  |  |
| stockType |  | String |  | required; one of: Round Bar, Pipe, Flat Bar, Box, Plate, Sheet, Hex Bar, Square Bar, Angle, Channel, I-Beam, Rod, Wire, Tube, Ingot, Billet, Other |
| dimensions |  | DimensionSchema |  |  |
| weightKg |  | Number |  |  |
| originalWeightKg |  | Number |  |  |
| quantity | Quantity * | Number |  |  |
| unit | Unit of Measure | String |  | one of: pcs, kg, m, ft, lot |
| pricingMode |  | String |  | one of: per_unit, per_kg, lumpsum |
| ratePerUnit |  | Number |  |  |
| ratePerKg |  | Number |  |  |
| totalPrice |  | Number |  |  |
| supplier |  | String |  |  |
| poNumber |  | String |  |  |
| invoiceNumber |  | String |  |  |
| heatNumber |  | String |  |  |
| batchNumber |  | String |  |  |
| materialCertNo |  | String |  |  |
| poDate |  | Date |  |  |
| bookedInDate |  | Date |  |  |
| status | Status | String |  | one of: Ordered, Pending Inspection, In Stock, Partially Used, Fully Used, Returned, Rejected |
| checkedOutDate |  | Date |  |  |
| receivedDate |  | Date |  |  |
| receivedBy |  | String |  |  |
| receivedNotes |  | String |  |  |
| linkedJobIds |  | array |  |  |
| parentStockId |  | String |  |  |
| splitFromId |  | ObjectId |  |  |
| withdrawnWeight |  | Number |  |  |
| withdrawnQuantity |  | Number |  |  |
| location |  | String |  |  |
| rack |  | String |  |  |
| notes | Notes, Country | String |  |  |
| rejectedAt |  | Date |  |  |
| rejectedBy |  | String |  |  |
| rejectReason |  | String |  |  |
| returnedAt |  | Date |  |  |
| returnedBy |  | String |  |  |
| returnReason |  | String |  |  |
| quarantineHold |  | Boolean |  |  |
| quarantinedByNcrId |  | ObjectId |  | links to NCR |
| quarantinedAt |  | Date |  |  |
| quarantineReason |  | String |  |  |
| quarantineHistory |  | array |  | links to NCR |
| inspection |  | Number |  | one of: Accepted, Accepted with Deviation, Rejected, On Hold |
| mtcDocuments |  | array |  |  |
| withdrawals |  | array |  |  |
| createdBy |  | String |  |  |

## RawMaterial (MES (shop floor)) - status changes

- `batches` sets status to failed / closed / RELEASED / Ready to Dispatch / Planned (only when status is Unplanned / Cancelled / Ready to Dispatch / Dispatched)
- `buildNcrsListFilter` sets status to Rejected / In Stock / closed (only when status is all / closed / Rejected / Fully Used)
- `promoteParentIfAllChildrenUsed` sets status to Fully Used (only when status is Partially Used / Fully Used)
- `sortStr` sets status to Pending Inspection / Rejected / In Stock / Fully Used / Partially Used (only when status is Ordered / Pending Inspection / closed / Fully Used)

## RawMaterial (MES (shop floor)) - statuses and allowed values

- stockType: Round Bar, Pipe, Flat Bar, Box, Plate, Sheet, Hex Bar, Square Bar, Angle, Channel, I-Beam, Rod, Wire, Tube, Ingot, Billet, Other
- unit: pcs, kg, m, ft, lot
- pricingMode: per_unit, per_kg, lumpsum
- status: Ordered, Pending Inspection, In Stock, Partially Used, Fully Used, Returned, Rejected
- inspection: Accepted, Accepted with Deviation, Rejected, On Hold

## RawMaterial (MES (shop floor)) - related entities

Referenced by: NCR

## RawMaterial (MES (shop floor)) - backend logic

- `applyLotQuarantine` (modules/preci/services/lotQuarantine.ts)
- `batches` (modules/preci/routes/projects.ts)
- `buildNcrsListFilter` (modules/preci/routes/qms.ncrs.ts): Build the Mongo filter for the paginated NCRs grid, mirroring the page's current client-side filters + free-text search (same fields, same semantics).
- `buildRawMaterialsAux` (modules/preci/routes/rawMaterials.ts): Aggregate counts + distinct filter options over the FULL collection so the page header KPIs and filter dropdowns stay global (not page-scoped).
- `buildRmLotsByJob` (modules/preci/services/rmLots.ts): Task #136: load every raw-material lot linked (at order stage or via an actual withdrawal) to any of the given job ids, indexed by job id. Used to derive RM cost for jobs that are NOT in manual-override mode.
- `buildTraceabilitySnapshot` (modules/preci/services/buildTraceabilitySnapshot.ts): operator, machine, shift, and raw-material lot/heat/batch traceability without the user having to type any of it. Inputs are loose because we may have a JO ObjectId, a jobKey string, a projectId string, or only the paren
- `collectHistory` (modules/preci/routes/rawMaterials.ts)
- `ensureCounterInitialized` (modules/preci/routes/rawMaterials.ts)
- `liftLotQuarantine` (modules/preci/services/lotQuarantine.ts)
- `post` (modules/preci/routes/inspections.route.test.ts)
- `promoteParentIfAllChildrenUsed` (modules/preci/routes/rawMaterials.ts)
- `read` (modules/preci/routes/history-reads.test.ts)
- `request` (modules/preci/routes/inspections.route.test.ts)
- `select` (modules/preci/routes/wip.routes.test.ts)
- `sortStr` (modules/preci/routes/rawMaterials.ts)

## RawMaterial (MES (shop floor)) - screens and UI

- `pages/raw-materials-page.tsx`
