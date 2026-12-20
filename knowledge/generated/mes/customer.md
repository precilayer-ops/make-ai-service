# Customer (MES (shop floor))

Data entity `Customer` in the MES (shop floor) application. Defined in `schemas/customer.ts`. 14 fields.

Summary: Shown in the UI by: customer-form; CustomerSelector; customer-dashboard; customers-page.

## Customer (MES (shop floor)) - fields

| Field | Shown in the UI as | Type | Meaning | Notes |
| --- | --- | --- | --- | --- |
| companyName | Company Name * | String |  | required |
| contactEmail | Contact Email * | String |  | required |
| contactPhone | Contact Phone | String |  |  |
| address | Address | String |  |  |
| billingAddress |  | String |  |  |
| taxId |  | String |  |  |
| paymentTerms |  | String |  |  |
| creditLimit |  | Number |  |  |
| isActive |  | Boolean |  |  |
| zohoContactId |  | String |  |  |
| zohoCrmId |  | String |  |  |
| zohoSyncStatus |  | String |  | one of: pending, synced, failed |
| lastZohoSync |  | Date |  |  |
| createdBy |  | ObjectId |  | links to User |

## Customer (MES (shop floor)) - statuses and allowed values

- zohoSyncStatus: pending, synced, failed

## Customer (MES (shop floor)) - related entities

Referenced by: Project

## Customer (MES (shop floor)) - API endpoints

| Method | Path | Handler | Permission | File |
| --- | --- | --- | --- | --- |
| GET | /customers/ | getCustomers |  | routes/customerRoutes.ts |
| GET | /customers/:id | getCustomer |  | routes/customerRoutes.ts |
| POST | /customers/ | createCustomer |  | routes/customerRoutes.ts |
| PUT | /customers/:id | updateCustomer |  | routes/customerRoutes.ts |
| DELETE | /customers/:id | deleteCustomer |  | routes/customerRoutes.ts |
| GET | /auth/zoho/customers | getCustomers |  | routes/zohoRoutes.ts |
| POST | /auth/zoho/sync/customers | syncCustomers |  | routes/zohoRoutes.ts |
| POST | /auth/zoho/refresh/customers | refreshCustomers |  | routes/zohoRoutes.ts |

## Customer (MES (shop floor)) - screens and UI

- `components/customers/customer-form.tsx`
- `components/selectors/CustomerSelector.tsx`
- `pages/customer-dashboard.tsx`
- `pages/customers-page.tsx`
