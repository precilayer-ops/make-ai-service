# Module 1: Material Linking, CNC Technology & 3D Printing Technology

> **Source Basis:** 100% code-verified against `8xp_ndcs_quaoar_app/src/controllers/controller.js` and `8xp_ndcs_make_backend/controllers/commanController.js` (`createQuotation`).

## 1. Process Codes (`quotes.selectedProcess`)
* `1` = **CNC Machining**
* `2` = **3D Printing**
* `>= 3` = **Other / Manual Processes** (forces `price1/2/3 = 0` and zeroes lead times/shipping when hidden)

---

## 2. CNC Technology Flow (`selectedProcess == 1`)

### A. Quaoar `.stp` Processing → `staging_part_datas` + 5 Feature Tables
1. Downloads `.stp`/`.step` from S3, runs Quaoar Docker container, uploads `.json`/`.gltf` outputs to `AWS_S3_QUAOAR_BUCKET_NAME`.
2. Writes **ONLY geometry, bounding box, feature counts, and DFM metrics** (NO material, NO pricing, NO RFQ/order FKs) into `staging_part_datas`.
   * `bounding_box_volume_mm3`: `π × (maxDiameter/2)² × max_length` for `CNC_LATHE` / `CNC_LATHE_MILLING`; else `bboxDx × bboxDy × bboxDz`.
   * `dfm_isAssembly_bypass`: `true` when `parts.length === 1`.
3. Writes 5 feature tables (all linked via `stagingPartsDataId → staging_part_datas._id`):
   * `feature_holes_tables` (`bores_ratio <= 10`, `counterbores_ratio <= 3`)
   * `feature_axisbores_tables` (`axisbores_ratio <= 10`)
   * `feature_shafts_tables` (`shaft_LD_ratio`)
   * `nvgrooves_tables`
   * `semantic_codes_warnings`

### B. CNC Material & Option Linking
* `cnc_materials` holds **array ObjectId refs** to: `cnc_surface_finishes`, `cnc_heat_treatments`, `cnc_tolerances`, `cnc_part_markings`, `cnc_internal_corners`, `cnc_review_my_designs`.
* `cnc_machines` holds reverse array ref `cnc_materials[]`.
* `cnc_material_machine_mrrs` is the join table: `(machineId, materialId)` → `cnc_roughing_MRR_mm3_per_min`, `cnc_finishing_MRR_mm3_per_min`.

### C. CNC Pricing & Lead-Time Formulas (`k ∈ {1, 2, 3}` tiers)
* Machine selected by `cnc_machine === (staging.type === "CNC_MILLING" ? "CNC_MILLING" : "CNC_LATHE")`.
* `roughingVol = (boundingBoxVolume × 1.1) - totalVolume_mm3`
* `partWeightKg = (totalVolume_mm3 × density_gms_cm3) / 1,000,000`
* `roughingTimeMin = round2(roughingVol / roughingMRR)`
* `finishingTimeMin = round2((faceAreas × 0.5) / finishingMRR)`
* `roughingCost_k = (roughingTimeMin / 60) × cnc_per_hr_cost_k`
* `finishingCost_k = (finishingTimeMin / 60) × cnc_per_hr_cost_k`
* `materialCost_k = partWeightKg × cnc_material_per_kg_cost_k`
* `threadCost_k = (noOfThread || 0) × cnc_per_thread_cost_k`
* `setupCost_k = (no_of_features × cnc_set_up_feature_cost_k) + cnc_min_set_up_cost_k`
* `programCost_k = (no_of_features × cnc_program_feature_cost_k) + cnc_min_program_cost_k`
* `sfCost_k = partWeightKg × cnc_sf_per_kg_cost_k`, `htCost_k = partWeightKg × cnc_ht_per_kg_cost_k`
* **Tier 1 (`unitCost1`):** `setupCost1` is added **directly per part** (not divided by `Qty`):
  `((rough1 + finish1) × (tolFactor/100 + 1)) + mat1 + thread1 + sf1 + ht1 + pm1 + setup1 + ((prog1 + sfMin1 + htMin1) / Qty)`
