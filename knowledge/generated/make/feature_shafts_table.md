# feature_shafts_table (MAKE (ERP))

Data entity `feature_shafts_table` in the MAKE (ERP) application. Defined in `models/CNC Models/feature_shafts_model.js`. 5 fields.

Summary: Supported actions: getDetailsForInvoiceDetailsPage; getDfmInfoByStagingPartId; getDfmInfoByStagingPartIdBulk; getQuotationPartsDataById; selectedShipMethod; showPricingAccordingToCurrency.

## feature_shafts_table (MAKE (ERP)) - fields

| Field | Shown in the UI as | Type | Meaning | Notes |
| --- | --- | --- | --- | --- |
| faceIds |  | Number[] |  | required |
| diameter |  | Number |  | required |
| length |  | Number |  | required |
| shaft_LD_ratio |  | Number |  | required |
| stagingPartsDataId |  | Types |  | required; links to staging_part_data |

## feature_shafts_table (MAKE (ERP)) - API endpoints

| Method | Path | Handler | Permission | File |
| --- | --- | --- | --- | --- |
| GET | /admin/data-for-invoice-details/:invoiceId | getDetailsForInvoiceDetailsPage |  | routes/AdminRoute.js |
| GET | /masters/get-dfm-info-by-stagning-id/:id | getDfmInfoByStagingPartId |  | routes/common/commonMastersRoutes.js |
| POST | /masters/get-dfm-info-by-stagning-id-bulk/ | getDfmInfoByStagingPartIdBulk |  | routes/common/commonMastersRoutes.js |
| GET | /quotation/get-quote-parts-data/:id | getQuotationPartsDataById |  | routes/common/commonQuotationRoutes.js |

## feature_shafts_table (MAKE (ERP)) - backend logic

- `getDetailsForInvoiceDetailsPage` (controllers/admin/index.js)
- `getDfmInfoByStagingPartId` (controllers/common/commonMastersController.js)
- `getDfmInfoByStagingPartIdBulk` (controllers/common/commonMastersController.js)
- `getQuotationPartsDataById` (controllers/common/commonQuotationController.js)
- `selectedShipMethod` (controllers/commanController.js)
- `showPricingAccordingToCurrency` (controllers/commanController.js)
