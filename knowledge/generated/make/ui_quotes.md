# Quotes screen (MAKE (ERP))

User interface file `Admin/Orders/Quotes.js` in the MAKE (ERP) application.
Shown inside: App.
Works with data: quotes.

## Quotes screen (MAKE (ERP)) - buttons and actions

- **All Quote** (handler `handleBucketFilterClick`): calls DELETE /page
- **In Review** (handler `handleBucketFilterClick`): calls DELETE /page
- **Unlogged Draft** (handler `handleBucketFilterClick`): calls DELETE /page
- **Draft** (handler `handleBucketFilterClick`): calls DELETE /page
- **Ready To Order** (handler `handleBucketFilterClick`): calls DELETE /page
- **Target Cost Requested** (handler `handleBucketFilterClick`): calls DELETE /page
- **Target Cost Recieved** (handler `handleBucketFilterClick`): calls DELETE /page
- **Completed** (handler `handleBucketFilterClick`): calls DELETE /page
- **Cancelled** (handler `handleBucketFilterClick`): calls DELETE /page
- **Create New Quotation** (handler `navigate`): goes to page /
- **Export** (handler `setShowExportModal`): opens ExportModal
- **Project Name** (handler `handleSort`): calls GET /sortField
- **Created at** (handler `handleSort`): calls GET /sortField
- **User Name** (handler `handleSort`): calls GET /sortField
- **RAPID** (handler `handleSort`): calls GET /sortField
- **STANDARD** (handler `handleSort`): calls GET /sortField
- **ECONOMY** (handler `handleSort`): calls GET /sortField
- **Cancel** (handler `setIsOutcomeEditing`): changes what is shown on the screen (isOutcomeEditing)
- **Save** (handler `handleUpdateQuotationOutcome`): calls POST /admin/update-quotation-outcome -> backend `updateQuotationOutcome` (routes/AdminRoute.js): saves changes to quotes; shows: "Failed to update quotation outcome"

## Quotes screen (MAKE (ERP)) - fields and columns

- Sales owner = `adminOwnerId`
- Company Filter = `company`
- User Filter = `user`
- Created From = `createdFrom`
- Created To = `createdTo`

## Quotes screen (MAKE (ERP)) - data loaded

- GET /comman/get-all-users
- GET /admin/get-quotes-for-ref-id-search/:param
- GET /api/v2/common/masters/get-all-company
- GET /admin/fetch-filtered-quotes
- GET /admin/getAdminUsers
