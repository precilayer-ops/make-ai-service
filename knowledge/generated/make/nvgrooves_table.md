# NvGrooves_table (MAKE (ERP))

Data entity `NvGrooves_table` in the MAKE (ERP) application. Defined in `models/CNC Models/nvGrooves_model.js`. 10 fields.

Summary: Supported actions: getDetailsForInvoiceDetailsPage; getDfmInfoByStagingPartId; getDfmInfoByStagingPartIdBulk; getQuotationPartsDataById; selectedShipMethod; showPricingAccordingToCurrency.

## NvGrooves_table (MAKE (ERP)) - fields

| Field | Shown in the UI as | Type | Meaning | Notes |
| --- | --- | --- | --- | --- |
| cellId |  | Number |  |  |
| segmentIds |  | Number[] |  |  |
| basicPosition |  | String[] |  |  |
| vertexIds |  | Number[] |  |  |
| label |  | String |  |  |
| volume |  | Number |  |  |
| minDiameter |  | Number |  |  |
| maxDiameter |  | Number |  |  |
| maxLength |  | Number |  |  |
| stagingPartsDataId |  | Types |  | required; links to staging_part_data |

## NvGrooves_table (MAKE (ERP)) - API endpoints

| Method | Path | Handler | Permission | File |
| --- | --- | --- | --- | --- |
| GET | /admin/data-for-invoice-details/:invoiceId | getDetailsForInvoiceDetailsPage |  | routes/AdminRoute.js |
| GET | /masters/get-dfm-info-by-stagning-id/:id | getDfmInfoByStagingPartId |  | routes/common/commonMastersRoutes.js |
| POST | /masters/get-dfm-info-by-stagning-id-bulk/ | getDfmInfoByStagingPartIdBulk |  | routes/common/commonMastersRoutes.js |
| GET | /quotation/get-quote-parts-data/:id | getQuotationPartsDataById |  | routes/common/commonQuotationRoutes.js |

## NvGrooves_table (MAKE (ERP)) - backend logic

- `getDetailsForInvoiceDetailsPage` (controllers/admin/index.js)
- `getDfmInfoByStagingPartId` (controllers/common/commonMastersController.js)
- `getDfmInfoByStagingPartIdBulk` (controllers/common/commonMastersController.js)
- `getQuotationPartsDataById` (controllers/common/commonQuotationController.js)
- `selectedShipMethod` (controllers/commanController.js)
- `showPricingAccordingToCurrency` (controllers/commanController.js)
