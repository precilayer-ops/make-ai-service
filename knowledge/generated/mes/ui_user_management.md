# user-management screen (MES (shop floor))

User interface file `components/admin/user-management.tsx` in the MES (shop floor) application.
Shown inside: admin-page.

## user-management screen (MES (shop floor)) - buttons and actions

- **Delete** (handler `handleDeleteUser`): calls DELETE /api/admin/users/:param -> backend `deleteUser` (routes/userRoutes.ts)

## user-management screen (MES (shop floor)) - data loaded

- GET /api/admin/users
