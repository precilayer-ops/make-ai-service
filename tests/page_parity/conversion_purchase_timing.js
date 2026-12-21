// The ERP Spend Dashboard's Sales Conversion, Purchase Spend and Process Timing rules, copied from the ERP (prod-pipl-deploy):
//  - backend controllers/admin/index.js getYtdConversionData (quote and order values, grouping by customer and technology, ratios,
//    change against the previous period) and getProcessTimingData (days to send a quote, days to pay an invoice)
//  - Supply Chain backend controllers/admin/index.js getYtdSpendData (purchase order totals by supplier, technology, quote, month)
//    and getBillTimingData (days from a bill's creation to its remittance)
//  - frontend SpendDashboard.jsx (spendsByCustomer from spendsByQuote and the quotes mapping)
//  - utils/utilsFunction.js tax helpers (verbatim; only console.log lines removed)
// Reads {quotes, checkouts, prevQuotes, prevCheckouts, pos, quoteCustomers, quotesTiming, invoicesTiming, billsTiming}: the rows the
// aggregations hand to the controllers' JavaScript. Run with TZ=UTC.
const input = JSON.parse(require("fs").readFileSync(process.argv[2], "utf8"));
function calculateTaxAmount(price, taxPercent) {
    if (!price || !taxPercent) return 0;

    const amount = (Number(price) * Number(taxPercent)) / 100;

    return Number(amount);
}


function calculateTotalTaxByTaxIndex(
    quote,
    priceIndex,
    taxIndex,
    orderCertificationsCost,
    shippingCharge
) {
    if (!quote || !priceIndex || !taxIndex) return 0;

    // 1️⃣ Parts tax
    const partsTax =
        quote?.partsData?.reduce((acc, item) => {
            const price = Number(item?.[`price${priceIndex}`]) || 0;
            const tax = Number(item?.[`tax${taxIndex}`]) || 0;
            const qty = Number(item?.Qty) || 0;

            return acc + calculateTaxAmount(price, tax) * qty;
        }, 0) || 0;

    // 2️⃣ Certification tax (argument overrides quote)
    const certificationBase =
        orderCertificationsCost ??
        quote?.orderCertificationsCost ??
        0;

    const certificationTax = calculateTaxAmount(
        certificationBase,
        Number(quote?.[`certificationTax${taxIndex}`]) || 0
    );

    // 3️⃣ Shipping tax (argument overrides quote)
    const shippingBase =
        shippingCharge ??
        quote?.[`shippingCharge${priceIndex}`] ??
        0;

    const shippingTax = calculateTaxAmount(
        shippingBase,
        Number(quote?.[`shippingTax${taxIndex}`]) || 0
    );

    const totalTax = partsTax + certificationTax + shippingTax;

    return totalTax;
}


const calculateQuoteTotalByShipMethodByPercentageValue = (
    quote = {},
    selectedShipMethod,
    taxes = [],
    certificationCost,
    shippingCost
) => {
    const safeNumber = (v) => Number(v) || 0;

    const priceIndex = selectedShipMethod;

    // Base amounts (arguments override quote)
    const certification =
        certificationCost ?? quote?.orderCertificationsCost ?? 0;

    const shipping =
        shippingCost ?? quote?.[`shippingCharge${priceIndex}`] ?? 0;

    const price = quote?.partsData ? quote.partsData.reduce((acc, item) => {
        const itemPrice = Number(item?.[`price${priceIndex}`]) || 0;
        const qty = Number(item?.Qty) || 0;
        return acc + (itemPrice * qty);
    }, 0) : (quote?.[`price${priceIndex}`] ?? 0);
    if (!price) return 0;

    // Total tax (parts + certification + shipping)
    const totalTax = taxes.reduce((acc, _, index) => {
        const taxIndex = index + 1;

        return (
            acc +
            calculateTotalTaxByTaxIndex(
                quote,
                priceIndex,
                taxIndex,
                certification,
                shipping
            )
        );
    }, 0);

    // });

    return (
        safeNumber(price) +
        safeNumber(shipping) +
        safeNumber(certification) +
        safeNumber(totalTax)
    );
};



const processNames = { 1: "CNC Machining", 2: "3D Printing", 3: "Sheet Metal Fabrication", 4: "Injection Molding/Casting", 5: "Complete Assembly", 6: "Vacuum Casting", 7: "Jigs and Fixtures", 8: "Off-the-shelf parts (OEM)", 11: "Others", 12: "Reverse Engineering" };

