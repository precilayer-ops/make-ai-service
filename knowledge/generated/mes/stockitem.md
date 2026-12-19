# StockItem (MES (shop floor))

Data entity `StockItem` in the MES (shop floor) application. Defined in `schemas/stockItem.ts`. 15 fields.

Summary: no endpoints or screens were linked to this entity.

## StockItem (MES (shop floor)) - fields

| Field | Shown in the UI as | Type | Meaning | Notes |
| --- | --- | --- | --- | --- |
| itemCode |  | String |  | required |
| name | Item Name *, Project Name *, Name | String |  | required |
| description | Description | String |  |  |
| category | Category | String |  |  |
| unit | Unit of Measure | String |  |  |
| currentStock |  | Number |  |  |
| minStock |  | Number |  |  |
| maxStock |  | Number |  |  |
| unitCost | Unit Cost ($) | Number |  |  |
| sellingPrice |  | Number |  |  |
| supplierId |  | ObjectId |  | links to Supplier |
| specifications |  | Mixed |  |  |
| isActive |  | Boolean |  |  |
| zohoItemId |  | String |  |  |
| createdBy |  | ObjectId |  | links to User |

## StockItem (MES (shop floor)) - related entities

Referenced by: Part
