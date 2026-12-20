# feature_shafts_table (Quaoar (CAD analysis))

Data entity `feature_shafts_table` in the Quaoar (CAD analysis) application. Defined in `models/feature_shafts_model.js`. 5 fields.

Summary: Supported actions: toNum.

## feature_shafts_table (Quaoar (CAD analysis)) - fields

| Field | Shown in the UI as | Type | Meaning | Notes |
| --- | --- | --- | --- | --- |
| faceIds |  | Number[] |  | required |
| diameter |  | Number |  | required |
| length |  | Number |  | required |
| shaft_LD_ratio |  | Number |  | required |
| stagingPartsDataId |  | Types |  | required; links to staging_part_data |

## feature_shafts_table (Quaoar (CAD analysis)) - backend logic

- `toNum` (controllers/controller.js)
