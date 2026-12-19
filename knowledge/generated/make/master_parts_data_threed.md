# master_parts_data_threeD (MAKE (ERP))

Data entity `master_parts_data_threeD` in the MAKE (ERP) application. Defined in `models/ThreeDModels/master_parts_data_threeD_model.js`. 58 fields.

Summary: Supported actions: callBackToSaveEmailTrackingInfo; getDfmInfoByStagingPartId; getDfmInfoByStagingPartIdBulk; getQuotationPartsDataById; handleMarkAsSend; showPricingAccordingToCurrency.

## master_parts_data_threeD (MAKE (ERP)) - fields

| Field | Shown in the UI as | Type | Meaning | Notes |
| --- | --- | --- | --- | --- |
| threeD_file_name |  | String |  |  |
| threeD_file_extension |  | String |  |  |
| threeD_Technology_Process |  | String |  |  |
| threeD_Material |  | String |  |  |
| threeD_Surface_Finish |  | String |  |  |
| threeD_review_my_design |  | String |  |  |
| threeD_Description |  | String |  |  |
| threeD_Notes |  | String |  |  |
| threeD_Qty |  | Number |  |  |
| threeD_refId_version_filename |  | String |  |  |
| threeD_ismetal |  | Boolean |  |  |
| threeD_material_densit_gms_cm3 |  | Number |  |  |
| threeD_part_weight_kg |  | Number |  |  |
| threeD_part_image_url_location |  | String |  |  |
| threeD_part_gltf_url_location |  | String |  |  |
| threeD_total_quotation_lines |  | Number |  |  |
| threeD_total_quotation_lines_same_tech |  | Number |  |  |
| threeD_line_vol_cc |  | Number |  |  |
| threeD_material_cost1_per_cc |  | Number |  |  |
| threeD_material_cost2_per_cc |  | Number |  |  |
| threeD_material_cost3_per_cc |  | Number |  |  |
| threeD_postprocess_cost1_per_cc |  | Number |  |  |
| threeD_postprocess_cost2_per_cc |  | Number |  |  |
| threeD_postprocess_cost3_per_cc |  | Number |  |  |
| threeD_min_material_cost1 |  | Number |  |  |
| threeD_min_material_cost2 |  | Number |  |  |
| threeD_min_material_cost3 |  | Number |  |  |
| threeD_staging_Cost1 |  | Number |  |  |
| threeD_staging_Cost2 |  | Number |  |  |
| threeD_staging_Cost3 |  | Number |  |  |
| threeD_total_Volume_cost1 |  | Number |  |  |
| threeD_total_Volume_cost2 |  | Number |  |  |
| threeD_total_Volume_cost3 |  | Number |  |  |
| threeD_min_plastics_cost_check1 |  | Number |  |  |
| threeD_min_plastics_cost_check2 |  | Number |  |  |
| threeD_min_plastics_cost_check3 |  | Number |  |  |
| threeD_plastics_cost1 |  | Number |  |  |
| threeD_plastics_cost2 |  | Number |  |  |
| threeD_plastics_cost3 |  | Number |  |  |
| threeD_metals_cost1 |  | Number |  |  |
| threeD_metals_cost2 |  | Number |  |  |
| threeD_metals_cost3 |  | Number |  |  |
| threeD_line_Cost1 |  | Number |  |  |
| threeD_line_Cost2 |  | Number |  |  |
| threeD_line_Cost3 |  | Number |  |  |
| threeD_lead_time1 |  | Number |  |  |
| threeD_lead_time2 |  | Number |  |  |
| threeD_lead_time3 |  | Number |  |  |
| threeD_check_unrecognised_features_bypass |  | Boolean |  |  |
| threeD_machine_dimension_check_bypass |  | Boolean |  |  |
| threeD_check_dfm_thicknessAnalysis_minThickness |  | Boolean |  |  |
| threeD_check_bores |  | Boolean |  |  |
| threeD_check_review_bypass |  | Boolean |  |  |
| threeD_check_finish_review_bypass |  | Boolean |  |  |
| threeD_part_show_cost |  | Boolean |  |  |
| threeD_2D_drawing_required_bypass |  | Boolean |  |  |
| threeD_certification_bypass |  | Boolean |  |  |
| stagingPartsDataId |  | Types |  | links to staging_part_data |

## master_parts_data_threeD (MAKE (ERP)) - API endpoints

| Method | Path | Handler | Permission | File |
| --- | --- | --- | --- | --- |
| POST | /admin/handle-mark-as-send | handleMarkAsSend |  | routes/AdminRoute.js |
| GET | /masters/get-dfm-info-by-stagning-id/:id | getDfmInfoByStagingPartId |  | routes/common/commonMastersRoutes.js |
| POST | /masters/get-dfm-info-by-stagning-id-bulk/ | getDfmInfoByStagingPartIdBulk |  | routes/common/commonMastersRoutes.js |
| GET | /quotation/get-quote-parts-data/:id | getQuotationPartsDataById |  | routes/common/commonQuotationRoutes.js |

## master_parts_data_threeD (MAKE (ERP)) - backend logic

- `callBackToSaveEmailTrackingInfo` (controllers/admin/index.js)
- `getDfmInfoByStagingPartId` (controllers/common/commonMastersController.js)
- `getDfmInfoByStagingPartIdBulk` (controllers/common/commonMastersController.js)
- `getQuotationPartsDataById` (controllers/common/commonQuotationController.js)
- `handleMarkAsSend` (controllers/admin/index.js)
- `showPricingAccordingToCurrency` (controllers/commanController.js)
