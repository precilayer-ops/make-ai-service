# Project (MES (shop floor))

Data entity `Project` in the MES (shop floor) application. Defined in `schemas/project.ts`. 20 fields.

Summary: priority can be low, medium, high, urgent. Shown in the UI by: projects-table; project-detail-modal; project-form (inside projects-page); project-analytics.

## Project (MES (shop floor)) - fields

| Field | Shown in the UI as | Type | Meaning | Notes |
| --- | --- | --- | --- | --- |
| projectNumber |  | String |  | required |
| name | Item Name *, Project Name *, Name | String |  | required |
| description | Description | String |  |  |
| customerId | Customer | ObjectId |  | links to Customer |
| assignedTo | Assigned To | ObjectId |  | links to User |
| manufacturingLead |  | ObjectId |  | links to User |
| status | Status | String |  | required |
| priority | Priority | String |  | one of: low, medium, high, urgent |
| jobType |  | String |  | required; one of: inhouse, outsourced, hybrid |
| dueDate | Due, Due Date | Date |  |  |
| startDate | SO/Project Date | Date |  |  |
| estimatedCost | Estimated Cost ($) | Number |  |  |
| actualCost |  | Number |  |  |
| marginPercent |  | Number |  |  |
| notes | Notes, Country | String |  |  |
| nasDirectoryPath |  | String |  |  |
| zohoQuoteId |  | String |  |  |
| zohoSalesOrderId |  | String |  |  |
| zohoInvoiceId |  | String |  |  |
| createdBy |  | ObjectId |  | links to User |

## Project (MES (shop floor)) - statuses and allowed values

- priority: low, medium, high, urgent
- jobType: inhouse, outsourced, hybrid

## Project (MES (shop floor)) - related entities

Referenced by: Attachment, Part, PurchaseOrder, WorkflowStage

## Project (MES (shop floor)) - API endpoints

| Method | Path | Handler | Permission | File |
| --- | --- | --- | --- | --- |
| GET | /reports/project-cost | inline |  | modules/preci/routes/reports.ts |
| GET | /projects/ | getProjects |  | routes/projectRoutes.ts |
| GET | /projects/:id | getProject |  | routes/projectRoutes.ts |
| POST | /projects/ | createProject |  | routes/projectRoutes.ts |
| PUT | /projects/:id | updateProject |  | routes/projectRoutes.ts |
| DELETE | /projects/:id | deleteProject |  | routes/projectRoutes.ts |

## Project (MES (shop floor)) - screens and UI

- `components/dashboard/projects-table.tsx`
- `components/projects/project-detail-modal.tsx`
- `components/projects/project-form.tsx` - shown inside: pages/projects-page.tsx
- `components/reports/project-analytics.tsx`
- `components/selectors/ProjectSelector.tsx`
- `pages/project-approvals-page.tsx`
- `pages/project-detail-page.tsx`
- `pages/project-tracker-page.tsx`
- `pages/projects-page.tsx`
