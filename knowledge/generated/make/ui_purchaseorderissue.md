# PurchaseOrderIssue screen (MAKE (ERP))

User interface file `Admin/Issues/PurchaseOrderIssue.js` in the MAKE (ERP) application.
Shown inside: App.
Works with data: purchaseOrderIssue.

## PurchaseOrderIssue screen (MAKE (ERP)) - buttons and actions

- **Delete** (handler `handlePurchaseOrderRelatedIssueDelete`): calls DELETE /admin/deletePurchaseOrderIssue -> backend `deletePurchaseOrderIssue` (routes/AdminRoute.js): deletes purchaseOrderIssue
- **Create New** (handler `handleCreateNew`): calls POST /admin/addPurchaseOrderIssue -> backend `addPurchaseOrderIssue` (routes/AdminRoute.js): saves changes to purchaseOrderIssue

## PurchaseOrderIssue screen (MAKE (ERP)) - data loaded

- GET /admin/getPurchaseOrderRelatedIssue
