# Part (MES (shop floor))

Data entity `Part` in the MES (shop floor) application. Defined in `schemas/part.ts`. 37 fields.

Summary: Supported actions: Clean up mock items; createItem; deleteItem; getItem; getItems; updateItem.

## Part (MES (shop floor)) - fields

| Field | Shown in the UI as | Type | Meaning | Notes |
| --- | --- | --- | --- | --- |
| partNumber | Part Number | String |  |  |
| name | Item Name *, Project Name *, Name | String |  | required |
| description | Description | String |  |  |
| projectId | Project, Job ID | ObjectId |  | links to Project |
| parentPartId |  | ObjectId |  | links to Part |
| stockItemId |  | ObjectId |  | links to StockItem |
| partType |  | String |  | required; one of: stock, custom, assembly |
| processType | Process Type * | String |  | required |
| material | Material | String |  |  |
| quantity | Quantity * | Number |  | required |
| unitCost | Unit Cost ($) | Number |  |  |
| sellingPrice |  | Number |  |  |
| status | Status | String |  | required |
| isOutsourced |  | Boolean |  |  |
| supplierId |  | ObjectId |  | links to Supplier |
| leadTime |  | Number |  |  |
| specifications |  | Mixed |  |  |
| createdBy |  | ObjectId |  | links to User |
| unit | Unit of Measure | String |  |  |
| hsnSac | HSN/SAC Code | String |  |  |
| taxPreference | Tax Preference | String |  |  |
| preferredVendorId |  | String |  |  |
| purchaseAccountId |  | String |  |  |
| salesAccountId |  | String |  |  |
| taxId |  | String |  |  |
| sellable |  | Boolean |  |  |
| purchasable |  | Boolean |  |  |
| trackInventory |  | Boolean |  |  |
| openingStock |  | Number |  |  |
| openingStockRate |  | Number |  |  |
| reorderPoint |  | Number |  |  |
| zohoItemId |  | String |  |  |
| zohoSyncStatus |  | String |  | one of: synced, pending, failed |
| lastZohoSync |  | Date |  |  |
| syncSource |  | String |  | one of: local, zoho |
| zohoLastUpdated |  | Date |  |  |
| conflictReason |  | String |  |  |

## Part (MES (shop floor)) - statuses and allowed values

- partType: stock, custom, assembly
- zohoSyncStatus: synced, pending, failed
- syncSource: local, zoho

## Part (MES (shop floor)) - related entities

Referenced by: Attachment, JobOrder, NCR, NonConformance, Part, QualityInspection

## Part (MES (shop floor)) - API endpoints

| Method | Path | Handler | Permission | File |
| --- | --- | --- | --- | --- |
| GET | /items/ | getItems |  | routes/itemRoutes.ts |
| GET | /items/:id | getItem |  | routes/itemRoutes.ts |
| POST | /items/ | createItem |  | routes/itemRoutes.ts |
| PUT | /items/:id | updateItem |  | routes/itemRoutes.ts |
| DELETE | /items/:id | deleteItem |  | routes/itemRoutes.ts |
| POST | /items/cleanup-mocks | cleanupMockItems |  | routes/itemRoutes.ts |
| GET | /auth/zoho/items | getItems |  | routes/zohoRoutes.ts |

## Part (MES (shop floor)) - backend logic

- `cleanupMockItems` (controllers/itemController.ts): Clean up mock items
- `createItem` (controllers/itemController.ts)
- `deleteItem` (controllers/itemController.ts)
- `getItem` (controllers/itemController.ts)
- `getItems` (controllers/itemController.ts)
- `updateItem` (controllers/itemController.ts)
