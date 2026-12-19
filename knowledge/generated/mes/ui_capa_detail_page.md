# capa-detail-page screen (MES (shop floor))

User interface file `pages/capa-detail-page.tsx` in the MES (shop floor) application.

## capa-detail-page screen (MES (shop floor)) - buttons and actions

- **Export PDF** (handler `import`)
- **Add** (handler `addApproverMut.mutate`): calls POST /api/preci/qms/capas/:param/approvers -> backend `inline` (modules/preci/routes/qms.capas.ts)
- **Sign Off** (handler `signOffMut.mutate`): calls POST /api/preci/qms/capas/:param/sign-off -> backend `inline` (modules/preci/routes/qms.capas.ts)
- **Link** (handler `linkNcrMut.mutate`): calls POST /api/preci/qms/capas/:param/link-ncr -> backend `inline` (modules/preci/routes/qms.capas.ts)
- **Record Effectiveness** (handler `effMut.mutate`): calls POST /api/preci/qms/capas/:param/effectiveness -> backend `inline` (modules/preci/routes/qms.capas.ts)

## capa-detail-page screen (MES (shop floor)) - data loaded

- GET /api/preci/qms/capas
- GET /api/users/options
- GET /api/preci/ncrs
