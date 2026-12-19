# preventive-maintenance-page screen (MES (shop floor))

User interface file `pages/preventive-maintenance-page.tsx` in the MES (shop floor) application.

## preventive-maintenance-page screen (MES (shop floor)) - buttons and actions

- **Generate Work Order** (handler `generateWOMut.mutate`): calls POST /api/preci/preventive-maintenance/plans/:param/generate -> backend `inline` (modules/preci/routes/preventiveMaintenance.ts)
- **Previous** (handler `setPlanPage`): changes what is shown on the screen (planPage)
- **Next** (handler `setPlanPage`): changes what is shown on the screen (planPage)
- **Start** (handler `startWOMut.mutate`): calls PATCH /api/preci/preventive-maintenance/work-orders/:param/start -> backend `inline` (modules/preci/routes/preventiveMaintenance.ts)
- **Complete (AS9100D)** (handler `setSelectedWO`): opens CompleteDialog
- **Cancel** (handler `confirm`): calls PATCH /api/preci/preventive-maintenance/work-orders/:param/cancel -> backend `inline` (modules/preci/routes/preventiveMaintenance.ts)
- **Previous** (handler `setWoPage`): changes what is shown on the screen (woPage)
- **Next** (handler `setWoPage`): changes what is shown on the screen (woPage)
- **Cancel** (handler `onClose`)
- **Submit** (handler `handleSubmit`): calls POST /api/change-password -> backend `changePassword` (routes/authRoutes.ts)
- **Complete & Close (AS9100D)** (handler `handleSubmit`): calls POST /api/change-password -> backend `changePassword` (routes/authRoutes.ts)
- **Close** (handler `onClose`)

## preventive-maintenance-page screen (MES (shop floor)) - fields and columns

- Type = `type`
- Status = `status`
- Search = `search`

## preventive-maintenance-page screen (MES (shop floor)) - data loaded

- GET /api/preci/machines
