# suppliers-page screen (MES (shop floor))

User interface file `pages/suppliers-page.tsx` in the MES (shop floor) application.

## suppliers-page screen (MES (shop floor)) - buttons and actions

- **Unmark Local** (handler `unmarkLocalCurrencyMutation.mutate`): calls POST /api/preci/supplier-suffixes/unmark-local-currency -> backend `inline` (modules/preci/routes/supplier-suffixes.ts)
- **Edit** (handler `handleEditSuffix`)
- **Remove** (handler `removeSuffixMutation.mutate`): calls POST /api/preci/supplier-suffixes/remove-suffix -> backend `inline` (modules/preci/routes/supplier-suffixes.ts)
- **Local Account** (handler `markAsLocalCurrencyMutation.mutate`): calls POST /api/preci/supplier-suffixes/local-currency -> backend `inline` (modules/preci/routes/supplier-suffixes.ts)
- **Assign Supp ID** (handler `handleEditSuffix`)
- **Cancel** (handler `setEditingSupplier`): changes what is shown on the screen (editingSupplier)
- **Save Suffix** (handler `handleSaveSuffix`): calls POST /api/preci/supplier-suffixes

## suppliers-page screen (MES (shop floor)) - other labels

All Countries

## suppliers-page screen (MES (shop floor)) - data loaded

- GET /api/suppliers
