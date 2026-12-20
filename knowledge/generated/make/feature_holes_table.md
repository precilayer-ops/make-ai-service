# feature_holes_table (MAKE (ERP))

Data entity `feature_holes_table` in the MAKE (ERP) application. Defined in `models/CNC Models/feature_holes_model.js`. 20 fields.

Summary: Supported actions: getDetailsForInvoiceDetailsPage; getDfmInfoByStagingPartId; getDfmInfoByStagingPartIdBulk; getQuotationPartsDataById; selectedShipMethod; showPricingAccordingToCurrency.

## feature_holes_table (MAKE (ERP)) - fields

| Field | Shown in the UI as | Type | Meaning | Notes |
| --- | --- | --- | --- | --- |
| faceIds |  | Number[] |  |  |
| fullyRecognized |  | String |  |  |
| totalDepth |  | Number |  |  |
| bores_diameter |  | Number |  |  |
| bores_depth |  | Number |  |  |
| bores_min_depth |  | Number |  |  |
| bores_ratio |  | Number |  |  |
| countersinks_diameter |  | Number |  |  |
| countersinks_depth |  | Number |  |  |
| countersinks_angle_deg |  | Number |  |  |
| counterbores_diameter |  | Number |  |  |
| counterbores_depth |  | Number |  |  |
| counterbores_ratio |  | Number |  |  |
| threads_minorDiameter |  | Number |  |  |
| threads_majorDiameter |  | Number |  |  |
| threads_pitch |  | Number |  |  |
| threads_depth |  | Number |  |  |
| cnc_check_bores_ratio |  | Boolean |  |  |
| cnc_check_counterbores_ratio |  | Boolean |  |  |
| stagingPartsDataId |  | Types |  | required; links to staging_part_data |

## feature_holes_table (MAKE (ERP)) - API endpoints

| Method | Path | Handler | Permission | File |
| --- | --- | --- | --- | --- |
| GET | /admin/data-for-invoice-details/:invoiceId | getDetailsForInvoiceDetailsPage |  | routes/AdminRoute.js |
| GET | /masters/get-dfm-info-by-stagning-id/:id | getDfmInfoByStagingPartId |  | routes/common/commonMastersRoutes.js |
| POST | /masters/get-dfm-info-by-stagning-id-bulk/ | getDfmInfoByStagingPartIdBulk |  | routes/common/commonMastersRoutes.js |
| GET | /quotation/get-quote-parts-data/:id | getQuotationPartsDataById |  | routes/common/commonQuotationRoutes.js |

## feature_holes_table (MAKE (ERP)) - backend logic

- `getDetailsForInvoiceDetailsPage` (controllers/admin/index.js)
- `getDfmInfoByStagingPartId` (controllers/common/commonMastersController.js)
- `getDfmInfoByStagingPartIdBulk` (controllers/common/commonMastersController.js)
- `getQuotationPartsDataById` (controllers/common/commonQuotationController.js)
- `selectedShipMethod` (controllers/commanController.js)
- `showPricingAccordingToCurrency` (controllers/commanController.js)
