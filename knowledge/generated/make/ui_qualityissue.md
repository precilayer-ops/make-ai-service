# QualityIssue screen (MAKE (ERP))

User interface file `Admin/Issues/QualityIssue.js` in the MAKE (ERP) application.
Shown inside: App.
Works with data: qualityRelatedIssue.

## QualityIssue screen (MAKE (ERP)) - buttons and actions

- **Delete** (handler `handleQualityRelatedIssueDelete`): calls DELETE /admin/deleteQualityRelatedIssue -> backend `deleteQualityRelatedIssue` (routes/AdminRoute.js): deletes qualityRelatedIssue
- **Create New** (handler `handleCreateNew`): calls POST /admin/addQualityRelatedIssue -> backend `addQualityRelatedIssue` (routes/AdminRoute.js): saves changes to qualityRelatedIssue

## QualityIssue screen (MAKE (ERP)) - data loaded

- GET /admin/getQualityRelatedIssue
