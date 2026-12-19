# purchaseOrder (SC (Supply Chain))

Data entity `purchaseOrder` in the SC (Supply Chain) application. Defined in `model/PurchaseOrderModel.js`. 37 fields.

Summary: Supported actions: associateSOToPO; calculatePurchaseOrderAvailability; callBackToSaveEmailTrackingInfo; cancelRFQStatus; changePurchaseOrderAdminOwner; closePurchaseOrder; createBillForPurchaseOrder; createPurchaseOfferOrder.

## purchaseOrder (SC (Supply Chain)) - fields

| Field | Shown in the UI as | Type | Meaning | Notes |
| --- | --- | --- | --- | --- |
| supplierRfqOfferId |  | ObjectId |  | required; links to supplierRfqOffer |
| supplierId |  | ObjectId |  | required; links to SupplierCompany |
| pORefId |  | String |  | required |
| salesOrderId |  | String |  |  |
| purchaseOrderNumber |  | String |  |  |
| completedOn |  | Date |  |  |
| isCompleted |  | Boolean |  |  |
| isNoPO |  | Boolean |  |  |
| totalAmount |  | Number |  |  |
| deliveryComment |  | String |  |  |
| deliveryDate |  | Date |  |  |
| shippedDate |  | Date |  |  |
| currencySnapshot |  | Number |  | required |
| expectedShippingDates |  | array |  |  |
| shippingAddress |  | String |  | required |
| deliveryTrackingLink |  | String |  |  |
| status |  | String |  |  |
| isPoAccepted |  | Boolean |  |  |
| poAcceptanceDate |  | Date |  |  |
| poApprovedDate |  | Date |  |  |
| shippingCarrier |  | String |  |  |
| adminComments |  | array |  | links to User |
| qualityRating |  | Number |  |  |
| valueForMoneyRating |  | Number |  |  |
| overAllRating |  | Number |  |  |
| feedBackComment |  | String |  |  |
| qualityDocuments |  | array |  |  |
| consignmentPhoto |  | array |  |  |
| qrCodeImage |  | String |  |  |
| qrCodeDrawingFile |  | String |  |  |
| adminOwnerId |  | String |  |  |
| pOEmailRecord |  | array |  |  |
| isEmailConfirmationSent |  | Boolean |  |  |
| poNotes |  | String |  |  |
| poTerms |  | String |  |  |
| adjustmentValue |  | Number |  |  |
| currencyChangeRecord |  | array |  |  |

## purchaseOrder (SC (Supply Chain)) - status changes

- `closePurchaseOrder` sets status to Closed
- `createPurchaseOfferOrder` sets status to Active Order / Completed / Not Available
- `createPurchaseOrder` sets status to Active Order / Draft / Unapproved / Not Available
- `createPurchaseOrderOffer` sets status to Draft / Active Order / Not Available
- `getOrderForSupplierNew` sets status to Closed (only when status is Unapproved / Closed / active / billed)
- `handleAcceptPO` sets status to Order Processing
- `handleApprovePurchaseOrder` sets status to Awaiting PO Acceptance
- `handlePOCancel` sets status to Cancelled / Unapproved / Offer Pending Acceptance / Not Available / Pending for Quotation
- `isSnapshotStale` sets status to pending for approval / Shipped
- `submitRaiseIssueForPO` sets status to Under Resolution
- `updatePurchaseOrderStatusFromAvailability` sets status to Shipped / Order Processing (only when status is Shipped / Delivered / Closed / Cancelled)
- `updateRFQ` sets status to Under Review
- `updateRemittanceDateForBill` sets status to paid / Closed (only when status is paid)

## purchaseOrder (SC (Supply Chain)) - related entities

Referenced by: Bill, poIssue

## purchaseOrder (SC (Supply Chain)) - API endpoints

