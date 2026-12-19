# scheduling-page screen (MES (shop floor))

User interface file `pages/scheduling-page.tsx` in the MES (shop floor) application.

## scheduling-page screen (MES (shop floor)) - buttons and actions

- **Today** (handler `setViewStart`): changes what is shown on the screen (viewStart)
- **Save Quick Edit** (handler `handleSaveQuickEdit`): calls PATCH /api/preci/projects/:param/operations/:param; calls PATCH /api/preci/projects/:param
- **Open Full Job Detail** (handler `navigate`): goes to page /preci/job-orders/:param

## scheduling-page screen (MES (shop floor)) - data loaded

- GET /api/preci/projects
- GET /api/preci/machines
- GET /api/preci/timelogs
- GET /api/preci/mcs/status-map
- GET /api/preci/master-data
- GET /api/preci/holidays
- GET /api/preci/settings/working-days
