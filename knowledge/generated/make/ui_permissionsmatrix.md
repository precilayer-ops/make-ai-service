# PermissionsMatrix screen (MAKE (ERP))

User interface file `Admin/Users/PermissionsMatrix.js` in the MAKE (ERP) application.
Shown inside: App.
Works with data: Role, User.

## PermissionsMatrix screen (MAKE (ERP)) - buttons and actions

- **+ Add Custom Role** (handler `setShowAddModal`): opens Modal
- **Delete Role** (handler `handleDeleteRole`): calls DELETE /admin/roles/:param -> backend `deleteRole` (routes/AdminRoute.js), needs permission permissions_matrix: deletes Role; can reject with: "Role not found"; "Cannot delete system roles"; "Cannot delete role because it is assigned to users"; calls GET /admin/roles -> backend `getRoles` (routes/AdminRoute.js), needs permission permissions_matrix: reads Role; shows: "Role deleted successfully"; "Error deleting role"
- **Save Permissions** (handler `handleSavePermissions`): calls PUT /admin/roles/:param -> backend `updateRole` (routes/AdminRoute.js), needs permission permissions_matrix: saves changes to Role; can reject with: "Role not found"; "Cannot rename system roles"; "Role name already exists"; calls GET /admin/roles -> backend `getRoles` (routes/AdminRoute.js), needs permission permissions_matrix: reads Role; shows: "System roles cannot be modified"; "Permissions saved successfully"; "Error saving permissions"
- **None** (handler `handleBulkSetCategory`)
- **Read** (handler `handleBulkSetCategory`)
- **Write** (handler `handleBulkSetCategory`)
- **No Access** (handler `handlePermissionChange`)
- **Read Only** (handler `handlePermissionChange`)
- **Read & Write** (handler `handlePermissionChange`)
- **Cancel** (handler `setShowAddModal`): changes what is shown on the screen (showAddModal)
- **Add Role** (handler `handleAddRole`): calls POST /admin/roles -> backend `createRole` (routes/AdminRoute.js), needs permission permissions_matrix: saves changes to Role; can reject with: "Role name is required"; "Role name already exists"; calls GET /admin/roles -> backend `getRoles` (routes/AdminRoute.js), needs permission permissions_matrix: reads Role; shows: "Role name is required"; "Role created successfully"; "Error creating role"

## PermissionsMatrix screen (MAKE (ERP)) - data loaded

- GET /admin/roles
