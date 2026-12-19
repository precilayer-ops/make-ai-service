# time-tracking-page screen (MES (shop floor))

User interface file `pages/time-tracking-page.tsx` in the MES (shop floor) application.

## time-tracking-page screen (MES (shop floor)) - buttons and actions

- **Clear** (handler `setTimerSearch`): changes what is shown on the screen (timerSearch)
- **Stop** (handler `stopMutation.mutate`): calls POST /api/preci/timelogs/stop
- **Export CSV** (handler `downloadCSV`)
- **Clear** (handler `setLogSearch`): changes what is shown on the screen (logSearch)

## time-tracking-page screen (MES (shop floor)) - other labels

Material, RM Status

## time-tracking-page screen (MES (shop floor)) - data loaded

- GET /api/preci/master-data
- GET /api/preci/machines
- GET /api/preci/projects
- GET /api/preci/timelogs
