# cnc_heat_treatment (MAKE (ERP))

Data entity `cnc_heat_treatment` in the MAKE (ERP) application. Defined in `models/CNC Models/heatTreatmentModel.js`. 12 fields.

Summary: Supported actions: getAllMaterialsList; showPricingAccordingToCurrency.

## cnc_heat_treatment (MAKE (ERP)) - fields

| Field | Shown in the UI as | Type | Meaning | Notes |
| --- | --- | --- | --- | --- |
| cnc_heat_treatment |  | String |  | required |
| cnc_ht_desc |  | String |  |  |
| cnc_ht_review |  | Boolean |  | required |
| cnc_ht_per_kg_cost1 |  | Number |  |  |
| cnc_ht_min_cost1 |  | Number |  |  |
| cnc_ht_lead_time1 |  | Number |  |  |
| cnc_ht_per_kg_cost2 |  | Number |  |  |
| cnc_ht_min_cost2 |  | Number |  |  |
| cnc_ht_lead_time2 |  | Number |  |  |
| cnc_ht_per_kg_cost3 |  | Number |  |  |
| cnc_ht_min_cost3 |  | Number |  |  |
| cnc_ht_lead_time3 |  | Number |  |  |

## cnc_heat_treatment (MAKE (ERP)) - related entities

Referenced by: cnc_material

## cnc_heat_treatment (MAKE (ERP)) - API endpoints

| Method | Path | Handler | Permission | File |
| --- | --- | --- | --- | --- |
| GET | /masters/materials-list | getAllMaterialsList |  | routes/common/commonMastersRoutes.js |

## cnc_heat_treatment (MAKE (ERP)) - backend logic

- `getAllMaterialsList` (controllers/common/commonMastersController.js)
- `showPricingAccordingToCurrency` (controllers/commanController.js)
