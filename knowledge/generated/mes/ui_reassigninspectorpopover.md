# ReassignInspectorPopover screen (MES (shop floor))

User interface file `components/qc/ReassignInspectorPopover.tsx` in the MES (shop floor) application.
Shown inside: project-detail-page.

## ReassignInspectorPopover screen (MES (shop floor)) - buttons and actions

- **Cancel** (handler `setOpen`): changes what is shown on the screen (open)
- **Save** (handler `reassign.mutate`): calls PATCH /api/preci/inspections/:param

## ReassignInspectorPopover screen (MES (shop floor)) - data loaded

- GET /api/users/options
- GET /api/preci/inspections
- GET /preci-project-open-quality-issues
