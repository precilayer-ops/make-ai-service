# Precilayer Data Dictionary & Verified Relational Topology

> **Source Basis:** Verified directly against Mongoose/TypeScript model files across:
> - `8xp_ndcs_make_backend/models/` (57 models)
> - `8xp_ndcs_sc_backend/model/` (11 models)
> - `precilayer-mes-system/` (`server/modules/preci/models/*.ts` + `shared/schemas/*.ts`)
> - `8xp_ndcs_quaoar_app/src/models/` (6 models + `src/controllers/controller.js`)
>
> All queries executed by Precibot are **strictly 100% READ-ONLY**.

## Database & Port Mapping
| Domain | Local / Dev DB (PIPL) | Port (PIPL Dev / Prod) | Primary Contents |
| :--- | :--- | :--- | :--- |
| **MAKE (ERP)** | `pipl-make-local` | `4000` (Dev) / `4001` (Prod) | Quotes, Sales Orders (`checkouts`), Invoices, Users, Companies, CNC & 3D Masters |
| **Supply Chain (SC)** | `pipl-sc-local` | `4002` (Dev) / `4003` (Prod) | Purchase Orders, Bills, Suppliers, Supplier RFQ Offers, PO Issues |
| **Quaoar CAD** | Shared MAKE DB | `4004` (Dev) / `4005` (Prod) | CAD B-Rep geometry & DFM cache (`staging_part_datas` + 5 feature tables) |
| **MES** | `precilayer-manage-local` | Separate MES service | Active shop-floor `pl_*` WIP, Job Orders, Machines, Timelogs, NCRs, CAPAs, Raw Stock, Tooling, PM |
| **AI Service** | `pipl-ai-service-local` | `4006` (Dev) / `4007` (Prod) | Conversations, messages, `audit_logs` (read/write) |

---

## 1. MAKE (ERP) Collections (`database="make"`)

### `quotes` (Customer RFQs & Converted Quotes)
* **Primary Key:** `_id` (`ObjectId`)
* **CRITICAL — NO `status` string field exists on `quotes`!** Use boolean flags + `quotationOutcome`:
  * `myorders` (`Boolean`, default `false`): `true` = converted to a Sales Order; `false` = unconverted RFQ/quote.
  * `isSent` (`Boolean`, default `false`), `isCancelled` (`Boolean`, default `false`), `isActive` (`Boolean`, default `true`), `isLogged` (`Boolean`, default `false`), `isEmailSent` (`Boolean`, default `false`), `isInvalidFiles` (`Boolean`, default `false`), `isRepeatOrderQuotation` (`Boolean`, default `false`), `isTargetCostActivated` (`Boolean`, default `false`), `isUpdatedByAdmin` (`Boolean`, default `false`), `isManualReviewRequiredAutomatedProcess` (`Boolean`, default `false`).
  * `quotationOutcome` (`String`, enum: `"WON"`, `"HOLD"`, `"LOST"`, no default), `quotationOutcomeReason` (`String`), `quotationOutcomeRemarks` (`String`).
* **Key Top-Level Fields:**
  * `RefId` (`String`): Quote identifier, e.g. `48GN` or `17AC`. **One quotation = one `RefId`.** Every revision of a quotation is a separate document with the same `RefId` and its own `version` number (0, 1, 2, ...). Example: `9GN` has 6 version documents but is ONE quotation. Always count distinct `RefId` when asked how many quotations there are; the document count is the number of versions. Sales orders created from a quote get their own reference, `S<RefId> V-<version>` (e.g. `S28GN V-0`) in `checkouts`.
  * `version` (`Number`), `projectName` (`String`), `selectedProcess` (`Number`, default `0`), `selectedShipMethod` (`Number`, default `3`).
  * `userId` (`ObjectId` → `users._id`): Customer buyer.
  * **`adminOwnerId` (`String`, default `""`)**: Assigned Sales Owner (`users._id` stored as **String**, NOT ObjectId).
  * `price1`, `price2`, `price3` (`Number`), `leadTime1`, `leadTime2`, `leadTime3`, `shippingCharge1/2/3`, `shippingDays1/2/3`, `orderCertificationsCost`, `orderWeightKg`, `userTargetCost`.
  * `currencySnapshot` (`{ customerRate, rateDate }`), `certifications[]` (`{ name, price, certificationType, review_required, id }`), `followers[]` (`ObjectId` → `users._id`), `createdAt`, `quoteCreatedAt`, `updatedAt`.
