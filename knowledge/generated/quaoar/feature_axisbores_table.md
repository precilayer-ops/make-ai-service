# feature_axisbores_table (Quaoar (CAD analysis))

Data entity `feature_axisbores_table` in the Quaoar (CAD analysis) application. Defined in `models/feature_axisbores_model.js`. 12 fields.

Summary: Supported actions: toNum.

## feature_axisbores_table (Quaoar (CAD analysis)) - fields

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

## feature_axisbores_table (Quaoar (CAD analysis)) - backend logic

- `toNum` (controllers/controller.js)
