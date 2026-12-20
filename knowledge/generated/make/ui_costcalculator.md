# CostCalculator screen (MAKE (ERP))

User interface file `Admin/CostCalculator/CostCalculator.jsx` in the MAKE (ERP) application.
Page route: `cost-calculator`.
Shown inside: AdminQuote, App.
Works with data: master_part_data_cnc.

## CostCalculator screen (MAKE (ERP)) - buttons and actions

- **Save changes to master_part_data_cnc** (handler `handleSavePartToMaster`): calls POST /api/v2/common/masters/cnc/master-part/save -> backend `saveOrUpdateMasterPartDataCNC` (routes/common/commonMastersRoutes.js): saves changes to master_part_data_cnc; shows: "Please enter quantity for the part!"; "Part "
- **Remove Part** (handler `handleRemovePart`)
- **Offset +10${UNITS.MM} each dimension** (handler `handleToggleLoadingMode`)
- **1.2x Stock multiplier (Excel default)** (handler `handleToggleLoadingMode`)
