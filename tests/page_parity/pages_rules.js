// Parity harness: the admin Sales Orders and Quotations page rules, copied verbatim from the ERP backend
// (controllers/admin/index.js, fetchFilteredOrders and fetchFilteredQuotes on prod-pipl-deploy), fed with JSON records.
// Run by tests/test_page_parity.py. Only the moment() calls are replaced by a tiny shim and the data comes from a file.
const fs = require("fs");
// moment(x).diff(y) in milliseconds; an empty (null or missing) date is an invalid moment, so the difference is NaN
const moment = (t) => ({ diff: (u) => (u === null || u === undefined) ? NaN : new Date(t).getTime() - new Date(u).getTime() });
const { allCheckouts, allQuotes } = JSON.parse(fs.readFileSync(process.argv[2], "utf8"));
// ---- Sales Orders page rules (verbatim) ----
    let localHoldOrders = allCheckouts.filter(
      (item) => item.status === "hold"
    );

    let localIssuesOrders = allCheckouts.filter(
      (item) =>
        item.status !== "hold" &&
        item.issuesForOrder?.length > 0 &&
        item.issuesForOrder.some((issue) => !issue.isIssueClosed)
    );

    let localCompletedOrder = allCheckouts.filter(
      (item) =>
        item.status !== "refunded" &&
        item.status !== "cancelled" &&
        item.status !== "hold" &&
        item.isCompleted &&
        !(
          item?.issuesForOrder?.length > 0 &&
          item.issuesForOrder.some((issue) => !issue.isIssueClosed)
        )
    );

    let localCancelledOrder = allCheckouts.filter(
      (item) =>
        item.status === "refunded" ||
        (item.status === "cancelled" &&
          !(
            item?.issuesForOrder?.length > 0 &&
            item.issuesForOrder.some((issue) => !issue.isIssueClosed)
          ))
    );

    let localDeliveredOrder = allCheckouts.filter(
      (item) =>
        item.status !== "refunded" &&
        item.status !== "cancelled" &&
        item.status !== "hold" &&
        !item.isCompleted &&
        !(
          item.issuesForOrder?.length > 0 &&
          item.issuesForOrder.some((issue) => !issue.isIssueClosed)
        ) &&
        item.invoicesForOrder?.length > 0 &&
        !item.invoicesForOrder.some((inv) => inv.isSent) &&
        item.invoicesForOrder.some(
          (inv) => inv.shippedDate && inv.deliveryDate && !inv.isSent
        )
    );

    let localShippedOrder = allCheckouts.filter(
      (item) =>
        item.status !== "refunded" &&
        item.status !== "cancelled" &&
        item.status !== "hold" &&
        !item.isCompleted &&
        !(
          item.issuesForOrder?.length > 0 &&
          item.issuesForOrder.some((issue) => !issue.isIssueClosed)
        ) &&
        item.invoicesForOrder?.length > 0 &&
        !item.invoicesForOrder.some((inv) => inv.isSent) &&
        item.invoicesForOrder.some(
          (inv) => inv.shippedDate && !inv.isSent
        ) &&
        !item.invoicesForOrder
          .filter((inv) => !inv.isSent)
          .every((inv) => inv.deliveryDate)
    );

    let localInProgressOrders = allCheckouts.filter(
      (item) =>
        item.status !== "refunded" &&
        item.status !== "cancelled" &&
        item.status !== "hold" &&
        !item.isCompleted &&
        !item.shippedDate &&
        !(
          item.issuesForOrder?.length > 0 &&
          item.issuesForOrder.some((issue) => !issue.isIssueClosed)
        )
    );

    localInProgressOrders = localInProgressOrders.filter((item) => {
      let invoiceForSOArr = item.invoicesForOrder ? [...item.invoicesForOrder] : [];
      let localAvailableQtyData = {};
      item?.quoteId?.partsData?.forEach((lineItem) => {
        localAvailableQtyData[lineItem._id] = lineItem.Qty;
      });
      if (invoiceForSOArr.length > 0) {
        invoiceForSOArr.forEach((invoice) => {
          invoice?.partsData?.forEach((lineItem) => {
            localAvailableQtyData[lineItem.partItemId] =
              (localAvailableQtyData[lineItem.partItemId] || 0) -
              (lineItem?.shippedQty || 0);
          });
        });
      }

      let isAllQuantityInvoiced = Object.values(localAvailableQtyData).every(
        (qty) => qty <= 0
      );

      if (!isAllQuantityInvoiced || (item.invoicesForOrder?.some(inv => !inv.shippedDate && !inv.deliveryDate))) {
        return true;
      } else {
        return false;
      }
    });

    let invoicedOrders = allCheckouts.filter(
      (item) =>
        item.status !== "hold" &&
        item.invoicesForOrder?.length > 0 &&
        item.invoicesForOrder.some((inv) => inv.isSent) &&
        item.status !== "refunded" &&
        item.status !== "cancelled" &&
        !item.isCompleted
    );

