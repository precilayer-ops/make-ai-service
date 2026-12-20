# EditAdminUser screen (MAKE (ERP))

User interface file `Admin/Users/EditAdminUser.js` in the MAKE (ERP) application.
Shown inside: App.
Works with data: Address, Company, User, billingAddress.

## EditAdminUser screen (MAKE (ERP)) - buttons and actions

- **Edit Admin User** (handler `handleEditAdminUser`): goes to page /admin/admin-users; calls POST /admin/updateUser -> backend `updateUser` (routes/AdminRoute.js): saves changes to User; shows: "Error creating a user"; "Admin user updated successfully"; "Something went wrong while updating user"

## EditAdminUser screen (MAKE (ERP)) - other labels

Quote Created, Issue Raised, Review Target Cost, Order Placed, Stripe Event, Feedback Received, SO Report, RFQ, Offer, Accept PO, Bills Creation, ESD Change

## EditAdminUser screen (MAKE (ERP)) - data loaded

- GET /admin/roles
