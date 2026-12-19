# Module: Pricing & Cost Calculators (CNC & 3D)

## Key Files
- **3D Cost Calculator (PR #1291 / #1862 on `dev`, replacing #1280 / #1850):**
  - `8xp_ndcs_make_frontend/src/Admin/ThreeDCostCalculator/ThreeDCostCalculator.jsx`
  - `components/ThreeDMaterialSelection.jsx`, `ThreeDSurfaceFinishingSection.jsx`, `ThreeDQuoteSummarySection.jsx`
  - `src/Admin/Orders/AdminQuote.js` (opens 3D calculator modal strictly when `selectedQuote?.selectedProcess == 2` per PR #1870; CNC strictly when `== 1`, applying price via `convertAdminPriceToCustomer`)
  - `8xp_ndcs_make_backend/controllers/common/commonMastersController.js` (`saveOrUpdateMasterPartDataThreeD`)
  - `8xp_ndcs_make_backend/routes/common/commonMastersRoutes.js` (`POST /api/v2/common/masters/threeD/master-part/save`)
  - `8xp_ndcs_make_backend/models/ThreeDModels/master_parts_data_threeD_model.js` (includes `threeD_min_postprocess_cost1`)
- **CNC Cost Calculator (Reference Pattern):**
  - `8xp_ndcs_make_frontend/src/Admin/CostCalculator/CostCalculator.jsx`, `components/AncillaryCostsSection.jsx`, `components/QuoteSummarySection.jsx`
  - `8xp_ndcs_make_backend/controllers/common/commonMastersController.js` (`saveOrUpdateMasterPartDataCNC`)
  - **Gotcha:** Numeric cost fields on `part` (like `toolingCost`) MUST be stored as `Number` (not `.toFixed(2)` strings) because `QuoteSummarySection.jsx` L307 calls `.toFixed(0)` directly on `(toolingCost || 0)`. Also `toolingCost` is multiplied by `partThree` (tolerance + inspection %) inside `totalMfgCost`. *(`dev` at `f2788a77` / PR #1864-#1865 restored numeric `Number((baseCost * 0.08).toFixed(2))` and `Number(...) || 0` guards, though `qualityMultiplier` in `handleToolingCost` is still omitted on `dev`.)*
- **3D Machine Matching:**
  - `8xp_ndcs_make_frontend/src/components/PartMetadataChangeComponent/PartMetadataChangeComponent.jsx`

## Known Caveats
- When `isModal={true}` (`isFromQuote`), Technology, Material, Qty, and Surface Finish dropdowns are intentionally disabled to match the quote line item; only rates/min-cost/exchange rates are editable.
- `commanController.js` (L3275, L3278) stores **total line cost** in `threeD_material_cost1_per_cc` / `threeD_postprocess_cost1_per_cc`, whereas `ThreeDCostCalculator.jsx` treats them as per-cc unit rates.
- **CNC `commanController.js` vs `CostCalculator.jsx` field semantics:** `commanController.js` (L2904–L2927) writes **per-part** values into `cnc_material_cost1`, `cnc_threads_cost1`, `cnc_surface_finish_cost1`, `cnc_roughing_time_min`, `cnc_finishing_time_min`, and `cnc_finishing_cost1`, whereas `CostCalculator.jsx` (L277–L301) writes **line totals (`× qty`)** into `cnc_material_cost1`, `cnc_threads_cost1`, `cnc_surface_finish_cost1`, `cnc_roughing_time_min`, `cnc_finishing_time_min`, stores combined roughing+finishing in `cnc_roughing_cost1` without zeroing `cnc_finishing_cost1`, and `ThreadingTappingSection.jsx` has no `useEffect` syncing `totalThreadingCost` into `part`.
- See [issues-and-fixes.md](../issues-and-fixes.md) items #4, #5, and #6 for `break;` hiding materials, total-vs-rate / SF / margin / min-cost gaps, and backend validation notes.
