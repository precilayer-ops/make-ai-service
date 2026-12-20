# OrganizationSetup screen (MAKE (ERP))

User interface file `Admin/OrganizationSetup/OrganizationSetup.jsx` in the MAKE (ERP) application.
Shown inside: App.

## OrganizationSetup screen (MAKE (ERP)) - buttons and actions

- **Organization Details** (handler `setActiveTab`): changes what is shown on the screen (activeTab)
- **Integrations** (handler `setActiveTab`): changes what is shown on the screen (activeTab)
- **Submit** (handler `handleSubmit`): opens a dialog or panel (showLoader); calls GET /company; shows: "Organization name is required"; "Organization data updated successfully"; "Failed to update organization data. Please try again later."
- **Delete** (handler `AntModal.confirm`): asks first: "Confirm"; opens a dialog or panel (showCaptchaModal); calls DELETE /organization-logo
- **Add Image** (handler `click`)

## OrganizationSetup screen (MAKE (ERP)) - fields and columns

- Address: = `addressLineOne`
- Bank Details: = `bankName`
- Quotation Notes: = `quotatioNotes`

## OrganizationSetup screen (MAKE (ERP)) - data loaded

- GET /api/v2/common/masters/organization
- GET /api/v2/admin/masters/currencies
