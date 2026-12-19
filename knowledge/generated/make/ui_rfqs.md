# RFQs screen (MAKE (ERP))

User interface file `Admin/Orders/RFQs.js` in the MAKE (ERP) application.
Shown inside: App.

## RFQs screen (MAKE (ERP)) - buttons and actions

- **All RFQ & Offers** (handler `handleBucketFilterClick`): calls DELETE /page
- **Active RFQ & Offers** (handler `handleBucketFilterClick`): calls DELETE /page
- **In Progress RFQ & Offers** (handler `handleBucketFilterClick`): calls DELETE /page
- **Completed RFQ & Offers** (handler `handleBucketFilterClick`): calls DELETE /page
- **Cancelled RFQ** (handler `handleBucketFilterClick`): calls DELETE /page
- **Declined offers** (handler `handleBucketFilterClick`): calls DELETE /page
- **All Offers** (handler `handleBucketFilterClick`): calls DELETE /page
- **Active Offers** (handler `handleBucketFilterClick`): calls DELETE /page
- **In Progress Offers** (handler `handleBucketFilterClick`): calls DELETE /page
- **Completed Offers** (handler `handleBucketFilterClick`): calls DELETE /page
- **Cancelled Offers** (handler `handleBucketFilterClick`): calls DELETE /page
- **Export** (handler `setShowExportModal`): opens ExportModal
- **Reset all filters** (handler `handleRefresh`): goes to page /; calls GET /refId
- **Project Name** (handler `handleSort`): calls GET /sortField
- **(RFQ)Created At** (handler `handleSort`): calls GET /sortField

## RFQs screen (MAKE (ERP)) - fields and columns

- Admin owner = `owner`
- Ref ID = `refId`
- Created From = `createdFrom`
- Created To = `createdTo`

## RFQs screen (MAKE (ERP)) - other labels

Default select example

## RFQs screen (MAKE (ERP)) - data loaded

- GET /admin/fetch-filtered-rfqs
- GET /admin/get-rfq-for-project-name-search/:param
- GET /admin/getAdminUsers
