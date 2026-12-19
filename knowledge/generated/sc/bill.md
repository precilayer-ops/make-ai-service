# Bill (SC (Supply Chain))

Data entity `Bill` in the SC (Supply Chain) application. Defined in `model/BillModel.js`. 36 fields.

Summary: Supported actions: approveBill; calculatePurchaseOrderAvailability; changeBillAdminOwner; createBillForPurchaseOrder; deleteBillDocument; ensurePoPeriod; Export Supplier Bills; fetchBillForBillNumberSearch. Shown in the UI by: BillDisplayModal (inside OrderDetails).

## Bill (SC (Supply Chain)) - fields

| Field | Shown in the UI as | Type | Meaning | Notes |
| --- | --- | --- | --- | --- |
| supplierId |  | ObjectId |  | links to SupplierCompany |
| billNumber | Invoice Number: | String |  | required |
| erpBillNumber |  | String |  |  |
| zohoBillNumber |  | String |  |  |
| supplierBillNumber |  | String |  | required |
| billDocument | Invoice Document: | String |  |  |
| billTotalAmount |  | Number |  | required |
| purchaseOrderId |  | ObjectId |  | links to purchaseOrder |
| isPaid |  | Boolean |  |  |
| isApproved |  | Boolean |  |  |
| isRejected |  | Boolean |  |  |
| remittanceDate | Remittance Date: | Date |  |  |
| status |  | String |  | required |
| partsData |  | array |  |  |
| deliveryDate |  | Date |  |  |
| shippedDate |  | Date |  |  |
| adminComments |  | array |  |  |
| qualityDocuments |  | array |  |  |
| consignmentPhotos |  | array |  |  |
| currencySnapshot |  | Number |  |  |
| billEmailRecord |  | array |  |  |
| deliveryTrackingLink |  | String |  |  |
| adminOwnerId |  | String |  |  |
| shippingCarrier |  | String |  |  |
| isNoQCDocChecked |  | Boolean |  |  |
| isNoConsignmentsChecked |  | Boolean |  |  |
| paymentTerm |  | Number |  |  |
| zoho_bill_id |  | String |  |  |
| zoho_sync_status |  | String |  | one of: pending, synced, failed, deleted |
| zoho_sync_error |  | String |  |  |
| zoho_sync_timestamp |  | Date |  |  |
| zoho_sync_retry_count |  | Number |  |  |
| zoho_sync_last_retry_at |  | Date |  |  |
| zoho_sync_next_retry_at |  | Date |  |  |
| zohoLineItemSyncLog |  | new[] |  |  |
| zoho_requires_review |  | Boolean |  |  |

## Bill (SC (Supply Chain)) - status changes

- `approveBill` sets status to approved
- `getOrderForSupplierNew` sets status to Closed (only when status is Unapproved / Closed / active / billed)
- `handleBillDeleted` sets status to draft
- `handleBillUpdated` sets status to open / draft / overdue
- `isSnapshotStale` sets status to pending for approval / Shipped
- `rejectBill` sets status to rejected
- `updateRemittanceDateForBill` sets status to paid / Closed (only when status is paid)

## Bill (SC (Supply Chain)) - statuses and allowed values

- zoho_sync_status: pending, synced, failed, deleted

## Bill (SC (Supply Chain)) - API endpoints

