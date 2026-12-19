# shift-planning-page screen (MES (shop floor))

User interface file `pages/shift-planning-page.tsx` in the MES (shop floor) application.

## shift-planning-page screen (MES (shop floor)) - buttons and actions

- **Today** (handler `setStartDate`): changes what is shown on the screen (startDate)
- **Export PDF** (handler `setPdfMachineIds`): opens Dialog
- **Working Calendar** (handler `setHolidayOpen`): opens Dialog
- **Templates** (handler `setTemplateOpen`): opens Dialog
- **Save** (handler `handleSave`): calls DELETE /api/preci/shift-roster/:param; calls POST /api/preci/shift-roster
- **Clear** (handler `handleClear`): calls DELETE /api/preci/shift-roster/:param; calls POST /api/preci/shift-roster
- **Save** (handler `handleSaveTpl`): calls POST /api/preci/shift-roster/templates
- **Apply** (handler `applyTpl.mutate`): calls POST /api/preci/shift-roster/templates/:param/apply
- **Cancel** (handler `setPdfOpen`): changes what is shown on the screen (pdfOpen)
- **Download PDF** (handler `exportPdf`)
- **Edit ${h.name}** (handler `setEditingHolidayId`): changes what is shown on the screen (editingHolidayId)
- **Delete ${h.name}** (handler `deleteHoliday.mutate`): calls DELETE /api/preci/holidays/:param -> backend `inline` (modules/preci/routes/holidays.ts)
- **Clear Mark** (handler `clearUnavail.mutate`): calls DELETE /api/preci/operator-unavailability/:param -> backend `inline` (modules/preci/routes/operatorUnavailability.ts)
- **Cancel** (handler `setUnavailEdit`): changes what is shown on the screen (unavailEdit)

## shift-planning-page screen (MES (shop floor)) - data loaded

- GET /api/preci/machines
- GET /api/preci/master-data
- GET /api/preci/shift-roster
- GET /api/preci/shift-roster/templates
- GET /api/preci/operator-unavailability
- GET /api/preci/holidays
- GET /api/preci/settings/working-days