// ---- Quotations page rules (verbatim) ----
    let localCompletedQuote = allQuotes?.filter(
      (item) => item.myorders && !item.isCancelled && item?.isLogged
    );
    let localCancelledQuote = allQuotes?.filter(
      (item) =>
        ((moment(Date.now()).diff(item.updatedAt) / (1000 * 3600 * 24) > 45 &&
          !item.myorders) ||
          item.isCancelled) && item?.isLogged
    );
    let localInProgressQuote = allQuotes?.filter(
      (item) =>
        !item.myorders &&
        moment(Date.now()).diff(item.updatedAt) / (1000 * 3600 * 24) <= 45 &&
        !item.isCancelled && item?.isLogged
    );

    const localUnloggedQuote = allQuotes?.filter((item) => !item?.isLogged);


    let localInReviewQuote = localInProgressQuote?.filter((el) => {
      if (el.selectedProcess >= 3) {
        return (!el.isSent && !el.isEmailSent) &&
          !el.userTargetCost &&
          !el.isTargetCostActivated
      }
      return ((!el.price1 && !el.price2 && !el.price3) || ((el.isManualReviewRequiredAutomatedProcess && !(el.isSent || el.isEmailSent)))) && !el.userTargetCost &&
        !el.isTargetCostActivated
    });


    let localSentQuote = localInProgressQuote?.filter((el) => {
      if (el.selectedProcess >= 3) {
        return (el.isSent || el.isEmailSent) && !el.myorders && (moment(Date.now()).diff(el.updatedAt) / (1000 * 3600 * 24) <= 45) && !el.isCancelled && ((
          !el.isTargetCostActivated
        ));
      }
      return (el.price1 || el.price2 || el.price3 || el.stManualPrice) && ((!el.isManualReviewRequiredAutomatedProcess) || (el.isManualReviewRequiredAutomatedProcess && (el.isSent || el.isEmailSent))) && !el.myorders && (moment(Date.now()).diff(el.updatedAt) / (1000 * 3600 * 24) <= 45) && !el.isCancelled && !el.myorders && !el.isTargetCostActivated
        ;
    });


    let localTargetCostRequested = localInProgressQuote?.filter((item) => (item.isTargetCostActivated && !item.userTargetCost && !item.myorders && !item.isTargetCostUpdatedByAdmin) && !item.isCancelled && (item.price3 || item.price1 || item.price2));

    let localTargetCostReceived = localInProgressQuote?.filter((item) => (item.isTargetCostActivated && item.userTargetCost && !item.isTargetCostUpdatedByAdmin && !item.myorders && (item.price3 || item.price1 || item.price2) && !item.isCancelled));


    localInReviewQuote; localSentQuote; localTargetCostRequested; localTargetCostReceived;
    const allQuotesTabQuotes = [...localCompletedQuote, ...localCancelledQuote, ...localInReviewQuote, ...localSentQuote, ...localTargetCostRequested, ...localTargetCostReceived];
    function processVersioning(quotesArray) {
      let finalQuotes = [];
      let quotationsRelatedToRefIds = [];
      let quotationsByRef = {};
      // First, group by Ref
      quotesArray.forEach((quote) => {
        if (!quotationsByRef[quote.RefId]) {
          quotationsByRef[quote.RefId] = [];
        }
        quotationsByRef[quote.RefId].push(quote);
      });
      // Then, for each Ref, find the max version and separate them
      Object.keys(quotationsByRef).forEach((ref) => {
        let quotations = quotationsByRef[ref];
        // Find the max version
        let maxVersion = Math.max(...quotations.map((q) => q.version));
        // Separate max version from non-max versions
        quotations.forEach((quote) => {
          if (quote.version === maxVersion) {
            finalQuotes.push(quote);
          } else {
            quotationsRelatedToRefIds.push(quote);
          }
        });
      });
      return { finalQuotes, quotationsRelatedToRefIds };
    }


const cnt = (a) => processVersioning(a).finalQuotes.length;
console.log(JSON.stringify({
  orders: { all: allCheckouts.length, in_progress: localInProgressOrders.length, hold: localHoldOrders.length, shipped: localShippedOrder.length,
            delivered: localDeliveredOrder.length, invoiced: invoicedOrders.length, completed: localCompletedOrder.length,
            issues: localIssuesOrders.length, cancelled: localCancelledOrder.length },
  quotes: { all: cnt(allQuotesTabQuotes), unlogged_draft: cnt(localUnloggedQuote), draft: cnt(localInReviewQuote), ready_to_order: cnt(localSentQuote),
            target_cost_requested: cnt(localTargetCostRequested), target_cost_received: cnt(localTargetCostReceived),
            completed: cnt(localCompletedQuote), cancelled: cnt(localCancelledQuote) },
}));