* **`partsData[]` (CRITICAL — ALL material, grade, finish, tolerance & heat-treatment specs live HERE, NOT in `staging_part_datas`!):**
  * Identity/Pricing: `linePartName`, `Notes`, `Qty` (`Number`, default `1`), `description`, `price1/2/3`, `hsn_sac`, `tax1/2`, `tax1/2Label`, `zohoTax1/2Id`.
  * **CNC Option Refs (`ObjectId`, default `null`):**
    * `cncMaterial` → `cnc_materials._id` (fields: `cnc_material`, `cnc_grade`)
    * `cncSurfaceFinish` → `cnc_surface_finishes._id` (field: `cnc_surface_finish`)
    * `cncHeatTreatment` → `cnc_heat_treatments._id` (field: `cnc_heat_treatment`)
    * `cncTolerance` → `cnc_tolerances._id` (field: `cnc_tolerance`)
    * `cncPartMarking` → `cnc_part_markings._id`
    * `cncReviewMyDesign` → `cnc_review_my_designs._id`
    * `cncInternalCorner` → `cnc_internal_corners._id`
  * **3D Printing Option Refs (`ObjectId`, default `null`):**
    * `threeDTechnology` → `threedtechnologies._id`
    * `threeDMachine` → `threedmachines._id`
    * `threeDMaterial` → `threedmaterials._id`
    * `threeDPostProcessing` → `threedpostprocessings._id`
  * **Snapshot & CAD Refs:**
    * `masterPartsDataCNCId` (`ObjectId` → `master_part_data_cncs._id`)
    * `masterPartsDataThreeDId` (`ObjectId` → `master_parts_data_threeds._id`)
    * `stagingPartsDataId` (`ObjectId` → `staging_part_datas._id`) — **Quaoar CAD geometry/DFM cache ONLY**.
  * Geometry/Files: `XDimensionValue`, `YDimensionValue`, `ZDimensionValue`, `partVolume`, `selectedFile`, `twoDFile`, `s3QrFileUrl`, `thumbnail`, `jsonFileUrl`, `gltfPlainFileUrl`, `gltfColoredFileUrl`, `isOutOfSpec`.

### `checkouts` (Confirmed Customer Sales Orders / SOs)
* **Primary Key:** `_id` (`ObjectId`)
* **Foreign Keys:** `userId` (`ObjectId` → `users._id`), `quoteId` (`ObjectId` → `quotes._id`), `transactionId` (`ObjectId` → `transactions._id`).
* **Status & Dates:** `status` (`String`, **free-text, no enum**), `isCompleted` (`Boolean`, default `false`), `isCancelled` (`Boolean`, default `false`), `completedOn` (`Date`), `customerExpectedDeliveryDate` (`Date`), `holdReason`, `holdRemarks`.
* **Key Fields:** `RefId` (`String`), `purchaseOrderNumber`, `purchaseOrderId`, `subTotal`, `tax`, `tax2`, `shippingCharge`, `orderCertificationsCost`, `adjustmentValue`, **`adminOwnerId` (`String`, default `""`)**, `currencySnapshot`, `mesIntegration` (`{ status: "pending"|"succeeded"|"failed"|"disabled", salesOrderId, projectCode, syncedAt, jobs[] }`), `paymentDetails` (`{ stripePaymentId, customerId, amountPaid, paymentMethod, paymentStatus }`), `refundAmount`, `refundReason`, `qualityRating`, `valueForMoneyRating`, `overAllRating`.

### `invoices` (Customer Billing Invoices)
* **Primary Key:** `_id` (`ObjectId`)
* **Foreign Keys:** `userId` (`ObjectId` → `users._id`), **`salesOrderId` (`ObjectId` → `checkouts._id`)**. *(Invoices link to `checkouts`, NOT directly to `quotes`.)*
* **Status & Flags:** `status` (`String`, required, default `"draft"`, **no enum**), `isSent`, `isShippingEmailSent`, `isPaid`, `isApproved`, `zoho_sync_status` (enum: `"pending"`, `"synced"`, `"failed"`, `"deleted"`).
* **Dates:** `sentDate`, `paymentDate`, `dueDate`, `deliveryDate`, `shippedDate`, `createdAt`, `updatedAt`.
* **Key Fields:** `invoiceNumber`, `erpInvoiceNumber`, `zohoInvoiceNumber`, `invoiceTotalAmount`, `paymentTerm` (`Number`), `partsData[]` (`{ partItemId, shippedQty, rate, tax_percent, hsn_sac }`), **`adminOwnerId` (`String`, default `""`)**, `deliveryTrackingLink`, `shippingCarrier`, `trackingStatus`, `invoiceCurrencySnapshot`.