// ---- getYtdConversionData ----
function conversion(quotesList, checkoutsList) {
    const calculatedQuotes = quotesList.map(item => {
      const taxes = [
        { label: item?.companyInfo?.taxesLabel, tax: Number(item?.companyInfo?.taxes) || 0 },
        { label: item?.companyInfo?.taxes2Label, tax: Number(item?.companyInfo?.taxes2) || 0 },
      ].filter((t) => t.tax > 0);
      const totalWithoutTax = Number(calculateQuoteTotalByShipMethodByPercentageValue(item, 1, [], item.orderCertificationsCost, item.shippingCharge1 || 0)) || 0;
      const totalWithTax = Number(calculateQuoteTotalByShipMethodByPercentageValue(item, 1, taxes, item.orderCertificationsCost, item.shippingCharge1 || 0)) || 0;
      return {
        companyId: item?.companyInfo?._id || null,
        companyName: item?.companyInfo?.companyName || "Individual Customer",
        selectedProcess: item.selectedProcess,
        exTax: totalWithoutTax,
        incTax: totalWithTax
      };
    });
    const calculatedCheckouts = checkoutsList.map(item => {
      const taxes = [
        { label: item?.companyInfo?.taxesLabel, tax: Number(item?.companyInfo?.taxes) || 0 },
        { label: item?.companyInfo?.taxes2Label, tax: Number(item?.companyInfo?.taxes2) || 0 },
      ].filter((t) => t.tax > 0);
      const selectedShipMethod = item?.quoteSelectedShipMethod;
      const totalWithoutTax = Number(calculateQuoteTotalByShipMethodByPercentageValue(item.quoteId, selectedShipMethod, [], item.orderCertificationsCost, item.shippingCharge)) || 0;
      const totalWithTax = Number(calculateQuoteTotalByShipMethodByPercentageValue(item.quoteId, selectedShipMethod, taxes, item.orderCertificationsCost, item.shippingCharge)) || 0;
      return {
        companyId: item?.companyInfo?._id || null,
        companyName: item?.companyInfo?.companyName || "Individual Customer",
        selectedProcess: item?.quoteId?.selectedProcess,
        exTax: totalWithoutTax,
        incTax: totalWithTax
      };
    });
    const ratios = (item) => ({
        quoteValueExTax: item.quoteValueExTax,
        quoteValueIncTax: item.quoteValueIncTax,
        orderValueExTax: item.orderValueExTax,
        orderValueIncTax: item.orderValueIncTax,
        quoteToOrderRatioExTax: item.orderValueExTax > 0 ? (item.quoteValueExTax / item.orderValueExTax) * 100 : 0,
        quoteToOrderRatioIncTax: item.orderValueIncTax > 0 ? (item.quoteValueIncTax / item.orderValueIncTax) * 100 : 0,
        conversionRateExTax: item.quoteValueExTax > 0 ? (item.orderValueExTax / item.quoteValueExTax) * 100 : 0,
        conversionRateIncTax: item.quoteValueIncTax > 0 ? (item.orderValueIncTax / item.quoteValueIncTax) * 100 : 0
    });
    const customerMap = new Map();
    calculatedQuotes.forEach(q => {
      const cId = q.companyId ? q.companyId.toString() : "individual";
      if (!customerMap.has(cId)) {
        customerMap.set(cId, { companyName: q.companyName, quoteValueExTax: 0, quoteValueIncTax: 0, orderValueExTax: 0, orderValueIncTax: 0 });
      }
      const existing = customerMap.get(cId);
      existing.quoteValueExTax += q.exTax;
      existing.quoteValueIncTax += q.incTax;
    });
    calculatedCheckouts.forEach(c => {
      const cId = c.companyId ? c.companyId.toString() : "individual";
      if (!customerMap.has(cId)) {
        customerMap.set(cId, { companyName: c.companyName, quoteValueExTax: 0, quoteValueIncTax: 0, orderValueExTax: 0, orderValueIncTax: 0 });
      }
      const existing = customerMap.get(cId);
      existing.orderValueExTax += c.exTax;
      existing.orderValueIncTax += c.incTax;
    });
    const byCustomer = Array.from(customerMap.values()).map(item => ({ companyName: item.companyName, ...ratios(item) })).sort((a, b) => b.orderValueExTax - a.orderValueExTax);
    const techMap = new Map();
    calculatedQuotes.forEach(q => {
      const pId = q.selectedProcess || 11;
      if (!techMap.has(pId)) {
        techMap.set(pId, { companyName: processNames[pId] || "Others", quoteValueExTax: 0, quoteValueIncTax: 0, orderValueExTax: 0, orderValueIncTax: 0 });
      }
      const existing = techMap.get(pId);
      existing.quoteValueExTax += q.exTax;
      existing.quoteValueIncTax += q.incTax;
    });
    calculatedCheckouts.forEach(c => {
      const pId = c.selectedProcess || 11;
      if (!techMap.has(pId)) {
        techMap.set(pId, { companyName: processNames[pId] || "Others", quoteValueExTax: 0, quoteValueIncTax: 0, orderValueExTax: 0, orderValueIncTax: 0 });
      }
      const existing = techMap.get(pId);
      existing.orderValueExTax += c.exTax;
      existing.orderValueIncTax += c.incTax;
    });
    const byTechnology = Array.from(techMap.values()).map(item => ({ companyName: item.companyName, ...ratios(item) })).sort((a, b) => b.orderValueExTax - a.orderValueExTax);
    let totalQuotesExTax = 0, totalQuotesIncTax = 0, totalOrdersExTax = 0, totalOrdersIncTax = 0;
    calculatedQuotes.forEach(q => { totalQuotesExTax += q.exTax; totalQuotesIncTax += q.incTax; });
    calculatedCheckouts.forEach(c => { totalOrdersExTax += c.exTax; totalOrdersIncTax += c.incTax; });
    const summary = ratios({ quoteValueExTax: totalQuotesExTax, quoteValueIncTax: totalQuotesIncTax, orderValueExTax: totalOrdersExTax, orderValueIncTax: totalOrdersIncTax });
    return { byCustomer, byTechnology, summary };
}
const pct = (cur, prev) => (prev > 0 ? ((cur - prev) / prev) * 100 : cur > 0 ? 100 : 0);
const cur = conversion(input.quotes, input.checkouts);
const prev = conversion(input.prevQuotes, input.prevCheckouts);
const conversionOut = { ...cur, pctChange: {
  quoteToOrderRatioExTax: pct(cur.summary.quoteToOrderRatioExTax, prev.summary.quoteToOrderRatioExTax),
  quoteToOrderRatioIncTax: pct(cur.summary.quoteToOrderRatioIncTax, prev.summary.quoteToOrderRatioIncTax),
  conversionRateExTax: pct(cur.summary.conversionRateExTax, prev.summary.conversionRateExTax),
  conversionRateIncTax: pct(cur.summary.conversionRateIncTax, prev.summary.conversionRateIncTax) } };

