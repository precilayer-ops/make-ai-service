# EmailTracking screen (MAKE (ERP))

User interface file `Admin/Masters/EmailTracking.js` in the MAKE (ERP) application.
Shown inside: App.
Works with data: MakeEmail.

## EmailTracking screen (MAKE (ERP)) - buttons and actions

- **Close** (handler `handleClose`)
- **Hide admin email** (handler `handleAdminEmailFilterChange`): calls GET /email
- **Reset all filters** (handler `handleRefresh`): calls GET /refId
- **Search** (handler `handleSearch`): opens a dialog or panel (showFltr); shows: "Please enter value to filter data!"
- **Show Body** (handler `handleShowBody`): opens Modal; calls GET /admin/fetch-email-content-for-make/:param -> backend `fetchEmailContentByIdForMake` (routes/AdminRoute.js): reads MakeEmail; calls GET /admin/fetch-email-content-for-supplier/:param

## EmailTracking screen (MAKE (ERP)) - data loaded

- GET /admin/fetch-email-content-for-make/:param
- GET /admin/fetch-email-content-for-supplier/:param
- GET /admin/fetch-make-portal-emails
- GET /admin/fetch-supplier-portal-emails