### `users` & `companies` & `organizationsetups`
* **`users`:** `_id`, `firstName`, `lastName`, `email` (unique), `userType` (enum: `'user'`, `'admin'`), `accountStatus` (enum: `'Active'`, `'Inactive'`), `companySiteId` (`ObjectId` → `companies._id`), `roleId` (`ObjectId` → `roles._id`), `defaultUnit` (`'inch'`/`'millimeter'`), `purchaseValueYearToDate`, `lastPoDate`.
* **`companies`:** `_id`, `companyName` (unique), `domain` (unique), `suffix`, `country`, `currency` (default `'USD'`), `status`, `paymentTerm`, `taxes`, `taxes2`, `zohoCustomerId`, `vatNumber`, `companyInvoiceEmail`, `companyEmail`.
* **`organizationsetups`:** `_id`, `organizationName`, `organizationCurrency`, `organizationCurrencySymbol`, `enableAiServices`, `enableSalesOrderMesIntegration`, `invoicePrefix` (default `"DLSI"`), `supplierPrefix`, `supplierCounter`.

### Other Core MAKE Collections
* **`master_part_data_cncs`:** Denormalized CNC cost/spec snapshot (`stagingPartsDataId` → `staging_part_datas._id`, `cnc_material`, `cnc_grade`, `cnc_surface_finish`, `cnc_heat_treatment`, `cnc_tolerance`, `cnc_qty`, `cnc_unit_Cost1/2/3`, `cnc_line_Cost1/2/3`, `cnc_lead_time1/2/3`, `cnc_part_Marking` [capital `M`!]).
* **`master_parts_data_threeds`:** Denormalized 3D snapshot (`stagingPartsDataId` → `staging_part_datas._id`, `threeD_Technology_Process`, `threeD_Material`, `threeD_Surface_Finish`, `threeD_ismetal`, `threeD_material_densit_gms_cm3` [typo: missing `y`], `threeD_part_weight_kg`, `threeD_lead_time1/2/3`).
* **`sales_order_expenses`:** `salesOrderId` → `checkouts._id`, `expenseCategory` (`"EXTERNAL_PROCESS"|"LOGISTICS"|"OTHER"`), `expenseType`, `planType` (`"PLANNED"|"UNPLANNED"`), `amount`, `amountWithTax`, `date`. *(Note: `createdBy` has lowercase ref `"user"` instead of `"User"`.)*
* **`milestones`:** `salesOrderId` → `checkouts._id`, `deliverable`, `startDate`, `endDate`, `criticality` (`"Low"|"Medium"|"High"|"Critical"`), `status` (`"Active"|"Cancelled"|"Completed"`), `completionDate`, `assignedEmail`.
* **`transactions`:** `orderId` → **`quotes._id`** *(NOT `checkouts`!)*, `status`, `customer`, `paymentMethod`, `amount`, `amountReceived`.
* **`roles`:** `name` (unique), `permissions` (Map of `0`/`1`/`2`), `isSystem`.
* **`issues`:** `orderId` → `checkouts._id`, `RefId`, `isPartIssue`, `issueDescription`, `isIssueClosed`. *(Legacy refs inside `partsWithIssue[]` point to removed models.)*
* **`addresses`**, **`billingaddresses`**, **`organizationaddresses`**, **`bulkpricings`** (`qty`, `percentage`), **`shipping_rates`**, **`currencymasters`**, **`currencyexchangerates`**, **`hsnsacmodels`**, **`zohosettings`**, **`zohowebhookevents`**, **`stripeevents`**, **`shipsagarwebhookevents`**, **`invoicecounters`**, **`qoutecounters`** (typo: `Qoute`).

