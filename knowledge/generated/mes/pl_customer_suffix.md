# pl_customer_suffix (MES (shop floor))

Data entity `pl_customer_suffix` in the MES (shop floor) application. Defined in `modules/preci/models/CustomerSuffix.ts`. 4 fields.

Summary: Supported actions: NNN = serial (3+ digits, starts at 100) SS = customer Cust ID from ove; Generate Project ID in format: NNN; Validate that a customer has a cust_id before allowing project creatio.

## pl_customer_suffix (MES (shop floor)) - fields

| Field | Shown in the UI as | Type | Meaning | Notes |
| --- | --- | --- | --- | --- |
| zohoCustomerId |  | String |  | required |
| cust_id |  | String |  |  |
| isLocalCurrencyAccount |  | Boolean |  |  |
| billingAddressOverride |  | object{line1, line2, city, state, postalCode, country} |  |  |

## pl_customer_suffix (MES (shop floor)) - backend logic

- `generateProjectId` (modules/preci/services/idgen.ts): NNN = serial (3+ digits, starts at 100) SS = customer Cust ID from overlay YYMMDD = creation date @param zohoCustomerId - The Zoho customer ID (not MongoDB _id)
- `generateProjectId` (modules/preci/services/projectIdGenerator.ts): Generate Project ID in format: NNN.CC.YYMMDD NNN = global serial (3 digits minimum, starting at 100, auto-increment) CC = customer cust_id (2 uppercase letters) YYMMDD = creation date
- `validateCustomerSuffix` (modules/preci/services/projectIdGenerator.ts): Validate that a customer has a cust_id before allowing project creation
