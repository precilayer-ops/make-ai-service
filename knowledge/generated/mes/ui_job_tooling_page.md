# job-tooling-page screen (MES (shop floor))

User interface file `pages/job-tooling-page.tsx` in the MES (shop floor) application.

## job-tooling-page screen (MES (shop floor)) - buttons and actions

- **Add Tool** (handler `setAddForm`): opens Dialog
- **Reserve** (handler `updateMut.mutate`): calls PATCH /api/preci/tools/reservations/:param
- **Release** (handler `confirm`): calls POST /api/preci/tools/reservations/:param/release -> backend `inline` (modules/preci/routes/mcs.ts)
- **Picked** (handler `updateMut.mutate`): calls PATCH /api/preci/tools/reservations/:param
- **Cancel** (handler `setAddOpen`): changes what is shown on the screen (addOpen)

## job-tooling-page screen (MES (shop floor)) - data loaded

- GET /api/preci/projects
- GET /api/preci/machines
- GET /api/preci/tools/assemblies
- GET /api/preci/tools/job-pack
