# sales_order_expense (MAKE (ERP))

Data entity `sales_order_expense` in the MAKE (ERP) application. Defined in `models/SalesOrderExpenseModel.js`. 9 fields.

Summary: Supported actions: Add Expense; Delete Expense; Edit Expense; Get GP Analysis Data for Spend Dashboard; Helper to get sorted expenses for a SO. Shown in the UI by: SalesOrderExpenseSection (inside orderDetailsAdmin).

## sales_order_expense (MAKE (ERP)) - fields

| Field | Shown in the UI as | Type | Meaning | Notes |
| --- | --- | --- | --- | --- |
| salesOrderId |  | ObjectId |  | required; links to checkout |
| expenseCategory |  | String |  | required; one of: EXTERNAL_PROCESS, LOGISTICS, OTHER |
| expenseType |  | String |  | required |
| planType | Planned | String |  | one of: PLANNED, UNPLANNED |
| refNumber |  | String |  |  |
| date |  | Date |  |  |
| amount |  | Number |  |  |
| amountWithTax |  | Number |  |  |
| createdBy |  | ObjectId |  | links to user |

## sales_order_expense (MAKE (ERP)) - statuses and allowed values

- expenseCategory: EXTERNAL_PROCESS, LOGISTICS, OTHER
- planType: PLANNED, UNPLANNED

## sales_order_expense (MAKE (ERP)) - API endpoints

| Method | Path | Handler | Permission | File |
| --- | --- | --- | --- | --- |
| POST | /sales-order/expense | addExpense |  | routes/admin/adminSalesOrdersRoutes.js |
| PATCH | /sales-order/expense/:id | editExpense |  | routes/admin/adminSalesOrdersRoutes.js |
| DELETE | /sales-order/expense/:id | deleteExpense |  | routes/admin/adminSalesOrdersRoutes.js |
| GET | /sales-order/gp-analysis | getGpAnalysisData |  | routes/admin/adminSalesOrdersRoutes.js |

## sales_order_expense (MAKE (ERP)) - backend logic

- `addExpense` (controllers/admin/salesOrderExpenseController.js): Add Expense
- `deleteExpense` (controllers/admin/salesOrderExpenseController.js): Delete Expense
- `editExpense` (controllers/admin/salesOrderExpenseController.js): Edit Expense
- `getGpAnalysisData` (controllers/admin/salesOrderExpenseController.js): Get GP Analysis Data for Spend Dashboard
- `getSortedExpensesBySoId` (controllers/admin/salesOrderExpenseController.js): Helper to get sorted expenses for a SO

## sales_order_expense (MAKE (ERP)) - screens and UI

- `Admin/Orders/SalesOrderExpenseSection.js` - shown inside: Admin/Orders/orderDetailsAdmin.js
