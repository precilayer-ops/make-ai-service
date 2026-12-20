# CurrencyMasterForm screen (MAKE (ERP))

User interface file `Admin/Masters/CurrencyMasterForm.js` in the MAKE (ERP) application.
Shown inside: App.

## CurrencyMasterForm screen (MAKE (ERP)) - buttons and actions

- **Submit** (handler `handleSubmit`): goes to page /admin/currency-master; calls GET /company

## CurrencyMasterForm screen (MAKE (ERP)) - fields and columns

- Currency Code *: = `currency_code`
- Currency Name *: = `currency_name`
- Formatted Name: = `currency_name_formatted`
- Currency Symbol *: = `currency_symbol`
- Price Precision: = `price_precision`
- Currency Format: = `currency_format`

## CurrencyMasterForm screen (MAKE (ERP)) - data loaded

- GET /api/v2/admin/masters/currencies/:param