### CNC & 3D Printing Master Collections (MAKE)
* **CNC:** `cnc_materials` (`cnc_material`, `cnc_grade`, `cnc_material_density_gms_cm3`, `cnc_material_per_kg_cost1/2/3`, `cnc_process_lead_time1/2/3`), `mastercncmaterials`, `cnc_machines` (`cnc_machine`, `cnc_per_hr_cost1/2/3`, `cnc_max_paltform_diameter_mm` [typo: `paltform`], `cnc_single_part_max_wt_kg`), `cnc_material_machine_mrrs` (`machineId`, `materialId`, `cnc_roughing_MRR_mm3_per_min`, `cnc_finishing_MRR_mm3_per_min`), `cnc_surface_finishes` (`cnc_surface_finish`, `cnc_sf_per_kg_cost1/2/3`, `cnc_sf_min_cost1/2/3`, `cnc_sf_lead_time1/2/3`), `cnc_heat_treatments` (`cnc_heat_treatment`, `cnc_ht_per_kg_cost1/2/3`, `cnc_ht_min_cost1/2/3`, `cnc_ht_lead_time1/2/3`), `cnc_tolerances` (`cnc_tolerance`, `cnc_tol_per_instance_pc_factor`, `cnc_tol_2D_dwg_required`), `cnc_certifications`, `cnc_internal_corners`, `cnc_part_markings`, `cnc_review_my_designs`.
* **3D Printing:** `threedtechnologies` (`name`, `technologyType`, `machines[]`), `threedmachines` (`name`, `dimensions`, `materials[]`), `threedmaterials` (`name`, `costPerCC1/2/3`, `minCost1/2/3`, `density`, `postProcess[]`), `threedpostprocessings` (`name`, `costPerCC1/2/3`, `color`, `manualReviewRequired`), `threedleadtimes`, `threedmetalccs`, `threed_certifications`, `certifications`.

---

## 2. Quaoar CAD Geometry Cache (Shared MAKE DB)
Quaoar (`8xp_ndcs_quaoar_app/src/controllers/controller.js`) writes **ONLY geometry, bounding boxes, feature counts/areas, and DFM metrics** — **NO material specs, NO pricing, and NO RFQ/order FKs.**
* **`staging_part_datas`:** `file`, `unitScaleFactor`, `originalUnitString`, `name`, `processingTime`, `type`, `warnings`, `numVertices/Edges/Faces/3dMilledFaces/Solids`, `bboxDx/Dy/Dz_mm` & `_in`, `totalEdgeLength`, `totalFaceArea`, `total3dFaceArea`, `totalVolume_mm3`, `bounding_box_volume_mm3/in3`, `maxDiameter`, `max_length`, `features_*`, `no_of_features`, `dfm_faceAccessibility_*`, `dfm_edgeAccessibility_*`, `dfm_thicknessAnalysis_minThickness/maxThickness`, `dfm_clearanceAnalysis_minClearance/maxClearance`, `dfm_LD_ratio_turned_part`.
* **Feature Detail Tables (all link via `stagingPartsDataId`):** `feature_holes_tables`, `feature_axisbores_tables`, `feature_shafts_tables`, `nvgrooves_tables`, `semantic_codes_warnings`.

---

## 3. Supply Chain (SC) Collections (`database="sc"`)
* **`purchaseorders`:** `_id`, `pORefId`, `salesOrderId` (MAKE SO link), `supplierRfqOfferId` → `supplierrfqoffers._id`, `supplierId` → `suppliercompanies._id`, **`adminOwnerId` (`String`, default `""`)**, `status` (`String`, **no enum**), `isCompleted`, `isNoPO`, `isPoAccepted`, `deliveryDate`, `shippedDate`, `completedOn`, `expectedShippingDates[]`, `totalAmount`, `adjustmentValue`, `qualityRating`, `valueForMoneyRating`, `overAllRating`. *(No `overdue` boolean — compute from `deliveryDate` / `expectedShippingDates`.)*
* **`bills`:** `_id`, `billNumber`, `erpBillNumber`, `zohoBillNumber`, `supplierBillNumber` (unique), `supplierId` → `suppliercompanies._id`, `purchaseOrderId` → `purchaseorders._id`, **`adminOwnerId` (`String`, default `""`)**, `status` (`String`, required, **no enum**), `isPaid`, `isApproved`, `isRejected`, `remittanceDate`, `deliveryDate`, `shippedDate`, `paymentTerm`, `billTotalAmount`, `zoho_sync_status`.
* **`suppliercompanies`:** `_id`, `supplierRefId` (unique), `companyName` (unique), `status` (enum: `'Active'`, `'Inactive'`), `currency`, `paymentTerm`, `materialsAvailable[]`, `surfaceFinishAvailable[]`, `toleranceAvailable[]`, `surfaceTreatmentAvailable[]`, `partMarkingAvaliable[]` [typo: `Avaliable`], `typeOfServices[]`, `zohoVendorId`.
* **`supplierusers`:** `_id`, `supplierId` → `suppliercompanies._id`, `firstName`, `lastName`, `email` (unique), `userType` (`'user'|'admin'`), `role` (`'general'|'admin'`), `accountStatus` (`'Active'|'Inactive'`).
* **`rfqoffers`:** `quotationId`, `quotationRefId`, `selectedProcess`, `projectName`, **`adminOwnerId` (`String`, default `""`)**, `rfqOfferStatus`, `type` (`"offer"|"rfq"|null`), `leadTime1/2/3`, `totalAmount1/2/3`, `partsData[]`.
* **`supplierrfqoffers`:** `supplierId` → `suppliercompanies._id`, `rfqOfferId` → `rfqoffers._id`, `supplierRFQRefId`, `status` (`String`, no enum), `isSelected`, `isReceived`, `isOfferDeclined`, `isDeclined`, `price`, `offerPrice`, `leadTime`.
* **`poissues`:** **`orderId` (`ObjectId` → `purchaseorders._id`, NOT `purchaseOrderId`!)**, **`isIssueClosed` (`Boolean`, default `false` — NO `status` string!)**, `isPartIssue`, `issueDescription`, `partsWithIssue[]`, `qualityRelatedIssue[]`, `orderRelatedIssue[]`.
* **Other SC:** `billcounters`, `supplieremails`, `zohowebhookevents`.