// ---- Supply Chain getYtdSpendData (the JavaScript part) and the page's customer mapping ----
function purchase(pos) {
  const bySupplier = new Map(), byQuote = new Map(), byTech = new Map(), trend = new Map();
  pos.forEach(r => {
    const sid = String(r.supplierId);
    const s = bySupplier.get(sid) || { companyName: r.companyName, totalSpend: 0, orderCount: 0 };
    s.totalSpend += r.totalAmount; s.orderCount += 1; bySupplier.set(sid, s);
    const qid = r.quotationId ? String(r.quotationId) : "";
    const q = byQuote.get(qid) || { _id: r.quotationId, totalSpend: 0, orderCount: 0 };
    q.totalSpend += r.totalAmount; q.orderCount += 1; byQuote.set(qid, q);
    const t = byTech.get(r.selectedProcess) || { _id: r.selectedProcess, totalSpend: 0, orderCount: 0 };
    t.totalSpend += r.totalAmount; t.orderCount += 1; byTech.set(r.selectedProcess, t);
    const m = String(r.createdAt).slice(0, 7);
    const mm = trend.get(m) || { period: m, totalSpend: 0, orderCount: 0 };
    mm.totalSpend += r.totalAmount; mm.orderCount += 1; trend.set(m, mm);
  });
  const spendsBySupplier = Array.from(bySupplier.values()).sort((a, b) => b.totalSpend - a.totalSpend);
  const spendsByTechnology = Array.from(byTech.values()).map(t => ({ companyName: processNames[t._id] || "Unknown Technology", totalSpend: t.totalSpend, orderCount: t.orderCount })).sort((a, b) => b.totalSpend - a.totalSpend);
  const quotesMapping = new Map(Object.entries(input.quoteCustomers));
  const customerMap = new Map();
  Array.from(byQuote.values()).forEach(q => {
    const quoteIdStr = q._id ? q._id.toString() : "";
    const customerInfo = quotesMapping.get(quoteIdStr) || { companyName: "Individual Customer" };
    const cName = customerInfo.companyName;
    if (!customerMap.has(cName)) customerMap.set(cName, { companyName: cName, totalSpend: 0, orderCount: 0 });
    const existing = customerMap.get(cName);
    existing.totalSpend += q.totalSpend;
    existing.orderCount += q.orderCount;
  });
  const spendsByCustomer = Array.from(customerMap.values()).sort((a, b) => b.totalSpend - a.totalSpend);
  let totalSpend = 0, totalOrders = 0;
  spendsBySupplier.forEach(s => { totalSpend += s.totalSpend; totalOrders += s.orderCount; });
  return { spendsBySupplier, spendsByCustomer, spendsByTechnology,
    spendTrend: Array.from(trend.values()).sort((a, b) => (a.period < b.period ? -1 : 1)),
    summary: { totalSpend, orderCount: totalOrders, avgOrderValue: totalOrders > 0 ? totalSpend / totalOrders : 0, activeSuppliers: spendsBySupplier.length } };
}

// ---- timing: getProcessTimingData (quotes, invoices) and getBillTimingData (bills) ----
const avg = (xs) => (xs.length ? xs.reduce((a, b) => a + b, 0) / xs.length : 0);
const days = (end, start) => Math.max(0, new Date(end).getTime() - new Date(start).getTime()) / 86400000;
const timing = {
  avgQuoteSentDays: avg(input.quotesTiming.map(q => days(q.quotationSentDate, q.quoteCreatedAt))),
  avgInvoicePaidDays: avg(input.invoicesTiming.map(i => days(i.paymentDate, i.sentDate ?? i.createdAt))),
  avgBillPaidDays: avg(input.billsTiming.map(b => days(b.remittanceDate, b.createdAt)))
};

console.log(JSON.stringify({ conversion: conversionOut, purchase: purchase(input.pos), timing }));