* **Tiers 2 & 3 (`unitCost2/3`):** `setupCost2/3` are **amortized across `Qty`**:
  `((rough_k + finish_k) × (tolFactor/100 + 1)) + mat_k + thread_k + sf_k + ht_k + pm_k + ((setup_k + prog_k + sfMin_k + htMin_k) / Qty)`
* `lineCost_k = round2(unitCost_k × Qty)`
* `leadTime_k = parseInt(cnc_process_lead_time_k + cnc_sf_lead_time_k + cnc_ht_lead_time_k)` (quote-level = `max` across parts).
* Saved in `master_part_data_cncs` and linked from `quotes.partsData[]` (`masterPartsDataCNCId`, `stagingPartsDataId`, `price1/2/3`).

---

## 3. 3D Printing Technology Flow (`selectedProcess == 2`)

### A. Hierarchy
`threedtechnologies` (`technologyType`, `machines[]`) → `threedmachines` (`dimensions`, `materials[]`) → `threedmaterials` (`costPerCC1/2/3`, `minCost1/2/3`, `density`, `postProcess[]`) → `threedpostprocessings` (`costPerCC1/2/3`, `color`, `manualReviewRequired`).
* Reverse-linked tables: `threedleadtimes` (`postProcess`, `rowData[{ minCCValue, maxCCValue, days1/2/3 }]`), `threedmetalccs` (`material`, `cost1/2/3RowData[{ minCCValue, maxCCValue, costPerCC, fixedCost }]`).

### B. Calculation & Known Quirks
* `threeDLineVolumeCc = (staging.totalVolume_mm3 / 1000) × Qty`.
* Grouped by `techName + machineName + materialName + postProcessName`.
* **Per-unit price** saved in `threeD_line_Cost{k} = round2(plasticsOrMetalsCost_k / Qty)`, linked in `quotes.partsData[]` via `masterPartsDataThreeDId`.
* **Known code quirks:**
  * `isMetal = technologyType == 'Plastic' ? false : true` (case-sensitive; lowercase `"plastic"` default is treated as metal).
  * `threeD_material_cost{k}_per_cc` and `threeD_postprocess_cost{k}_per_cc` store **total line costs**, not per-cc rates.
  * `threeD_plastics_cost_k` omits `ppLine_k`; `threeD_metals_cost_k` double-counts `metalFixedCost_k` (already inside `stagingCost_k`).
  * Missing `threeDLeadTime` row or metal CC tier row sets `isPriceHide = true`.

---

## 4. Auto-Quote vs Manual Review Gates
* **Instance Limits (RAW unconverted currency numbers — checked BEFORE `CurrencyService.createSnapshot`!):**
  * **PIPL / NDCS:** `totalWeight <= 20 kg`, `price1/2/3 < 2000` (raw), `every(Qty < 10)`, `partsData.length <= 10`.
  * **`_8xParts`:** `totalWeight <= 20 kg`, `price1/2/3 < 5000` (raw), `every(Qty < 100)`, `partsData.length <= 10`.
* **NDCS override:** Always forces `isValidToShowPrice = false`, `isSent = false`, `isManualReviewRequiredAutomatedProcess = true`.
* **CNC part gates:** unrecognised features, machine envelope (`X/Y/Z` or `maxDiameter`/`max_length`), `bores_diameter < 2 mm`, review flags on material/finish/HT/internal corners/design, assembly (`parts.length !== 1`), 2D drawing required, `Qty > 100`.
* **3D part gates:** missing lead-time or metal CC row, out-of-spec envelope, `manualReviewRequired`, assembly, `Qty > 100`.
* **Quote-level flags written:** `orderCheckShowCost: isPriceHide` (**inverted name**: `true` means price is **hidden**!), `isSent: isNDCS ? false : !isPriceHide`, `isManualReviewRequiredAutomatedProcess: isNDCS ? true : isPriceHide`.
* **Known shipping bug:** `shippingCharge3` adds `from_zone2_EU_UK_cost2` instead of Zone 3 fixed cost.
* **Known CNC bug:** `selectedPartMarkingData` hardcodes `_id == "676823aba3b5a446fdfbd11a"` instead of `lineItemData.cncPartMarking`.
