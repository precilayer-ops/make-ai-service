# SalesOrderExpenseSection screen (MAKE (ERP))

User interface file `Admin/Orders/SalesOrderExpenseSection.js` in the MAKE (ERP) application.
Shown inside: orderDetailsAdmin.
Works with data: sales_order_expense.

## SalesOrderExpenseSection screen (MAKE (ERP)) - buttons and actions

- **+ Add Row** (handler `handleOpenModal`): opens a dialog or panel (showModal)
- **Edit Expense** (handler `handleOpenModal`): opens a dialog or panel (showModal)
- **Delete Expense** (handler `handleDelete`): asks first: "Delete Expense"; calls DELETE /api/v2/admin/sales-order/expense/:param -> backend `deleteExpense` (routes/admin/adminSalesOrdersRoutes.js): deletes sales_order_expense; can reject with: "Invalid expense ID format."; "Expense not found."; shows: "Expense deleted successfully"; "Error deleting expense"
- **Cancel** (handler `handleCloseModal`)
- **Submit** (handler `handleSubmit`): calls GET /company; shows: "Please specify an Expense Type"; "Please enter a valid amount"; "Expense updated successfully"

## SalesOrderExpenseSection screen (MAKE (ERP)) - fields and columns

- Planned = `planType`

## SalesOrderExpenseSection screen (MAKE (ERP)) - other labels

Unplanned

## SalesOrderExpenseSection screen (MAKE (ERP)) - data loaded

- GET /api/v2/admin/sales-order/expense/:param
