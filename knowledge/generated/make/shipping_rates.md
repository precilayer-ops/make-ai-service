# shipping_rates (MAKE (ERP))

Data entity `shipping_rates` in the MAKE (ERP) application. Defined in `models/CNC Models/shippingModel.js`. 1 fields.

Summary: Supported actions: getShippingRates; showPricingAccordingToCurrency; shipping rates. Shown in the UI by: ShippingRates (inside App).

## shipping_rates (MAKE (ERP)) - fields

| Field | Shown in the UI as | Type | Meaning | Notes |
| --- | --- | --- | --- | --- |
| rowData |  | array |  |  |

## shipping_rates (MAKE (ERP)) - API endpoints

| Method | Path | Handler | Permission | File |
| --- | --- | --- | --- | --- |
| POST | /admin/sp/upsert | upsertShippingRates |  | routes/AdminRoute.js |
| GET | /masters/sp/get-all | getShippingRates |  | routes/common/commonMastersRoutes.js |

## shipping_rates (MAKE (ERP)) - backend logic

- `getShippingRates` (controllers/common/commonMastersController.js)
- `showPricingAccordingToCurrency` (controllers/commanController.js)
- `upsertShippingRates` (controllers/admin/index.js): shipping rates

## shipping_rates (MAKE (ERP)) - screens and UI

- `Admin/CncComponent/ShippingRates.jsx` - shown inside: App.js
