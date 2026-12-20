# ncr-detail-page screen (MES (shop floor))

User interface file `pages/ncr-detail-page.tsx` in the MES (shop floor) application.

## ncr-detail-page screen (MES (shop floor)) - buttons and actions

- **Delete** (handler `deleteMut.mutate`): calls DELETE /api/preci/qms/ncrs/:param/attachments/:param -> backend `inline` (modules/preci/routes/qms.ncrs.ts)
- **Save Concession** (handler `saveMut.mutate`): calls PATCH /api/preci/ncrs/:param -> backend `inline` (modules/preci/routes/ncr-capa.ts)
- **Cancel** (handler `setPromoteOpen`): changes what is shown on the screen (promoteOpen)
- **Add** (handler `addMut.mutate`): calls POST /api/preci/qms/ncrs/:param/approvers -> backend `inline` (modules/preci/routes/qms.capas.ts)
- **Approve &amp; Close NCR** (handler `signOffMut.mutate`): calls POST /api/preci/qms/ncrs/:param/sign-off -> backend `inline` (modules/preci/routes/qms.capas.ts)
- **Export PDF** (handler `import`)
- **Create CAPA now** (handler `window.dispatchEvent`)
- **Dismiss** (handler `updateMutation.mutate`): calls PATCH /api/preci/ncrs/:param -> backend `inline` (modules/preci/routes/ncr-capa.ts)
- **Yes, reopen** (handler `reopenReason.trim`): calls PATCH /api/preci/ncrs/:param -> backend `inline` (modules/preci/routes/ncr-capa.ts)
- **Yes, delete permanently** (handler `deleteMutation.mutate`): calls DELETE /api/preci/ncrs/:param
- **Save Changes** (handler `handleSaveEditFields`): calls PATCH /api/preci/ncrs/:param -> backend `inline` (modules/preci/routes/ncr-capa.ts)
- **Cancel** (handler `setShowEditFields`): changes what is shown on the screen (showEditFields)
- **Save Traceability** (handler `handleSaveTraceability`): calls PATCH /api/preci/ncrs/:param -> backend `inline` (modules/preci/routes/ncr-capa.ts)
- **Save Disposition** (handler `handleSaveDisposition`): calls PATCH /api/preci/ncrs/:param -> backend `inline` (modules/preci/routes/ncr-capa.ts)
- **Create JO** (handler `handleCreateRework`): calls POST /api/preci/projects/:param/repeat
- **Create Remake JO** (handler `handleCreateRework`): calls POST /api/preci/projects/:param/repeat
- **Save Investigation** (handler `handleSaveInvestigation`): calls PATCH /api/preci/ncrs/:param -> backend `inline` (modules/preci/routes/ncr-capa.ts)

## ncr-detail-page screen (MES (shop floor)) - data loaded

- GET /preci-project
- GET /api/preci/ncrs
- GET /api/users/options
- GET /api/preci/qms/capas
- GET /api/preci/projects
