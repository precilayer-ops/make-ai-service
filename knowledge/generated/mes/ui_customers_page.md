# customers-page screen (MES (shop floor))

User interface file `pages/customers-page.tsx` in the MES (shop floor) application.

## customers-page screen (MES (shop floor)) - buttons and actions

- **Unmark Local** (handler `unmarkLocalCurrencyMutation.mutate`): calls POST /api/preci/customer-suffixes/unmark-local-currency
- **Edit** (handler `handleEditSuffix`)
- **Remove** (handler `removeSuffixMutation.mutate`): calls POST /api/preci/customer-suffixes/remove-suffix
- **Local Account** (handler `markAsLocalCurrencyMutation.mutate`): calls POST /api/preci/customer-suffixes/local-currency
- **Assign Cust ID** (handler `handleEditSuffix`)
- **Cancel** (handler `setEditingCustomer`): changes what is shown on the screen (editingCustomer)
- **Save Suffix** (handler `handleSaveSuffix`): calls POST /api/preci/customer-suffixes

## customers-page screen (MES (shop floor)) - data loaded

- GET /api/preci/customers
- GET /api/auth/zoho/customers
