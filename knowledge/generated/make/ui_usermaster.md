# UserMaster screen (MAKE (ERP))

User interface file `Admin/Users/UserMaster.js` in the MAKE (ERP) application.
Shown inside: App.
Works with data: User, checkout.

## UserMaster screen (MAKE (ERP)) - buttons and actions

- **Select Company ( )** (handler `setIsCompanyDropdownOn`): changes what is shown on the screen (isCompanyDropdownOn)
- **Toggle Inactive Users** (handler `handleToggleInactiveUsers`): calls DELETE /page
- **Excel Download** (handler `handleExcelDownload`): calls GET /admin/download-user-data -> backend `handleDownloadUsersData` (routes/AdminRoute.js): reads User, checkout; shows: "Something went wrong while downloading the excel file."
- **Add New User** (handler `handleCreateNew`): goes to page /admin/add-user
- **Address** (handler `handleViewAddresses`): opens AntModal
- **Close** (handler `handleCloseAddressModal`)

## UserMaster screen (MAKE (ERP)) - fields and columns

- Email = `email`
- User Name = `userName`

## UserMaster screen (MAKE (ERP)) - data loaded

- GET /get-all-billing-address
- GET /api/v2/common/masters/get-all-company
- GET /admin/getUsers
- GET /admin/getallAddressAdmin
- GET /admin/download-user-data