| Method | Path | Handler | Permission | File |
| --- | --- | --- | --- | --- |
| POST | /export/purchase-orders | exportPurchaseOrders |  | routes/admin/exportRoutes.js |
| POST | /admin/create-purchase-order | createPurchaseOrder |  | routes/AdminRoute.js |
| GET | /admin/fetch-rfq-by-id/:id | fetchRFQById |  | routes/AdminRoute.js |
| PUT | /admin/update-rfq | updateRFQ |  | routes/AdminRoute.js |
| PATCH | /admin/update-supplier-rfq-line-items | updateSupplierRFQLineItems |  | routes/AdminRoute.js |
| PUT | /admin/update-offer-parts-data | updateOfferPartsData |  | routes/AdminRoute.js |
| GET | /admin/get-purchase-order-by-id/:id | getPurchaseOrderById |  | routes/AdminRoute.js |
| PUT | /admin/update-purchase-order-po-number-by-id | updatePurchaseOrderNumber |  | routes/AdminRoute.js |
| POST | /admin/update-order-comment | handleOrderAdminComment |  | routes/AdminRoute.js |
| PUT | /admin/order-rating | updatePurchaseOrderRating |  | routes/AdminRoute.js |
| POST | /admin/submit-feed-back | submitFeedBack |  | routes/AdminRoute.js |
| POST | /admin/update-delivery-date | updateDeliveryDateForPO |  | routes/AdminRoute.js |
| POST | /admin/update-shipped-date | updateShippedDateForPO |  | routes/AdminRoute.js |
| POST | /admin/update-deliveryLink | updateDeliveryLinkForPO |  | routes/AdminRoute.js |
| POST | /admin/close-purchase-order | closePurchaseOrder |  | routes/AdminRoute.js |
| POST | /admin/update-order-partsdata | updateOrderPartsDataForPO |  | routes/AdminRoute.js |
| POST | /admin/update-order-shipping-address | updateOrderShippingAddressForPO |  | routes/AdminRoute.js |
| POST | /admin/submit-issue-for-po | submitRaiseIssueForPO |  | routes/AdminRoute.js |
| PUT | /admin/cancel-purchase-order | handlePOCancel |  | routes/AdminRoute.js |
| POST | /admin/handle-po-doc-info-update | handlePoDocInfoUpdate |  | routes/AdminRoute.js |
| POST | /admin/update-po-rate | updatePoRate |  | routes/AdminRoute.js |
| PATCH | /admin/cancel-rfq-status/:rfqOfferId | cancelRFQStatus |  | routes/AdminRoute.js |
| POST | /admin/update/order/qr-information-update | updateQRInformation |  | routes/AdminRoute.js |
| POST | /admin/update/order/qualitydoc | upDateQualityDocs |  | routes/AdminRoute.js |
| POST | /admin/update/order/consignmentPhoto | updateOrderConsignmentPictures |  | routes/AdminRoute.js |
| POST | /admin/change-purchase-order-admin-owner | changePurchaseOrderAdminOwner |  | routes/AdminRoute.js |
| POST | /admin/associate-so-to-po | associateSOToPO |  | routes/AdminRoute.js |
| POST | /admin/delete-draft-po | handleDeleteDraftOrder |  | routes/AdminRoute.js |
| POST | /admin/approve-final-po | handleApprovePurchaseOrder |  | routes/AdminRoute.js |
| POST | /admin/send-email-confirmation | sendEmailForPurchaseOrder |  | routes/AdminRoute.js |
| POST | /admin/update-po-notes | updatePONotes |  | routes/AdminRoute.js |
| GET | /admin/get-po-by-rfq-id/:id | getPOBySupplierRFQId |  | routes/AdminRoute.js |
| POST | /admin/update-order-charges | updateOrderCharges |  | routes/AdminRoute.js |
| GET | /admin/get-dashboard-data-supplier | fetchDashboardDataForSupplier |  | routes/AdminRoute.js |
| GET | /admin/ytd-spend | getYtdSpendData |  | routes/AdminRoute.js |
| GET | /admin/fetch-filtered-pos | fetchFilteredPOs |  | routes/AdminRoute.js |
| POST | /admin/update-bill-remittance-date | updateRemittanceDateForBill |  | routes/AdminRoute.js |
| GET | /admin/get-purchase-orders-for-ref-id-search/:id | fetchPurchaseOrdersForRefIdSearch |  | routes/AdminRoute.js |
| POST | /admin/fetch-attach-purchase-orders | fetchAttachPurchaseOrders |  | routes/AdminRoute.js |
| GET | /admin/get-other-offer-rfq-from-quoteId | getOtherOfferRfqFromQuoteId |  | routes/AdminRoute.js |

## purchaseOrder (SC (Supply Chain)) - backend logic

- `associateSOToPO` (controllers/admin/index.js)
- `calculatePurchaseOrderAvailability` (controllers/webhooks/ZohoWebhookController.js)
- `callBackToSaveEmailTrackingInfo` (controllers/admin/index.js)
- `cancelRFQStatus` (controllers/admin/index.js)
- `changePurchaseOrderAdminOwner` (controllers/admin/index.js)
- `closePurchaseOrder` (controllers/admin/index.js)
- `createBillForPurchaseOrder` (controllers/afterLogin/index.js)
- `createPurchaseOfferOrder` (controllers/afterLogin/index.js)
- `createPurchaseOrder` (controllers/admin/index.js)
- `createPurchaseOrderOffer` (controllers/afterLogin/index.js)
- `downloadPurchaseOrderPdf` (controllers/common/index.js)
- `ensurePoPeriod` (controllers/admin/index.js)
- `exportPurchaseOrders` (controllers/admin/exportController.js): Export Purchase Orders
- `fetchAttachPurchaseOrders` (controllers/admin/index.js)
- `fetchDashboardDataForSupplier` (controllers/admin/index.js)
- `fetchFilteredPOs` (controllers/admin/index.js)
- `fetchPurchaseOrdersForRefIdSearch` (controllers/admin/index.js)
- `fetchRFQById` (controllers/admin/index.js)
- `getOrderByPoId` (controllers/afterLogin/index.js)
- `getOrderForSupplier` (controllers/afterLogin/index.js)
- `getOrderForSupplierNew` (controllers/afterLogin/index.js)
- `getOtherOfferRfqFromQuoteId` (controllers/admin/index.js)
- `getPOBySupplierRFQId` (controllers/admin/index.js)
- `getPOWithAssociatedSO` (controllers/common/index.js)
- `getPurchaseOrderById` (controllers/admin/index.js)
- `getYtdSpendData` (controllers/admin/index.js)
- `handleAcceptPO` (controllers/common/index.js)
- `handleApprovePurchaseOrder` (controllers/admin/index.js)
- `handleDeleteDraftOrder` (controllers/admin/index.js)
- `handleOrderAdminComment` (controllers/admin/index.js)
