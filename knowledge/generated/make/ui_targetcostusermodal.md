# TargetCostUserModal screen (MAKE (ERP))

User interface file `components/TargetCostUserModal/TargetCostUserModal.jsx` in the MAKE (ERP) application.
Shown inside: QuoteVersionPriceBox, CreateInstantQuotation, CreateInstantQuotationIFrame.

## TargetCostUserModal screen (MAKE (ERP)) - buttons and actions

- **Close** (handler `setIsTargetCostModalOpen`): changes what is shown on the screen (isTargetCostModalOpen)
- **Submit** (handler `handleSubmit`): calls GET /company; shows: "Please enter a valid target cost"; "Unable to find quotation"; "Target cost submitted successfully"

## TargetCostUserModal screen (MAKE (ERP)) - fields and columns

- Enter Target Cost = `targetCostInput`
