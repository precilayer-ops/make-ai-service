# feature_axisbores_table (MAKE (ERP))

Data entity `feature_axisbores_table` in the MAKE (ERP) application. Defined in `models/CNC Models/feature_axisbores_model.js`. 12 fields.

Summary: Supported actions: getDetailsForInvoiceDetailsPage; getDfmInfoByStagingPartId; getDfmInfoByStagingPartIdBulk; getQuotationPartsDataById; selectedShipMethod; showPricingAccordingToCurrency.

## feature_axisbores_table (MAKE (ERP)) - fields

| Field | Shown in the UI as | Type | Meaning | Notes |
| --- | --- | --- | --- | --- |
| fullyRecognized |  | String |  | required |
| axisbores_diameter |  | Number |  |  |
| axisbores_depth |  | Number |  |  |
| axisbores_contours |  | Boolean |  |  |
| axisbores_taper |  | Boolean |  |  |
| axisbores_ratio |  | Number |  |  |
| threads_minorDiameter |  | Number |  |  |
| threads_majorDiameter |  | Number |  |  |
| threads_pitch |  | Number |  |  |
| threads_depth |  | Number |  |  |
| cnc_check_axisbores_ratio |  | Boolean |  |  |
| stagingPartsDataId |  | Types |  | required; links to staging_part_data |

## feature_axisbores_table (MAKE (ERP)) - API endpoints

| Method | Path | Handler | Permission | File |
| --- | --- | --- | --- | --- |
| GET | /admin/data-for-invoice-details/:invoiceId | getDetailsForInvoiceDetailsPage |  | routes/AdminRoute.js |
| GET | /masters/get-dfm-info-by-stagning-id/:id | getDfmInfoByStagingPartId |  | routes/common/commonMastersRoutes.js |
| POST | /masters/get-dfm-info-by-stagning-id-bulk/ | getDfmInfoByStagingPartIdBulk |  | routes/common/commonMastersRoutes.js |
| GET | /quotation/get-quote-parts-data/:id | getQuotationPartsDataById |  | routes/common/commonQuotationRoutes.js |

## feature_axisbores_table (MAKE (ERP)) - backend logic

- `getDetailsForInvoiceDetailsPage` (controllers/admin/index.js)
- `getDfmInfoByStagingPartId` (controllers/common/commonMastersController.js)
- `getDfmInfoByStagingPartIdBulk` (controllers/common/commonMastersController.js)
- `getQuotationPartsDataById` (controllers/common/commonQuotationController.js)
- `selectedShipMethod` (controllers/commanController.js)
- `showPricingAccordingToCurrency` (controllers/commanController.js)
