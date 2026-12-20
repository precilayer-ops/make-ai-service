# raw-materials-page screen (MES (shop floor))

User interface file `pages/raw-materials-page.tsx` in the MES (shop floor) application.

## raw-materials-page screen (MES (shop floor)) - buttons and actions

- **Cancel** (handler `setShowReceive`): changes what is shown on the screen (showReceive)
- **Cancel** (handler `setShowInspect`): changes what is shown on the screen (showInspect)
- **Withdrawal History** (handler `openHistory`): opens Dialog
- **Material Test Certificate (MTC)** (handler `setMtcItem`): opens Dialog
- **Receive** (handler `setReceiveItem`): opens a dialog or panel (showReceive)
- **Inspect** (handler `setInspectItem`): opens a dialog or panel (showInspect)
- **Withdraw** (handler `openWithdraw`): opens Dialog
- **Reject delivery** (handler `openStatusAction`)
- **Return to supplier** (handler `openStatusAction`)
- **Edit** (handler `openEdit`): opens Dialog
- **Delete** (handler `confirm`): calls DELETE /api/preci/raw-materials/:param -> backend `inline` (modules/preci/routes/rawMaterials.ts)
- **Cancel** (handler `setShowForm`): changes what is shown on the screen (showForm)
- **Submit** (handler `handleSubmit`): calls POST /api/change-password -> backend `changePassword` (routes/authRoutes.ts)
- **Cancel** (handler `setShowWithdraw`): changes what is shown on the screen (showWithdraw)
- **Withdraw** (handler `handleWithdraw`): calls POST /api/preci/raw-materials/:param/withdraw -> backend `inline` (modules/preci/routes/rawMaterials.ts)
- **Cancel** (handler `setStatusActionItem`): changes what is shown on the screen (statusActionItem)
- **Close** (handler `setShowMtcDialog`): changes what is shown on the screen (showMtcDialog)

## raw-materials-page screen (MES (shop floor)) - fields and columns

- Packaging intact & undamaged = `packagingOk`
- Material identification / tags match PO = `identificationOk`
- Dimensional check (size, OD/ID, length) within spec = `dimensionalOk`
- Visual check — no rust, dents, cracks, surface defects = `visualOk`
- Certificate of Conformity (CoC) received = `certCoCReceived`
- Material Test Certificate (MTC / EN 10204 3.1) received = `certMtcReceived`
- MTC heat / batch number matches material & PO spec = `mtcMatchesSpec`
- Search = `search`

## raw-materials-page screen (MES (shop floor)) - other labels

Material *, Grade *, Supplier

## raw-materials-page screen (MES (shop floor)) - data loaded

- GET /api/preci/raw-materials
- GET /api/preci/raw-materials/master-suggestions
- GET /api/preci/projects
- GET /api/suppliers
