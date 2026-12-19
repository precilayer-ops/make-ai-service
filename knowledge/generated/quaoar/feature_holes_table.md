# feature_holes_table (Quaoar (CAD analysis))

Data entity `feature_holes_table` in the Quaoar (CAD analysis) application. Defined in `models/feature_holes_model.js`. 20 fields.

Summary: Supported actions: toNum.

## feature_holes_table (Quaoar (CAD analysis)) - fields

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

## feature_holes_table (Quaoar (CAD analysis)) - backend logic

- `toNum` (controllers/controller.js)
