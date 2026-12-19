# Doc (MES (shop floor))

Data entity `Doc` in the MES (shop floor) application. Defined in `modules/preci/models/Doc.ts`. 10 fields.

Summary: type can be SOP, WI, Form. status can be Draft, Review, Approved, Superseded.

## Doc (MES (shop floor)) - fields

| Field | Shown in the UI as | Type | Meaning | Notes |
| --- | --- | --- | --- | --- |
| number |  | String |  | required |
| title | Title | String |  | required |
| type | Type | String |  | required; one of: SOP, WI, Form |
| rev |  | String |  |  |
| status | Status | String |  | one of: Draft, Review, Approved, Superseded |
| fileUrl |  | String |  |  |
| effectiveOn |  | Date |  |  |
| supersededBy |  | String |  |  |
| approvers |  | array |  |  |
| ownerId |  | String |  | required |

## Doc (MES (shop floor)) - statuses and allowed values

- type: SOP, WI, Form
- status: Draft, Review, Approved, Superseded