---

## 4. MES Shop-Floor Collections (`database="mes"`)
> **IMPORTANT:** Always query the active **`pl_*`** collections below (plus `timelogs`, `downtimelogs`, `qualityinspections`). Ignore legacy duplicate collections (`projects`, `joborders`, `machines`, `nonconformances`, `capas`, `purchaseorders`).

* **`pl_projects` (Primary WIP Job Order):** `projectId` (unique), `baseProjectId`, `erpSalesOrderId`, `erpPartId`, `erpProjectId`, `supplierName`, `supplierPoNumber`, `supplierEtd`, `status` (`"Unplanned"|"Planned"|"In Programming"|"Ready for Production"|"In Production"|"QC"|"In External Processing"|"In QC"|"On Hold"|"Ready to Dispatch"|"Dispatched"|"Cancelled"`), `manufacturingMode` (`"Inhouse"|"Outsourced"`), `priority` (`"Low"|"Medium"|"High"|"Urgent"`), `material`, `grade`, `partNumber`, `partName`, `drawingNumber`, `totalQty`, `rmStatus`, `startDate`, `dueDate`, `prodCompleteDate`, `operations[]`, `qcpItems[]`, `pdiRecords[]`, `finalProducedQty/AcceptedQty/RejectedQty`.
* **`pl_job_orders`:** `jobKey` (unique), `projectId`, `projectRef` → `pl_projects._id`, `processType`, `priority`, `status` (`"Todo"|"InProgress"|"Blocked"|"Done"|"InQC"|"Dispatch"|"Closed"`), `routing[]`, `dueDate`.
* **`pl_machines`:** `code` (unique), `name`, `category` (`"CNC_MILL"|"CNC_LATHE"|"QA_CMM"|"OTHER"`), `status` (`"Available"|"Running"|"Down"|"Maintenance"|"Reserved"|"Retired"`), `hourlyRate`, `capacityHoursPerDay`, `lastMaintenanceDate`, `nextMaintenanceDue`, `nextCalibrationDue`.
* **`timelogs`:** `jobOrderId` → `pl_job_orders._id`, `employeeId` → `users._id`, `projectId`, `jobKey`, `machineCode`, `operatorName`, `shiftType` (`'Day'|'Night'|'OT'`), `clockInTime`, `clockOutTime`, `totalHours`, `totalCost`, `qtyProduced`, `qtyAccepted`, `qtyRejected`, `approved`.
* **`downtimelogs`:** `reason`, `durationMinutes`, `date`, `shift` (`'Day'|'Night'|'OT'`), `machineCode`, `projectId`, `operatorName`, `notes`.
* **`pl_ncrs`:** `ncrNumber`, `jobOrderId`, `projectRef` → `pl_projects._id`, `source` (`'InProcess'|'Incoming'|'Final'|'Outsourced'|'Supplier'`), `severity` (`'Minor'|'Major'|'Critical'`), `status` (`'open'|'investigating'|'action_pending'|'closed'`), `disposition` (`'Rework'|'Repair'|'Scrap'|'UseAsIs'|'ReturnToSupplier'`), `quantityAffected`, `defect`, `rootCause`, `correctiveAction`, `preventiveAction`, `reportedDate`, `dueDate`, `closedDate`, `capaId` → `pl_capas._id`.
* **`pl_capas`:** `capaNumber`, `ncrIds[]`, `severity`, `status` (`'open'|'investigating'|'implemented'|'verifying'|'closed'|'cancelled'`), `targetDate`, `effectivenessVerificationDate`, `closedDate`.
* **`qualityinspections`:** `jobOrderId`, `projectRef`, `inspectionType` (`'first_article'|'in_process'|'final'|'receiving'|'supplier'`), `status` (`'pending'|'in_progress'|'passed'|'failed'|'conditional'`), `overallResult`, `qcBoardStage`, `inspectionDate`.
* **`pl_raw_materials`:** `stockId` (unique), `stockType`, `material`, `grade`, `supplier`, `poNumber`, `heatNumber`, `batchNumber`, `materialCertNo`, `status` (`"Ordered"|"Pending Inspection"|"In Stock"|"Partially Used"|"Fully Used"|"Returned"|"Rejected"`), `quarantineHold`.
* **`pl_tool_assemblies`:** `assemblyCode` (unique), `name`, `toolDefinitionId`, `holderType`, `reachClass`, `coolantRequirement`, `cribLocation`, `qtyAvailable`, `qtyInUse`, `qtyAtRegrind`, `qtyAtRepair`, `qtyScrapped`.
* **`pl_pm_plans` & `pl_pm_work_orders`:** `resourceId` → `pl_machines._id`, `scheduledDate`, `status` (`"Scheduled"|"Overdue"|"In Progress"|"Completed"|"Cancelled"`), `actualDurationMinutes`, `nextDueDate`.
* **Other Active MES:** `pl_rfqs`, `pl_supplier_job_cards`, `pl_tool_definitions`, `pl_tool_sets`, `pl_tool_reservations`, `pl_machine_tool_slots`, `pl_material_movements`, `pl_mcs`.

