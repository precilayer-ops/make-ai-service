# master_part_data_cnc (MAKE (ERP))

Data entity `master_part_data_cnc` in the MAKE (ERP) application. Defined in `models/CNC Models/master_part_data_cnc_Model.js`. 100 fields.

Summary: Supported actions: callBackToSaveEmailTrackingInfo; getDfmInfoByStagingPartId; getDfmInfoByStagingPartIdBulk; getQuotationPartsDataById; handleMarkAsSend; saveOrUpdateMasterPartDataCNC; showPricingAccordingToCurrency.

## master_part_data_cnc (MAKE (ERP)) - fields

| Field | Shown in the UI as | Type | Meaning | Notes |
| --- | --- | --- | --- | --- |
| cnc_file_name |  | String |  |  |
| cnc_file_extension |  | String |  |  |
| cnc_rm_loading_mode |  | String |  |  |
| cnc_rm_loading_volume_mm3 |  | Number |  |  |
| cnc_material |  | String |  |  |
| cnc_grade | Grade | String |  |  |
| cnc_material_grade |  | String |  |  |
| cnc_surface_finish | Surface Finish | String |  |  |
| cnc_sf_rate |  | Number |  |  |
| cnc_sf_min_cost |  | Number |  |  |
| cnc_heat_treatment |  | String |  |  |
| cnc_tolerance |  | String |  |  |
| cnc_tolerance_factor |  | Number |  |  |
| cnc_inspection |  | String |  |  |
| cnc_inspection_factor |  | Number |  |  |
| cnc_part_Marking |  | Boolean |  |  |
| cnc_internal_corners |  | Boolean |  |  |
| cnc_review_my_design |  | Boolean |  |  |
| cnc_refId_version_filename |  | String |  |  |
| cnc_qty |  | Number |  |  |
| cnc_part_image_url_location |  | String |  |  |
| cnc_part_gltf_url_location |  | String |  |  |
| cnc_material_density_gms_cm3 | Density (g/cm³) | Number |  |  |
| cnc_material_rate_per_kg_cost1 |  | Number |  |  |
| cnc_part_weight_kg |  | Number |  |  |
| cnc_roughing_volume |  | Number |  |  |
| cnc_roughing_MRR |  | Number |  |  |
| cnc_finishing_MRR |  | Number |  |  |
| cnc_roughing_percent |  | Number |  |  |
| cnc_mhr_rate |  | Number |  |  |
| cnc_roughing_time_min |  | Number |  |  |
| cnc_roughing_cost1 |  | Number |  |  |
| cnc_roughing_cost2 |  | Number |  |  |
| cnc_roughing_cost3 |  | Number |  |  |
| cnc_finishing_volume |  | Number |  |  |
| cnc_finishing_time_min |  | Number |  |  |
| cnc_finishing_cost1 |  | Number |  |  |
| cnc_finishing_cost2 |  | Number |  |  |
| cnc_finishing_cost3 |  | Number |  |  |
| cnc_threads_cost1 |  | Number |  |  |
| cnc_threads_cost2 |  | Number |  |  |
| cnc_threads_cost3 |  | Number |  |  |
| cnc_threads_count |  | Number |  |  |
| cnc_thread_cost_per_unit |  | Number |  |  |
| cnc_program_cost1 |  | Number |  |  |
| cnc_program_cost2 |  | Number |  |  |
| cnc_program_cost3 |  | Number |  |  |
| cnc_setup_cost1 |  | Number |  |  |
| cnc_setup_cost2 |  | Number |  |  |
| cnc_setup_cost3 |  | Number |  |  |
| cnc_special_process_cost1 |  | Number |  |  |
| cnc_fixture_cost1 |  | Number |  |  |
| cnc_tooling_cost1 |  | Number |  |  |
| cnc_material_cost1 |  | Number |  |  |
| cnc_material_cost2 |  | Number |  |  |
| cnc_material_cost3 |  | Number |  |  |
| cnc_surface_finish_cost1 |  | Number |  |  |
| cnc_surface_finish_cost2 |  | Number |  |  |
| cnc_surface_finish_cost3 |  | Number |  |  |
| cnc_heat_treatment_cost1 |  | Number |  |  |

## master_part_data_cnc (MAKE (ERP)) - API endpoints

| Method | Path | Handler | Permission | File |
| --- | --- | --- | --- | --- |
| POST | /admin/handle-mark-as-send | handleMarkAsSend |  | routes/AdminRoute.js |
| GET | /masters/get-dfm-info-by-stagning-id/:id | getDfmInfoByStagingPartId |  | routes/common/commonMastersRoutes.js |
| POST | /masters/get-dfm-info-by-stagning-id-bulk/ | getDfmInfoByStagingPartIdBulk |  | routes/common/commonMastersRoutes.js |
| POST | /masters/cnc/master-part/save | saveOrUpdateMasterPartDataCNC |  | routes/common/commonMastersRoutes.js |
| GET | /quotation/get-quote-parts-data/:id | getQuotationPartsDataById |  | routes/common/commonQuotationRoutes.js |

## master_part_data_cnc (MAKE (ERP)) - backend logic

- `callBackToSaveEmailTrackingInfo` (controllers/admin/index.js)
- `getDfmInfoByStagingPartId` (controllers/common/commonMastersController.js)
- `getDfmInfoByStagingPartIdBulk` (controllers/common/commonMastersController.js)
- `getQuotationPartsDataById` (controllers/common/commonQuotationController.js)
- `handleMarkAsSend` (controllers/admin/index.js)
- `saveOrUpdateMasterPartDataCNC` (controllers/common/commonMastersController.js)
- `showPricingAccordingToCurrency` (controllers/commanController.js)
