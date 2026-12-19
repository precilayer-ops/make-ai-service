# change-password-page screen (MES (shop floor))

User interface file `pages/change-password-page.tsx` in the MES (shop floor) application.
Shown inside: App.

## change-password-page screen (MES (shop floor)) - buttons and actions

- **Submit** (handler `handleSubmit`): calls POST /api/change-password -> backend `changePassword` (routes/authRoutes.ts)
- **Sign Out** (handler `logout`)

## change-password-page screen (MES (shop floor)) - fields and columns

- Temporary Password = `currentPassword`
- New Password = `newPassword`
- Confirm New Password = `confirmPassword`
