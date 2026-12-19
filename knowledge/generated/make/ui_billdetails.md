# BillDetails screen (MAKE (ERP))

User interface file `Admin/InvoiceBill/BillDetails.jsx` in the MAKE (ERP) application.
Shown inside: App.

## BillDetails screen (MAKE (ERP)) - buttons and actions

- **Organization shipping address**
- **Change organization shipping address** (handler `handleChangeAddress`): opens PreviewAddressModal
- **Go To PO** (handler `navigate`): goes to page /admin/purchase-order-details/:param
- **Add Quality Doc** (handler `handleAddQualityDoc`)
- **Track** (handler `handleDeliveryTrackingNumber`): shows: "Please enter valid tracking details"
- **Update Bill** (handler `handleUpdateBill`): calls POST /admin/update/bill/qualitydoc; calls POST /admin/update/bill/consignmentPhoto; calls POST /admin/update-bill-shipped-date; shows: "Please enter valid quality document information"; "Bill updated successfully"
- **Approve** (handler `handleApproveBill`): asks first: "Confirm Approval"; calls PUT /admin/approve-bill; shows: "Please update shipping date"; "Unsaved changes please update the bill"
- **Reject** (handler `handleRejectBill`): calls PUT /admin/reject-bill
- **Back** (handler `handleBack`): asks first: "Are you sure?"

## BillDetails screen (MAKE (ERP)) - data loaded

- GET /api/v2/common/masters/cnc/get-all-machine-with-population
- GET /api/v2/common/masters/materials-list
- GET /api/v2/common/masters/get-3dtechnology
- GET /admin/get_bill_by_id/:param
- GET /get-organization-address
- GET /api/v2/s3/get-presigned-url
- GET /admin/get-purchase-order-by-id/:param
