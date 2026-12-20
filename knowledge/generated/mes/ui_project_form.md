# project-form screen (MES (shop floor))

User interface file `components/projects/project-form.tsx` in the MES (shop floor) application.
Shown inside: projects-page.

## project-form screen (MES (shop floor)) - buttons and actions

- **Cancel** (handler `onClose`)

## project-form screen (MES (shop floor)) - fields and columns

- Project Name * = `name`
- Description = `description`
- Customer = `customerId`
- Assigned To = `assignedTo`
- Priority = `priority`
- Estimated Cost ($) = `estimatedCost`
- SO/Project Date = `startDate`
- Notes = `notes`

## project-form screen (MES (shop floor)) - data loaded

- GET /api/customers
- GET /api/users/options
- GET /api/projects
