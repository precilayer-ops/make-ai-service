# issue (MAKE (ERP))

Data entity `issue` in the MAKE (ERP) application. Defined in `models/IssueModel.js`. 9 fields.

Summary: Supported actions: callBackToSaveEmailTrackingInfo; =============================================================== Update; getIssuesForSalesOrder; submitRaiseIssue. Shown in the UI by: PurchaseOrderIssue (inside App); QualityIssue (inside App).

## issue (MAKE (ERP)) - fields

| Field | Shown in the UI as | Type | Meaning | Notes |
| --- | --- | --- | --- | --- |
| orderId |  | ObjectId |  | links to checkout |
| RefId |  | String |  | required |
| partsWithIssue |  | array |  | links to masterMaterials |
| qualityRelatedIssue |  | array |  | links to qualityRelatedIssue |
| orderRelatedIssue |  | array |  | links to purchaseOrderIssue |
| isPartIssue |  | Boolean |  |  |
| issueDescription |  | String |  | required |
| issueFileAttachment |  | array |  |  |
| isIssueClosed |  | Boolean |  |  |

## issue (MAKE (ERP)) - API endpoints

| Method | Path | Handler | Permission | File |
| --- | --- | --- | --- | --- |
| GET | /admin/getPurchaseOrderRelatedIssue | getPurchaseOrderRelatedIssue |  | routes/AdminRoute.js |
| GET | /admin/getQualityRelatedIssue | getQualityRelatedIssue |  | routes/AdminRoute.js |
| POST | /admin/addPurchaseOrderIssue | addPurchaseOrderIssue |  | routes/AdminRoute.js |
| POST | /admin/addQualityRelatedIssue | addQualityRelatedIssue |  | routes/AdminRoute.js |
| DELETE | /admin/deletePurchaseOrderIssue | deletePurchaseOrderIssue |  | routes/AdminRoute.js |
| DELETE | /admin/deleteQualityRelatedIssue | deleteQualityRelatedIssue |  | routes/AdminRoute.js |
| GET | /admin/get-dashboard-data-make | fetchDashboardDataForMake |  | routes/AdminRoute.js |
| GET | /admin/get-issue-for-sales-order/:orderId | getIssuesForSalesOrder |  | routes/AdminRoute.js |
| GET | /comman/getPurchaseOrderRelatedIssue | getPurchaseOrderRelatedIssue |  | routes/commonRoute.js |
| GET | /comman/getQualityRelatedIssue | getQualityRelatedIssue |  | routes/commonRoute.js |
| GET | /comman/getIssues | getIssues |  | routes/commonRoute.js |
| POST | /comman/handleIssueClose | handleIssueClose |  | routes/commonRoute.js |
| POST | /submitRaiseIssue | submitRaiseIssue |  | routes/UserRoute.js |

## issue (MAKE (ERP)) - backend logic

- `callBackToSaveEmailTrackingInfo` (controllers/commanController.js)
- `fetchDashboardDataForMake` (controllers/admin/index.js): =============================================================== Update api calls after implemeting checkIfAdmin middleware ===============================================================
- `getIssuesForSalesOrder` (controllers/admin/index.js)
- `submitRaiseIssue` (controllers/afterlogin/index.js)

## issue (MAKE (ERP)) - screens and UI

- `Admin/Issues/PurchaseOrderIssue.js` - shown inside: App.js
- `Admin/Issues/QualityIssue.js` - shown inside: App.js
