# purchaseOrderIssue (MAKE (ERP))

Data entity `purchaseOrderIssue` in the MAKE (ERP) application. Defined in `models/PurchaseOrderIssueModel.js`. 1 fields.

Summary: Supported actions: addPurchaseOrderIssue; deletePurchaseOrderIssue; getPurchaseOrderRelatedIssue. Shown in the UI by: PurchaseOrderIssue (inside App).

## purchaseOrderIssue (MAKE (ERP)) - fields

| Field | Shown in the UI as | Type | Meaning | Notes |
| --- | --- | --- | --- | --- |
| name | Name, Company Name, Supplier Name | String |  |  |

## purchaseOrderIssue (MAKE (ERP)) - related entities

Referenced by: issue

## purchaseOrderIssue (MAKE (ERP)) - API endpoints

| Method | Path | Handler | Permission | File |
| --- | --- | --- | --- | --- |
| GET | /admin/getPurchaseOrderRelatedIssue | getPurchaseOrderRelatedIssue |  | routes/AdminRoute.js |
| POST | /admin/addPurchaseOrderIssue | addPurchaseOrderIssue |  | routes/AdminRoute.js |
| DELETE | /admin/deletePurchaseOrderIssue | deletePurchaseOrderIssue |  | routes/AdminRoute.js |
| GET | /comman/getPurchaseOrderRelatedIssue | getPurchaseOrderRelatedIssue |  | routes/commonRoute.js |

## purchaseOrderIssue (MAKE (ERP)) - backend logic

- `addPurchaseOrderIssue` (controllers/admin/index.js)
- `deletePurchaseOrderIssue` (controllers/admin/index.js)
- `getPurchaseOrderRelatedIssue` (controllers/admin/index.js)

## purchaseOrderIssue (MAKE (ERP)) - screens and UI

- `Admin/Issues/PurchaseOrderIssue.js` - shown inside: App.js
