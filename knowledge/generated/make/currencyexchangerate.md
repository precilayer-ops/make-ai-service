# currencyexchangerate (MAKE (ERP))

Data entity `currencyexchangerate` in the MAKE (ERP) application. Defined in `models/CurrencyExchangeRateModel.js`. 7 fields.

Summary: Supported actions: Fetch exchange rates from Open Exchange Rates API and store in databas; Get exchange rates for a specific date or today if no date provided Fa. Shown in the UI by: CurrencyExchangeRate (inside App).

## currencyexchangerate (MAKE (ERP)) - fields

| Field | Shown in the UI as | Type | Meaning | Notes |
| --- | --- | --- | --- | --- |
| date |  | Date |  | required |
| base_currency |  | String |  | required |
| rates |  | Map |  | required |
| timestamp |  | Number |  | required |
| source |  | String |  |  |
| syncStatus |  | String |  | one of: pending, synced, failed |
| lastUpdated |  | Date |  |  |

## currencyexchangerate (MAKE (ERP)) - statuses and allowed values

- syncStatus: pending, synced, failed

## currencyexchangerate (MAKE (ERP)) - API endpoints

| Method | Path | Handler | Permission | File |
| --- | --- | --- | --- | --- |
| GET | /exchange-rates/by-date | getExchangeRatesByDate |  | routes/admin/exchangeRateRoutes.js |

## currencyexchangerate (MAKE (ERP)) - backend logic

- `fetchAndStoreExchangeRates` (Services/ExchangeRateSyncService.js): Fetch exchange rates from Open Exchange Rates API and store in database This job runs once a day (typically at midnight)
- `getExchangeRatesByDate` (controllers/admin/exchangeRateController.js): Get exchange rates for a specific date or today if no date provided Falls back to fetching from API if not found in database

## currencyexchangerate (MAKE (ERP)) - screens and UI

- `Admin/Masters/CurrencyExchangeRate.js` - shown inside: App.js
