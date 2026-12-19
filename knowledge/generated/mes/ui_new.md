# New screen (MES (shop floor))

User interface file `features/preci/projects/New.tsx` in the MES (shop floor) application.

## New screen (MES (shop floor)) - buttons and actions

- **Back to Job Orders** (handler `setLocation`): changes what is shown on the screen (location)
- **Create Another** (handler `setCreatedJob`): changes what is shown on the screen (createdJob)
- **Back** (handler `setLocation`): changes what is shown on the screen (location)
- **Cancel** (handler `setLocation`): changes what is shown on the screen (location)

## New screen (MES (shop floor)) - fields and columns

- Part Number = `partName`
- Part Name = `drawingNumber`
- Drawing Number = `totalQty`

## New screen (MES (shop floor)) - data loaded

- GET /api/preci/master-data
- GET /api/preci/project-codes/tracker
- GET /api/preci/projects
