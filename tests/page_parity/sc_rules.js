// The card rules of three Supply Chain admin pages, copied verbatim from the Supply Chain backend
// (controllers/admin/index.js on prod-pipl-deploy 9c39945): Supplier Bills (fetchFilteredBills, lines 5109-5112),
// Purchase Orders (fetchFilteredPOs, lines 5678-5704) and RFQ & Offers (fetchFilteredRFQs, lines 6298-6304).
// Reads {allBills, allPurchaseOrders, allRFQs} (purchase orders shaped like the page's aggregate) and prints the counts.
const { allBills, allPurchaseOrders, allRFQs } = JSON.parse(require("fs").readFileSync(process.argv[2], "utf8"));

    const localUnapprovedBills = allBills.filter(item => item.status == 'pending for approval');
    const localApprovedBills = allBills.filter(item => item.status == 'approved');
    const localRejectedBills = allBills.filter(item => item.status == 'rejected');
    const localPaidBills = allBills.filter(item => item.status == 'paid');

    let localDraftOrder = allPurchaseOrders?.filter((item) => item.status == "Draft");
    let localAwaitingOrders = allPurchaseOrders?.filter((item) => item.status == "Awaiting PO Acceptance" && !item.isCompleted);
    let localClosedOrder = allPurchaseOrders?.filter((item) => item.isCompleted || item.status == "Closed");
    let localUnderResolutionOrders = allPurchaseOrders?.filter((item) => item.status == "Under Resolution" && !item.isCompleted);
    let localCancelledOrder = allPurchaseOrders?.filter((item) => item.status == "Cancelled");
    let localBilledOrder = allPurchaseOrders?.filter((item) => (item.billsForOrder.length > 0) && !item.isCompleted);
    let localShippedOrder = allPurchaseOrders?.filter((item) => ((item.status == "Shipped" || item.status == "Delivered") || (item.billsForOrder.length > 0)) && !item.isCompleted && item.status != "Cancelled");
    let localProcessingOrders = allPurchaseOrders?.filter((item) => item.status == "Order Processing" && !item.isCompleted);

    localProcessingOrders = localProcessingOrders.filter((item) => {
      let billForPoArr = [...item.billsForOrder].filter(bill => !bill.isRejected);
      let localAvailableQtyData = {};
      item?.supplierRfqOfferId?.partsData
        ?.filter((lineItem) => lineItem?.isPartSelected !== false)
        ?.forEach((lineItem) => {
          localAvailableQtyData[lineItem._id] = lineItem.qty;
        });
      if (billForPoArr.length > 0) {
        billForPoArr.forEach((bill) => {
          bill?.partsData?.forEach((lineItem) => {
            localAvailableQtyData[lineItem.partItemId] =
              (localAvailableQtyData[lineItem.partItemId] || 0) - (lineItem?.shippedQty || 0);
          });
        });
      }
      return !Object.values(localAvailableQtyData).every(qty => qty <= 0);
    });

    let localCompletedRFQ = allRFQs.filter(
      (item) => item.rfqOfferStatus === "completed" || item.rfqOfferStatus === "offer accepted"
    );
    let localInProgressRFQ = allRFQs.filter(item => item.rfqOfferStatus == 'in-progress')
    let localActiveRFQ = allRFQs.filter(item => item.rfqOfferStatus == 'active')
    let localCancelledRFQ = allRFQs.filter(item => item.rfqOfferStatus == 'cancelled')
    let localCancelledOfferRFQ = allRFQs.filter(item => item.rfqOfferStatus == 'cancelled-offer')

console.log(JSON.stringify({
  bills: { all: allBills.length, pending_for_approval: localUnapprovedBills.length, approved: localApprovedBills.length,
           paid: localPaidBills.length, rejected: localRejectedBills.length },
  purchase_orders: { all: allPurchaseOrders.length, draft: localDraftOrder.length, awaiting_po_acceptance: localAwaitingOrders.length,
                     order_processing: localProcessingOrders.length, shipped: localShippedOrder.length, billed: localBilledOrder.length,
                     completed: localClosedOrder.length, issues: localUnderResolutionOrders.length, cancelled: localCancelledOrder.length },
  rfqs: { all: allRFQs.length, active: localActiveRFQ.length, in_progress: localInProgressRFQ.length, completed: localCompletedRFQ.length,
          cancelled: localCancelledRFQ.length, declined_offers: localCancelledOfferRFQ.length },
}));
