# reports-page screen (MES (shop floor))

User interface file `pages/reports-page.tsx` in the MES (shop floor) application.

## reports-page screen (MES (shop floor)) - buttons and actions

- **Export** (handler `rows.map`)
- **Reset Filters** (handler `onClear`)
- **Export** (handler `Object.entries`)
- **Export** (handler `exportToExcel`)
- **Clear filters** (handler `setDtMonth`): changes what is shown on the screen (dtMonth)
- **Prev** (handler `setDtPage`): changes what is shown on the screen (dtPage)
- **Next** (handler `setDtPage`): changes what is shown on the screen (dtPage)

## reports-page screen (MES (shop floor)) - fields and columns

- Project Code = `familyCode`
- Job ID = `projectId`
- Type = `repeatType`
- Failure Category = `failureCategory`
- Needs Review = `needsReviewLabel`
- NCR # = `triggeringNcrId`
- Parent Job = `parentProjectId`
- Part = `partName`
- Qty = `qty`
- Status = `status`
- Project Date = `startDateFmt`
- RM Cost (₹) = `rmCost`
- Ext Proc Cost (₹) = `externalProcCost`
- Resource Cost (₹) = `resourceCost`
- Crew Cost (₹) = `crewCost`
- Total Cost (₹) = `totalCost`
- Qty Data = `qtyDataQuality`
- Project Code = `projectCode`
- Production Date = `productionDateFmt`
- Part Number = `partNumber`
- Target Unit Cost (₹) = `partTargetCost`
- Quality Cost (₹) = `qualityCostCol`
- Target Cost (₹) = `targetCost`
- Cost Delta (₹) = `costDelta`
- Cost Delta % = `costDeltaPct`
- Logged Hours = `totalLogHours`
- Produced Qty = `producedQty`
- Accepted Qty = `acceptedQty`
- Rejected Qty = `rejectedQty`
- FPY % = `fpyPct`
- Scrap % = `scrapRatePct`
- Cost / Good Part (₹) = `costPerGoodPart`
- Total Logs = `totalLogCount`
- Qty-Aware Logs = `qtyAwareLogCount`
- Window-Prorated = `proratedLabel`
- Month = `month`
- Month Key = `monthKey`
- Ext Proc Cost (₹) = `extProcCost`
- Quality Cost (₹) = `qualityCost`
- Hours = `totalHours`
- RM/Ext-Proc Fallback = `fallback`
- Count = `count`
- Percentage = `pct`
- Code = `code`
- Name = `name`
- Category = `category`
- Hourly Rate (₹) = `hourlyRate`
- Logged Hours = `loggedHours`
- Downtime Hours = `downtimeHours`
- Capacity Hours = `capacityHours`
- Utilization % = `utilizationPct`
- Effective Util % = `effectiveUtilPct`
- Worked Hours = `workedHours`
- Sessions = `sessions`
- Produced = `produced`
- Scrap % = `scrapPct`
- Available Hours = `availableHours`
- Reason = `reason`
- Top Machine = `topMachine`
- Date / Time = `dateTime`

## reports-page screen (MES (shop floor)) - other labels

Total Cost of Quality, Rework / Repair Cost, Remake Cost, In-Process Scrap, Use-As-Is / Concession, Rework Rate, Scrap Rate, Open Quality Jobs, Total Target Cost, Total RM Cost, Total Cost, Total Cost Delta, Avg Cost Delta %, Cost of Quality, Jobs Missing Target, Ready to Dispatch, Overdue, Total Worked, Active Resources, Total Sessions

## reports-page screen (MES (shop floor)) - data loaded

- GET /api/preci/reports/job-status
- GET /api/preci/reports/time-tracking
- GET /api/preci/reports/resource-utilization
- GET /api/preci/reports/delivery-performance
- GET /api/preci/reports/cycle-time
- GET /api/preci/reports/fulfillment
- GET /api/preci/reports/crew-performance
- GET /api/preci/reports/project-cost
