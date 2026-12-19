# Role (MAKE (ERP))

Data entity `Role` in the MAKE (ERP) application. Defined in `models/RoleModel.js`. 3 fields.

Summary: Supported actions: createRole; deleteRole; getRoles; seedRoles; updateRole.

## Role (MAKE (ERP)) - fields

| Field | Shown in the UI as | Type | Meaning | Notes |
| --- | --- | --- | --- | --- |
| name | Name, Company Name, Supplier Name | String |  | required |
| permissions |  | Map |  |  |
| isSystem |  | Boolean |  |  |

## Role (MAKE (ERP)) - related entities

Referenced by: User

## Role (MAKE (ERP)) - API endpoints

| Method | Path | Handler | Permission | File |
| --- | --- | --- | --- | --- |
| GET | /admin/roles | getRoles | permissions_matrix | routes/AdminRoute.js |
| POST | /admin/roles | createRole | permissions_matrix | routes/AdminRoute.js |
| PUT | /admin/roles/:id | updateRole | permissions_matrix | routes/AdminRoute.js |
| DELETE | /admin/roles/:id | deleteRole | permissions_matrix | routes/AdminRoute.js |

## Role (MAKE (ERP)) - backend logic

- `createRole` (controllers/admin/roleController.js)
- `deleteRole` (controllers/admin/roleController.js)
- `getRoles` (controllers/admin/roleController.js)
- `seedRoles` (utils/seeder.js)
- `updateRole` (controllers/admin/roleController.js)
