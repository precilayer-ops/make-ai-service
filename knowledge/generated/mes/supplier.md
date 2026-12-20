# Supplier (MES (shop floor))

Data entity `Supplier` in the MES (shop floor) application. Defined in `schemas/supplier.ts`. 15 fields.

Summary: Shown in the UI by: SupplierSelector (inside qc-inspections-page); suppliers-page.

## Supplier (MES (shop floor)) - fields

| Field | Shown in the UI as | Type | Meaning | Notes |
| --- | --- | --- | --- | --- |
| companyName | Company Name * | String |  | required |
| contactEmail | Contact Email * | String |  | required |
| contactPhone | Contact Phone | String |  |  |
| address | Address | String |  |  |
| billingAddress |  | String |  |  |
| taxId |  | String |  |  |
| paymentTerms |  | String |  |  |
| capabilities |  | Mixed |  |  |
| leadTime |  | Number |  |  |
| qualityRating |  | Number |  |  |
| isActive |  | Boolean |  |  |
| zohoVendorId |  | String |  |  |
| zohoSyncStatus |  | String |  | one of: pending, synced, failed |
| lastZohoSync |  | Date |  |  |
| createdBy |  | ObjectId |  | links to User |

## Supplier (MES (shop floor)) - statuses and allowed values

- zohoSyncStatus: pending, synced, failed

## Supplier (MES (shop floor)) - related entities

Referenced by: NCR, NonConformance, Part, PurchaseOrder, QualityInspection, StockItem

## Supplier (MES (shop floor)) - API endpoints

| Method | Path | Handler | Permission | File |
| --- | --- | --- | --- | --- |
| GET | /suppliers/ | getSuppliers |  | routes/supplierRoutes.ts |
| GET | /suppliers/:id | getSupplier |  | routes/supplierRoutes.ts |
| POST | /suppliers/ | createSupplier |  | routes/supplierRoutes.ts |
| PUT | /suppliers/:id | updateSupplier |  | routes/supplierRoutes.ts |
| PATCH | /suppliers/:id | updateSupplier |  | routes/supplierRoutes.ts |
| DELETE | /suppliers/:id | deleteSupplier |  | routes/supplierRoutes.ts |
| GET | /auth/zoho/suppliers | getSuppliers |  | routes/zohoRoutes.ts |
| POST | /auth/zoho/sync/suppliers | syncSuppliers |  | routes/zohoRoutes.ts |
| POST | /auth/zoho/refresh/suppliers | refreshSuppliers |  | routes/zohoRoutes.ts |

## Supplier (MES (shop floor)) - screens and UI

- `components/selectors/SupplierSelector.tsx` - shown inside: pages/qc-inspections-page.tsx
- `pages/suppliers-page.tsx`
