# CurrencyMaster screen (MAKE (ERP))

User interface file `Admin/Masters/CurrencyMaster.js` in the MAKE (ERP) application.
Shown inside: App.
Works with data: currencymaster.

## CurrencyMaster screen (MAKE (ERP)) - buttons and actions

- **Sync From Zoho** (handler `handleSyncFromZoho`): calls POST /api/v2/admin/masters/sync-currencies-zoho -> backend `syncCurrenciesFromZoho` (routes/admin/adminMastersRoutes.js): syncs with Zoho; calls GET /api/v2/admin/masters/currencies -> backend `getAllCurrencies` (routes/admin/adminMastersRoutes.js): reads currencymaster; shows: "Sync failed. Please try again later"
- **Create New** (handler `handleCreateNew`): goes to page /admin/add-currency-master
- **Edit** (handler `handleEditCurrency`): goes to page /admin/edit-currency-master
- **Delete** (handler `handleDeleteCurrency`): calls DELETE /api/v2/admin/masters/currencies/:param -> backend `deleteCurrency` (routes/admin/adminMastersRoutes.js): saves changes to currencymaster; calls GET /api/v2/admin/masters/currencies -> backend `getAllCurrencies` (routes/admin/adminMastersRoutes.js): reads currencymaster; shows: "Currency deleted successfully"; "Delete failed. Please try again later"

## CurrencyMaster screen (MAKE (ERP)) - data loaded

- GET /api/v2/admin/masters/currencies
