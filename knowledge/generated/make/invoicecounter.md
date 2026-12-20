# InvoiceCounter (MAKE (ERP))

Data entity `InvoiceCounter` in the MAKE (ERP) application. Defined in `models/InvoiceCounterModel.js`. 2 fields.

Summary: Supported actions: createInvoice.

## InvoiceCounter (MAKE (ERP)) - fields

| Field | Shown in the UI as | Type | Meaning | Notes |
| --- | --- | --- | --- | --- |
| id |  | String |  |  |
| seq |  | Number |  |  |

## InvoiceCounter (MAKE (ERP)) - status changes

- `createInvoice` sets status to draft

## InvoiceCounter (MAKE (ERP)) - API endpoints

| Method | Path | Handler | Permission | File |
| --- | --- | --- | --- | --- |
| POST | /admin/create-invoice | createInvoice |  | routes/AdminRoute.js |

## InvoiceCounter (MAKE (ERP)) - backend logic

- `createInvoice` (controllers/admin/index.js)
