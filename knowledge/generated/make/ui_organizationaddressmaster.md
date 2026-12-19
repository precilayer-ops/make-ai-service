# OrganizationAddressMaster screen (MAKE (ERP))

User interface file `Admin/Masters/OrganizationAddressMaster.js` in the MAKE (ERP) application.
Shown inside: App.
Works with data: organizationAddress.

## OrganizationAddressMaster screen (MAKE (ERP)) - buttons and actions

- **Update Address** (handler `handleUpdateAddress`): calls POST /update-organization-address; shows: "Unable to update address"
- **Create New** (handler `handleCreateNew`): calls POST /create-organization-address; shows: "Unable to create new address"
- **Edit** (handler `handleEditOrganizationAdress`)
- **Delete** (handler `handleDeleteAddress`): asks first: "Delete Address?"; calls DELETE /delete-organization-address/:param -> backend `deleteOrganizationAddress` (routes/admin/adminMastersRoutes.js): deletes organizationAddress; shows: "Unable to delete address"

## OrganizationAddressMaster screen (MAKE (ERP)) - data loaded

- GET /get-organization-address
- GET /api/v2/common/masters/get-country
