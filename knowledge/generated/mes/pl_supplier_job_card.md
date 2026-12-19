# pl_supplier_job_card (MES (shop floor))

Data entity `pl_supplier_job_card` in the MES (shop floor) application. Defined in `modules/preci/models/SupplierJobCard.ts`. 6 fields.

Summary: status can be Planned, Ordered, InProduction, InTransit, Received, Closed.

## pl_supplier_job_card (MES (shop floor)) - fields

| Field | Shown in the UI as | Type | Meaning | Notes |
| --- | --- | --- | --- | --- |
| jobKey | Job | String |  | required |
| supplierOrg |  | String |  | required |
| status | Status | String |  | one of: Planned, Ordered, InProduction, InTransit, Received, Closed |
| milestones |  | object{supplierQuote, supplierPO, supplierQCDocs, supplierShipment, supplierBill} |  |  |
| notes | Notes, Country | String |  |  |
| isClonedFrom |  | String |  |  |

## pl_supplier_job_card (MES (shop floor)) - statuses and allowed values

- status: Planned, Ordered, InProduction, InTransit, Received, Closed

## pl_supplier_job_card (MES (shop floor)) - related entities

Referenced by: pl_job_order
