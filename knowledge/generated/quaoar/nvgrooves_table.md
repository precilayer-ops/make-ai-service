# NvGrooves_table (Quaoar (CAD analysis))

Data entity `NvGrooves_table` in the Quaoar (CAD analysis) application. Defined in `models/nvGrooves_model.js`. 10 fields.

Summary: Supported actions: toNum.

## NvGrooves_table (Quaoar (CAD analysis)) - fields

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

## NvGrooves_table (Quaoar (CAD analysis)) - backend logic

- `toNum` (controllers/controller.js)
