# semantic_codes_warning (MAKE (ERP))

Data entity `semantic_codes_warning` in the MAKE (ERP) application. Defined in `models/CNC Models/sementic_codes_warning_model.js`. 5 fields.

Summary: Supported actions: getDetailsForInvoiceDetailsPage; getDfmInfoByStagingPartId; getDfmInfoByStagingPartIdBulk; getQuotationPartsDataById; selectedShipMethod; showPricingAccordingToCurrency.

## semantic_codes_warning (MAKE (ERP)) - fields

| Field | Shown in the UI as | Type | Meaning | Notes |
| --- | --- | --- | --- | --- |
| code |  | Number |  |  |
| label |  | String |  |  |
| faceIds |  | Number[] |  |  |
| vertexIds |  | Number[] |  |  |
| stagingPartsDataId |  | Types |  | required; links to staging_part_data |

## semantic_codes_warning (MAKE (ERP)) - API endpoints

| Method | Path | Handler | Permission | File |
| --- | --- | --- | --- | --- |
| GET | /admin/data-for-invoice-details/:invoiceId | getDetailsForInvoiceDetailsPage |  | routes/AdminRoute.js |
| GET | /masters/get-dfm-info-by-stagning-id/:id | getDfmInfoByStagingPartId |  | routes/common/commonMastersRoutes.js |
| POST | /masters/get-dfm-info-by-stagning-id-bulk/ | getDfmInfoByStagingPartIdBulk |  | routes/common/commonMastersRoutes.js |
| GET | /quotation/get-quote-parts-data/:id | getQuotationPartsDataById |  | routes/common/commonQuotationRoutes.js |

## semantic_codes_warning (MAKE (ERP)) - backend logic

- `getDetailsForInvoiceDetailsPage` (controllers/admin/index.js)
- `getDfmInfoByStagingPartId` (controllers/common/commonMastersController.js)
- `getDfmInfoByStagingPartIdBulk` (controllers/common/commonMastersController.js)
- `getQuotationPartsDataById` (controllers/common/commonQuotationController.js)
- `selectedShipMethod` (controllers/commanController.js)
- `showPricingAccordingToCurrency` (controllers/commanController.js)
