# MES Application (`precilayer-mes-system`)

> **Source Basis:** 100% code-verified against `precilayer-mes-system/server/modules/preci/` and `shared/schemas/`.

## 1. Active vs Legacy Collections (CRITICAL)
* **Active Preci collections (`pl_*`):** `pl_projects` (**actual Job Order entity!**), `pl_project_codes` (**1 Sales Order = 1 doc**), `pl_job_orders` (secondary split sub-JO), `pl_machines`, `pl_ncrs`, `pl_capas`, `pl_raw_materials`, `pl_material_movements`, `pl_tool_definitions`, `pl_tool_assemblies`, `pl_tool_sets`, `pl_tool_movements`, `pl_tool_reservations`, `pl_machine_tool_slots`, `pl_crib_locations`, `pl_pm_plans`, `pl_pm_work_orders`, `pl_shift_rosters`, `pl_shift_templates`, `pl_operator_unavailability`, `pl_holidays`, `pl_rfqs`, `pl_supplier_job_cards`, `pl_mcs`.
* **Active unprefixed collections (from `shared/schemas/`):** `timelogs`, `downtimelogs`, `qualityinspections`.
* **Legacy duplicate collections (IGNORE these):** `projects`, `joborders`, `machines`, `nonconformances`, `capas`.

## 2. Core Workflows
1. **ERP/Sales Order Sync (`POST /api/preci/integrations/sales-orders`, `x-api-key`):**
   * `1 Sales Order = 1 pl_project_codes` doc (`erpSalesOrderId`, `erpSource: "erp"`).
   * `1 Part = 1 pl_projects` doc (`erpSalesOrderId`, `erpPartId`, `erpProjectId`).
   * **Feasibility Gate:** new ERP `pl_project_codes` start at `feasibilityStatus: "pending"` → `"submitted"` → `"approved"` (blocks writes until approved).
   * `pl_projects.manufacturingMode`: `"Inhouse" | "Outsourced"`.
2. **Shop-Floor Execution (`timelogs`, `downtimelogs`, Operator Kiosk):**
   * Open timelogs have `clockOutTime: { $exists: false }`.
   * Stopping with `productionComplete: true` writes `finalProducedQty`/`finalRejectedQty` to `pl_projects`.
   * Stopping with `qtyRejected > 0` auto-creates an NCR (`autoNcrId`).
   * Kiosk auth: PIN → 10-min HMAC-SHA256 token (3 attempts → 5-min lockout).
3. **Quality (`qualityinspections`, `pl_ncrs`, `pl_capas`, PDI, Quarantine):**
   * `pl_ncrs` auto-numbered `NCR-000001`; `source`: `InProcess|Incoming|Final|Outsourced|Supplier`; `status`: `open|investigating|action_pending|closed`; `disposition`: `Rework|Repair|Scrap|UseAsIs|ReturnToSupplier`.
   * `pl_capas` auto-numbered `CAPA-000001`; auto-sets `effectivenessVerificationDate = targetDate + 60 days`.
   * **PDI Dispatch Gate:** blocks `Ready to Dispatch`/`Dispatched` unless latest `pdiRecords` passed (or conditional with `concessionNote`).
   * **Lot Quarantine:** sets `quarantineHold: true` and `quarantinedByNcrId` on `pl_raw_materials`.
4. **Resources & Outsourced:**
   * `pl_machines` (`Available|Running|Down|Maintenance|Reserved|Retired`), `pl_pm_work_orders` (`Scheduled|Overdue|In Progress|Completed|Cancelled`), `pl_raw_materials` (`Ordered|Pending Inspection|In Stock|Partially Used|Fully Used|Returned|Rejected`), `pl_tool_assemblies` (`qtyAvailable`, `qtyInUse`, `qtyAtRegrind`, `qtyAtRepair`, `qtyScrapped`).
   * `pl_rfqs` served at **`/api/rq`** (NOT `/api/preci/rfq`); `pl_supplier_job_cards` route is currently unmounted.

## 3. MES Reports & Gotchas
* Reports under `/api/preci/reports` (`requireAuth`): `/job-status`, `/time-tracking`, `/resource-utilization`, `/delivery-performance`, `/cycle-time`, `/fulfillment`, `/crew-performance`, `/project-cost`, `/cost-of-quality`, `/actual-vs-planned`.
* **Shift enum mismatch:** `ShiftRoster`/`Project`/`Machine` use `Day|DayOT|Night|NightOT`; `ShiftTemplate`/`TimeLog`/`DowntimeLog` use `Day|Night|OT`.
* **Orphaned routes:** `joborders.ts`, `jobs.ts`, `operations.ts`, `clocks.ts`, `qms.docs.ts`, `pricing.compute.ts`, `supplier-jobcards.ts` are unmounted.
