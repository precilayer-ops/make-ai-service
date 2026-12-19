# master-data-page screen (MES (shop floor))

User interface file `pages/master-data-page.tsx` in the MES (shop floor) application.

## master-data-page screen (MES (shop floor)) - buttons and actions

- **Add** (handler `openCreate`): opens Dialog
- **Name** (handler `toggleSort`)
- **Grades** (handler `toggleSort`)
- **Mat No.** (handler `toggleSort`)
- **Material** (handler `toggleSort`)
- **Description** (handler `toggleSort`)
- **Density** (handler `toggleSort`)
- **Hardness** (handler `toggleSort`)
- **Scale** (handler `toggleSort`)
- **Review** (handler `toggleSort`)
- **Hourly Rate (₹/hr)** (handler `toggleSort`)
- **PIN Status** (handler `toggleSort`)
- **Color** (handler `toggleSort`)
- **₹/Kg T1** (handler `toggleSort`)
- **₹/Kg T2** (handler `toggleSort`)
- **Cancel** (handler `closeDialog`)
- **Save** (handler `handleSave`): calls POST /api/preci/master-data; calls PATCH /api/preci/master-data/:param
- **Cancel** (handler `closePinDialog`)
- **Set Pin** (handler `handleSetPin`): calls POST /api/preci/master-data/:param/set-pin

## master-data-page screen (MES (shop floor)) - fields and columns

- Requires Manual Review = `gradeManualReview`
- Color = `manualReview`

## master-data-page screen (MES (shop floor)) - data loaded

- GET /api/preci/master-data
