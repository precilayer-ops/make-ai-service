# Business Rules & Domain Logic Specifications

This document governs how Precibot interprets business metrics, database routing, and manufacturing KPIs across **MAKE (ERP)**, **Supply Chain (SC)**, and **MES**.

## 1. Instance & Organization Isolation
- **PIPL (Precilayer India Private Limited):** `pipl-make-local` (ERP), `pipl-sc-local` (SC), `precilayer-manage-local` (MES), `pipl-ai-service-local` (AI). Primary currency: **INR (`₹`)**.
- **NDCS (Next Day Custom Solutions / Dainsta):** `ndcs-make-local` (ERP), `ndcs-sc-local` (SC). Primary currency: **EUR (`€`) / USD (`$`)**.
- Always read the live currency code/symbol from `organizationsetups` (`organizationCurrency`, `organizationCurrencySymbol`).

## 2. Database Routing Rules (Strictly 100% Read-Only)
1. **MAKE (ERP) DB (`database="make"`):**
   - Quotes/RFQs (`quotes` — NO `status` string field; use booleans `myorders`, `isSent`, `isCancelled`, `isActive` + `quotationOutcome`), Confirmed Sales Orders (`checkouts`), Customer Invoices (`invoices` linked via `salesOrderId → checkouts._id`), Customers (`users`, `companies`), CNC & 3D Masters (`cnc_materials`, `cnc_surface_finishes`, `cnc_heat_treatments`, `cnc_tolerances`, `cnc_machines`, `threedmaterials`, etc.), CAD Geometry Cache (`staging_part_datas`).
2. **Supply Chain (SC) DB (`database="sc"`):**
   - Purchase Orders (`purchaseorders`), Approved Vendors (`suppliercompanies`), Supplier Bills (`bills`), Supplier RFQ Offers (`rfqoffers`, `supplierrfqoffers`), PO Issues (`poissues` linked via `orderId → purchaseorders._id`, flag `isIssueClosed`).
3. **MES Shop-Floor DB (`database="mes"`):**
   - Active WIP Job Orders (`pl_projects`, `pl_job_orders`), Machines (`pl_machines`), Operator Time (`timelogs`), Downtime (`downtimelogs`), Quality (`pl_ncrs`, `pl_capas`, `qualityinspections`), Raw Material Stock (`pl_raw_materials`), Tool Crib (`pl_tool_assemblies`), Preventive Maintenance (`pl_pm_plans`, `pl_pm_work_orders`).
   - Always query **`pl_*`** collections, never legacy duplicates (`projects`, `joborders`, `machines`, `nonconformances`, `capas`).

## 3. Core Metric Definitions
- **Material / Finish / Heat-Treatment Usage on Quotations:**
  - Always aggregate from **`quotes.partsData[]`** (`cncMaterial` → `cnc_materials`, `cncSurfaceFinish` → `cnc_surface_finishes`, `cncHeatTreatment` → `cnc_heat_treatments`, `cncTolerance` → `cnc_tolerances`, `threeDMaterial` → `threedmaterials`) using `aggregate_database_records`.
  - **NEVER** query `staging_part_datas` for material, grade, finish, or heat-treatment data — Quaoar stores geometry/DFM only.
- **Confirmed Sales Order (SO) vs RFQ:**
  - **Unconverted RFQ/Quote:** `quotes.myorders` is `false`/`null` and `quotes.isCancelled` is not `true`.
  - **Confirmed SO:** `quotes.myorders == true` (and the SO execution record lives in `checkouts` with `checkouts.quoteId → quotes._id`).
- **Overdue PO / SO Rules:**
  - Neither `purchaseorders` nor `checkouts` has an `overdue` boolean — compute overdue by comparing `deliveryDate` / `customerExpectedDeliveryDate` against today for non-completed, non-cancelled orders.
- **Annual / Monthly Sales Revenue:**
  - Sum of `price1` for confirmed, non-cancelled quotes (`myorders == true`, `isCancelled != true`), or `invoiceTotalAmount` from `invoices` when asked specifically about **invoiced** totals.
- **Quote-to-Order Conversion Rate:**
  - `(Count of quotes with myorders == true and isCancelled != true) / (Total non-cancelled quotes) × 100%`.
- **Sales Owner Filtering:**
  - `adminOwnerId` is stored as a **`String`** (`users._id` as string, default `""`) on `quotes`, `checkouts`, `invoices`, `purchaseorders`, `bills`, and `rfqoffers`.
- **Billed Purchase Order:**
  - A PO in `purchaseorders` is considered billed when `bills` has a matching `purchaseOrderId` with `isApproved == true` or `status == "approved"`.
- **Top Customers Ranking:**
  - Ranked by `order_count` descending, then `total_spent` descending.

## 4. Security & Grounding Mandates
- All database access across MAKE, SC, and MES is **100% read-only** (`find`, `find_one`, `aggregate`, `count_documents`).
- Never invent collection names, field names, SQL queries, or demo/sample rows. If a query returns `0` matching records, report `0` matching records.
