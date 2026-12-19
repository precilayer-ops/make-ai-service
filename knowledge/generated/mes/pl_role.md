# pl_role (MES (shop floor))

Data entity `pl_role` in the MES (shop floor) application. Defined in `modules/preci/models/Role.ts`. 7 fields.

Summary: Supported actions: assertRoleExists; createRole; deleteRole; dynamicCanAccess; dynamicCanWrite; getCurrentUser; getRoles; post.

## pl_role (MES (shop floor)) - fields

| Field | Shown in the UI as | Type | Meaning | Notes |
| --- | --- | --- | --- | --- |
| name | Item Name *, Project Name *, Name | String |  | required |
| label |  | String |  | required |
| permissions |  | Map |  | one of: none, read, write |
| defaultNcrApprover |  | Boolean |  |  |
| defaultCapaApprover |  | Boolean |  |  |
| isSystem |  | Boolean |  |  |
| isActive |  | Boolean |  |  |

## pl_role (MES (shop floor)) - statuses and allowed values

- permissions: none, read, write

## pl_role (MES (shop floor)) - API endpoints

| Method | Path | Handler | Permission | File |
| --- | --- | --- | --- | --- |
| GET | /user | getCurrentUser |  | routes/authRoutes.ts |
| GET | /roles/ | getRoles |  | routes/roleRoutes.ts |
| POST | /roles/ | createRole |  | routes/roleRoutes.ts |
| PUT | /roles/:id | updateRole |  | routes/roleRoutes.ts |
| DELETE | /roles/:id | deleteRole |  | routes/roleRoutes.ts |

## pl_role (MES (shop floor)) - backend logic

- `assertRoleExists` (controllers/userController.ts)
- `createRole` (controllers/roleController.ts)
- `deleteRole` (controllers/roleController.ts)
- `dynamicCanAccess` (middleware/auth.ts)
- `dynamicCanWrite` (middleware/auth.ts)
- `getCurrentUser` (controllers/authController.ts)
- `getRoles` (controllers/roleController.ts)
- `post` (modules/preci/routes/inspections.route.test.ts)
- `register` (controllers/authController.ts)
- `request` (modules/preci/routes/inspections.route.test.ts)
- `seedDefaultApprovers` (modules/preci/services/seedDefaultApprovers.ts)
- `seedRoles` (controllers/roleController.ts)
- `select` (modules/preci/routes/wip.routes.test.ts)
- `update` (modules/preci/routes/qcBoard.test.ts)
- `updateRole` (controllers/roleController.ts)