| Method | Path | Handler | Permission | File |
| --- | --- | --- | --- | --- |
| POST | /export/supplier-bills | exportSupplierBills |  | routes/admin/exportRoutes.js |
| GET | /admin/zoho/status | getZohoIntegrationStatus |  | routes/AdminRoute.js |
| GET | /admin/bill-review-status | getBillReviewStatus |  | routes/AdminRoute.js |
| GET | /admin/get-dashboard-data-supplier | fetchDashboardDataForSupplier |  | routes/AdminRoute.js |
| GET | /admin/common/bill-timing | getBillTimingData |  | routes/AdminRoute.js |
| GET | /admin/process-timing | getBillTimingData |  | routes/AdminRoute.js |
| GET | /admin/fetch-filtered-bills | fetchFilteredBills |  | routes/AdminRoute.js |
| GET | /admin/get-bill-for-bill-number-search/:id | fetchBillForBillNumberSearch |  | routes/AdminRoute.js |
| GET | /admin/get_bill_by_id/:id | getBillById |  | routes/AdminRoute.js |
| POST | /admin/update-bill-comment | updateBillComment |  | routes/AdminRoute.js |
| POST | /admin/update/bill/qualitydoc | updateBillQualityDoc |  | routes/AdminRoute.js |
| POST | /admin/update/bill/consignmentPhoto | updateBillConsignmentPhotos |  | routes/AdminRoute.js |
| POST | /admin/update-bill-shipped-date | updateShippedDateForBill |  | routes/AdminRoute.js |
| POST | /admin/update-bill-deliveryLink | updateDeliveryLinkForBill |  | routes/AdminRoute.js |
| PUT | /admin/approve-bill | approveBill |  | routes/AdminRoute.js |
| PUT | /admin/reject-bill | rejectBill |  | routes/AdminRoute.js |
| POST | /admin/update-bill-remittance-date | updateRemittanceDateForBill |  | routes/AdminRoute.js |
| POST | /admin/change-bill-admin-owner | changeBillAdminOwner |  | routes/AdminRoute.js |
| PUT | /admin/update-ship-carrier | updateBillShippingCarrier |  | routes/AdminRoute.js |
| DELETE | /admin/delete-bill-document | deleteBillDocument |  | routes/AdminRoute.js |
| POST | /admin/upload-bill-document | uploadBillDocument |  | routes/AdminRoute.js |
| GET | /common/bills/purchase-order/:poId | getBillsByPoId |  | routes/CommonRoute.js |
| PUT | /common/bill/ship-data | updateBillShipData |  | routes/CommonRoute.js |
| GET | /get-orders-for-supplier/:supplierId | getOrderForSupplier |  | routes/UserRoute.js |
| POST | /upload-consignment-photo-by-supplier | updateConsignMentPhotoFromSupplier |  | routes/UserRoute.js |
| POST | /upload-quality-document-by-supplier | updateQualityDocsFromSupplier |  | routes/UserRoute.js |
| POST | /create-bill-for-po | createBillForPurchaseOrder |  | routes/UserRoute.js |
| POST | /get-order-for-supplier | getOrderForSupplierNew |  | routes/UserRoute.js |
| POST | /webhooks/zoho/bill-updated | handleBillUpdated |  | routes/webhooks.js |
| POST | /webhooks/zoho/bill-deleted | handleBillDeleted |  | routes/webhooks.js |

## Bill (SC (Supply Chain)) - backend logic

- `approveBill` (controllers/admin/index.js)
- `calculatePurchaseOrderAvailability` (controllers/webhooks/ZohoWebhookController.js)
- `changeBillAdminOwner` (controllers/admin/index.js)
- `createBillForPurchaseOrder` (controllers/afterLogin/index.js)
- `deleteBillDocument` (controllers/admin/index.js)
- `ensurePoPeriod` (controllers/admin/index.js)
- `exportSupplierBills` (controllers/admin/exportController.js): Export Supplier Bills
- `fetchBillForBillNumberSearch` (controllers/admin/index.js)
- `fetchDashboardDataForSupplier` (controllers/admin/index.js)
- `fetchFilteredBills` (controllers/admin/index.js)
- `getBillById` (controllers/admin/index.js)
- `getBillReviewStatus` (controllers/admin/index.js)
- `getBillTimingData` (controllers/admin/index.js)
- `getBillsByPoId` (controllers/common/index.js)
- `getOrderForSupplier` (controllers/afterLogin/index.js)
- `getOrderForSupplierNew` (controllers/afterLogin/index.js)
- `getZohoIntegrationStatus` (controllers/admin/index.js)
- `handleBillDeleted` (controllers/webhooks/ZohoWebhookController.js): Handle Zoho Books bill deleted webhook This is triggered when a bill is deleted in Zoho Books
- `handleBillUpdated` (controllers/webhooks/ZohoWebhookController.js): Handle Zoho Books bill updated webhook This is triggered when a bill is updated in Zoho Books (e.g., paid, sent, etc.)
- `isSnapshotStale` (controllers/afterLogin/index.js)
- `rejectBill` (controllers/admin/index.js)
- `runZohoBillRetryCycle` (cron/zohoSyncRetryScheduler.js)
- `syncBillToZoho` (services/ZohoBillSyncService.js): Sync bill to Zoho Books Makes a request to make_backend which handles the actual Zoho sync @param {String} billId - Local bill MongoDB ID @returns {Object} { success, zoho_bill_id, error }
- `updateBillComment` (controllers/admin/index.js)
- `updateBillConsignmentPhotos` (controllers/admin/index.js)
- `updateBillQualityDoc` (controllers/admin/index.js)
- `updateBillShipData` (controllers/common/index.js)
- `updateBillShippingCarrier` (controllers/admin/index.js)
- `updateConsignMentPhotoFromSupplier` (controllers/afterLogin/index.js): Old order api , reused to bill purpose.
- `updateDeliveryLinkForBill` (controllers/admin/index.js)

## Bill (SC (Supply Chain)) - screens and UI

- `component/BillDisplayModal.jsx` - shown inside: routes/OrderDetails/OrderDetails.jsx
