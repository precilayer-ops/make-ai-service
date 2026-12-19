# organizationAddress (MAKE (ERP))

Data entity `organizationAddress` in the MAKE (ERP) application. Defined in `models/new/OrganizationAddresses.js`. 11 fields.

Summary: Supported actions: createOrganizationAddress; deleteOrganizationAddress; getDefaultOrganizationAddress; getOrganizationAddress; setDefaultOrganizationAddress; updateOrganizationAddress. type can be billing, shipping. Shown in the UI by: OrganizationAddressMaster (inside App).

## organizationAddress (MAKE (ERP)) - fields

| Field | Shown in the UI as | Type | Meaning | Notes |
| --- | --- | --- | --- | --- |
| firstName |  | String |  | required |
| lastName |  | String |  |  |
| phoneNo |  | Number |  |  |
| addressLineOne | Address: | String |  | required |
| addressLineTwo |  | String |  |  |
| postalCode |  | String |  |  |
| city |  | String |  | required |
| state |  | String |  |  |
| country | Country | String |  | required |
| isDefault |  | Boolean |  |  |
| type |  | String |  | required; one of: billing, shipping |

## organizationAddress (MAKE (ERP)) - statuses and allowed values

- type: billing, shipping

## organizationAddress (MAKE (ERP)) - API endpoints

| Method | Path | Handler | Permission | File |
| --- | --- | --- | --- | --- |
| GET | /masters/get-organization-address | getOrganizationAddress |  | routes/admin/adminMastersRoutes.js |
| POST | /masters/create-organization-address | createOrganizationAddress |  | routes/admin/adminMastersRoutes.js |
| POST | /masters/update-organization-address | updateOrganizationAddress |  | routes/admin/adminMastersRoutes.js |
| DELETE | /masters/delete-organization-address/:id | deleteOrganizationAddress |  | routes/admin/adminMastersRoutes.js |
| POST | /masters/set-default-organization-address | setDefaultOrganizationAddress |  | routes/admin/adminMastersRoutes.js |
| GET | /masters/get-organization-default-address | getDefaultOrganizationAddress |  | routes/admin/adminMastersRoutes.js |

## organizationAddress (MAKE (ERP)) - backend logic

- `createOrganizationAddress` (controllers/admin/mastersController.js)
- `deleteOrganizationAddress` (controllers/admin/mastersController.js)
- `getDefaultOrganizationAddress` (controllers/admin/mastersController.js)
- `getOrganizationAddress` (controllers/admin/mastersController.js)
- `setDefaultOrganizationAddress` (controllers/admin/mastersController.js)
- `updateOrganizationAddress` (controllers/admin/mastersController.js)

## organizationAddress (MAKE (ERP)) - screens and UI

- `Admin/Masters/OrganizationAddressMaster.js` - shown inside: App.js
