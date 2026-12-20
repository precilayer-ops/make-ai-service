# item-form screen (MES (shop floor))

User interface file `components/items/item-form.tsx` in the MES (shop floor) application.

## item-form screen (MES (shop floor)) - buttons and actions

- **Cancel** (handler `onClose`)

## item-form screen (MES (shop floor)) - fields and columns

- Item Name * = `name`
- Description = `description`
- Project = `projectId`
- Process Type * = `processType`
- Material = `material`
- Quantity * = `quantity`
- Unit Cost ($) = `unitCost`
- Status = `status`
- Unit of Measure = `unit`
- HSN/SAC Code = `hsnSac`
- Tax Preference = `taxPreference`

## item-form screen (MES (shop floor)) - data loaded

- GET /api/projects
- GET /api/items
