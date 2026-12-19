# User (MES (shop floor))

Data entity `User` in the MES (shop floor) application. Defined in `schemas/user.ts`. 12 fields.

Summary: Supported actions: seedDefaultApprovers. Shown in the UI by: user-management (inside admin-page); use-roles (inside header, sidebar, use-auth); user-management-page.

## User (MES (shop floor)) - fields

| Field | Shown in the UI as | Type | Meaning | Notes |
| --- | --- | --- | --- | --- |
| username | Email | String |  | required |
| email |  | String |  | required |
| password | Password | String |  | required |
| firstName |  | String |  | required |
| lastName |  | String |  | required |
| role |  | String |  | required |
| companyName | Company Name * | String |  |  |
| phone |  | String |  |  |
| department |  | String |  |  |
| isActive |  | Boolean |  |  |
| mustChangePassword |  | Boolean |  |  |
| lastLogin |  | Date |  |  |

## User (MES (shop floor)) - related entities

Referenced by: ActivityLog, Attachment, CAPA, Customer, JobOrder, NCR, NonConformance, Part, PreciCAPA, ProductionTask, Project, PurchaseOrder, QualityInspection, StockItem, Supplier, TimeLog, WorkCenter, WorkflowStage

## User (MES (shop floor)) - API endpoints

| Method | Path | Handler | Permission | File |
| --- | --- | --- | --- | --- |
| GET | /user | getCurrentUser |  | routes/authRoutes.ts |
| GET | /users/ | getUsers |  | routes/userRoutes.ts |
| GET | /users/options | getUserOptions |  | routes/userRoutes.ts |
| GET | /users/:id | getUser |  | routes/userRoutes.ts |
| POST | /users/ | createUser |  | routes/userRoutes.ts |
| PUT | /users/:id | updateUser |  | routes/userRoutes.ts |
| DELETE | /users/:id | deleteUser |  | routes/userRoutes.ts |

## User (MES (shop floor)) - backend logic

- `seedDefaultApprovers` (modules/preci/services/seedDefaultApprovers.ts)

## User (MES (shop floor)) - screens and UI

- `components/admin/user-management.tsx` - shown inside: pages/admin-page.tsx
- `hooks/use-roles.ts` - shown inside: components/layout/header.tsx, components/layout/sidebar.tsx, hooks/use-auth.tsx, lib/protected-route.tsx, pages/admin-page.tsx
- `pages/user-management-page.tsx`
