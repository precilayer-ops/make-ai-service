# staging_part_data (MAKE (ERP))

Data entity `staging_part_data` in the MAKE (ERP) application. Defined in `models/CNC Models/staging_part_data_model.js`. 65 fields.

Summary: Supported actions: getDfmInfoByStagingPartId; getDfmInfoByStagingPartIdBulk; getQuotationPartsDataById.

## staging_part_data (MAKE (ERP)) - fields

| Field | Shown in the UI as | Type | Meaning | Notes |
| --- | --- | --- | --- | --- |
| file |  | String |  | required |
| unitScaleFactor |  | Number |  | required |
| originalUnitString |  | String |  | required |
| name | Name, Company Name, Supplier Name | String |  | required |
| processingTime |  | Number |  |  |
| type |  | String |  |  |
| warnings |  | Number |  |  |
| numVertices |  | Number |  |  |
| numEdges |  | Number |  |  |
| numFaces |  | Number |  |  |
| num3dMilledFaces |  | Number |  |  |
| numSolids |  | Number |  |  |
| bboxDx_mm |  | Number |  |  |
| bboxDx_in |  | Number |  |  |
| bboxDy_mm |  | Number |  |  |
| bboxDy_in |  | Number |  |  |
| bboxDz_mm |  | Number |  |  |
| bboxDz_in |  | Number |  |  |
| totalEdgeLength |  | Number |  |  |
| totalFaceArea |  | Number |  |  |
| total3dFaceArea |  | Number |  |  |
| totalVolume_mm3 |  | Number |  |  |
| faceAreas |  | Number |  |  |
| unrecognized |  | Boolean |  |  |
| maxDiameter |  | Number |  |  |
| max_length |  | Number |  |  |
| features_turnDiameters |  | Number |  |  |
| features_turnTapers |  | Number |  |  |
| features_turnContours |  | Number |  |  |
| features_turnFaces |  | Number |  |  |
| features_bores |  | Number |  |  |
| features_holes |  | Number |  |  |
| features_shafts |  | Number |  |  |
| features_filletChains |  | Number |  |  |
| features_filletChains_areas |  | Number |  |  |
| features_chamferChains |  | Number |  |  |
| features_chamferChains_areas |  | Number |  |  |
| features_prismaticMilling |  | Number |  |  |
| features_prismaticMilling_areas |  | Number |  |  |
| features_shoulders_primary |  | Number |  |  |
| features_shoulders_primary_area |  | Number |  |  |
| features_shoulders_secondary |  | Number |  |  |
| features_shoulders_secondary_area |  | Number |  |  |
| features_freeFlat |  | Number |  |  |
| features_freeFlat_areas |  | Number |  |  |
| features_sideMilling |  | Number |  |  |
| features_sideMilling_areas |  | Number |  |  |
| features_endMilling |  | Number |  |  |
| features_endMilling_areas |  | Number |  |  |
| no_of_features |  | Number |  |  |
| nvFeatures_nvGrooves |  | Number |  |  |
| extras_latheObstructions |  | Boolean |  |  |
| dfm_faceAccessibility_inaccessibleArea |  | Number |  |  |
| dfm_faceAccessibility_numInaccessibleFaces |  | Number |  |  |
| dfm_edgeAccessibility_inaccessibleLength |  | Number |  |  |
| dfm_edgeAccessibility_numInaccessibleEdges |  | Number |  |  |
| dfm_thicknessAnalysis_maxThickness |  | Number |  |  |
| dfm_thicknessAnalysis_minThickness |  | Number |  |  |
| dfm_clearanceAnalysis_maxClearance |  | Number |  |  |
| dfm_clearanceAnalysis_minClearance |  | Number |  |  |

## staging_part_data (MAKE (ERP)) - related entities

Referenced by: NvGrooves_table, feature_axisbores_table, feature_holes_table, feature_shafts_table, master_part_data_cnc, master_parts_data_threeD, semantic_codes_warning

## staging_part_data (MAKE (ERP)) - API endpoints

| Method | Path | Handler | Permission | File |
| --- | --- | --- | --- | --- |
| GET | /masters/get-dfm-info-by-stagning-id/:id | getDfmInfoByStagingPartId |  | routes/common/commonMastersRoutes.js |
| POST | /masters/get-dfm-info-by-stagning-id-bulk/ | getDfmInfoByStagingPartIdBulk |  | routes/common/commonMastersRoutes.js |
| GET | /quotation/get-quote-parts-data/:id | getQuotationPartsDataById |  | routes/common/commonQuotationRoutes.js |

## staging_part_data (MAKE (ERP)) - backend logic

- `getDfmInfoByStagingPartId` (controllers/common/commonMastersController.js)
- `getDfmInfoByStagingPartIdBulk` (controllers/common/commonMastersController.js)
- `getQuotationPartsDataById` (controllers/common/commonQuotationController.js)