---

## End-to-End Business Lifecycle
* **Customer & Quote Entry:** `companies` (Zoho customer) → `users` (client user via `companySiteId`) → `quotes` (per client user via `userId`; company is linked automatically through the user).
* **Customer / Revenue Flow:** `quotes` → `checkouts` (Sales Order via `quoteId`) → `invoices` (via `salesOrderId`).
* **Supplier / Procurement Flows (from `quotes`):**
  * `quotes` → `rfqoffers` (`type: "rfq"`, via `quotationId`) → `supplierrfqoffers` (via `rfqOfferId`) → `purchaseorders` (via `supplierRfqOfferId`) → `bills` (via `purchaseOrderId`).
  * `quotes` → `rfqoffers` (`type: "offer"`, via `quotationId`) → `supplierrfqoffers` (via `rfqOfferId`) → `purchaseorders` (via `supplierRfqOfferId`) → `bills` (via `purchaseOrderId`).

## Verified Foreign Key Join Map
* `users._id` ← `quotes.userId`, `checkouts.userId`, `invoices.userId` (and stored as **String** in `adminOwnerId` on `quotes`, `checkouts`, `invoices`, `purchaseorders`, `bills`, `rfqoffers`)
* `companies._id` ← `users.companySiteId`
* `quotes._id` ← `checkouts.quoteId`, `transactions.orderId`
* `checkouts._id` ← `invoices.salesOrderId`, `sales_order_expenses.salesOrderId`, `milestones.salesOrderId`, `issues.orderId`
* `quotes.partsData[].cncMaterial` → `cnc_materials._id` (`cnc_material`, `cnc_grade`)
* `quotes.partsData[].cncSurfaceFinish` → `cnc_surface_finishes._id` (`cnc_surface_finish`)
* `quotes.partsData[].cncHeatTreatment` → `cnc_heat_treatments._id` (`cnc_heat_treatment`)
* `quotes.partsData[].cncTolerance` → `cnc_tolerances._id` (`cnc_tolerance`)
* `quotes.partsData[].stagingPartsDataId` → `staging_part_datas._id` (CAD geometry/DFM ONLY)
* `suppliercompanies._id` ← `purchaseorders.supplierId`, `bills.supplierId`, `supplierrfqoffers.supplierId`, `supplierusers.supplierId`
* `purchaseorders._id` ← `bills.purchaseOrderId`, `poissues.orderId`
* `pl_projects._id` ← `pl_job_orders.projectRef`, `pl_ncrs.projectRef`, `qualityinspections.projectRef`
