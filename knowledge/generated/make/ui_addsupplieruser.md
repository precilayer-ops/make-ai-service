# AddSupplierUser screen (MAKE (ERP))

User interface file `Admin/Users/AddSupplierUser.js` in the MAKE (ERP) application.
Shown inside: App.

## AddSupplierUser screen (MAKE (ERP)) - buttons and actions

- **Save Supplier User** (handler `handleSaveSupplierUser`): goes to page /admin/supplier-user-master, /admin/supplier-user-master; calls POST /admin/create-supplier-user; calls PUT /admin/update-supplier-user; shows: "Something went wrong."

## AddSupplierUser screen (MAKE (ERP)) - data loaded

- GET /admin/get-all-suppliers
- GET /admin/get-supplier-user-by-id/:param
