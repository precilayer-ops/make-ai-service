# AdminUsers screen (MAKE (ERP))

User interface file `Admin/Users/AdminUsers.js` in the MAKE (ERP) application.
Shown inside: App.
Works with data: Address, Company, User, billingAddress.

## AdminUsers screen (MAKE (ERP)) - buttons and actions

- **Create Admin** (handler `handleShowModal`): opens Modal
- **Cancel** (handler `setShowModal`): changes what is shown on the screen (showModal)
- **Save Admin User** (handler `handleSaveAdminUser`): calls POST /admin/updateUser -> backend `updateUser` (routes/AdminRoute.js): saves changes to User; calls GET /admin/getAdminUsers -> backend `getAdminUsers` (routes/AdminRoute.js): reads User; calls POST /admin/createUser -> backend `createUser` (routes/AdminRoute.js): saves changes to User; shows: "Admin user already exists"; "Error creating a user"; "Admin user updated successfully"

## AdminUsers screen (MAKE (ERP)) - fields and columns

- Admin Status: = `status`

## AdminUsers screen (MAKE (ERP)) - data loaded

- GET /admin/getAdminUsers
- GET /admin/roles
