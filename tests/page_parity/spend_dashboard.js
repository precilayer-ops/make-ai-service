// The ERP Spend Dashboard's rules, copied from the ERP (prod-pipl-deploy): backend f12ed9d8, frontend 19faa4e6.
//  - utils/utilsFunction.js: calculateTaxAmount, calculateTotalTaxByTaxIndex, calculateQuoteTotalByShipMethodByPercentageValue
//    (verbatim; only console.log lines removed)
//  - controllers/admin/index.js getYtdSpendData: spend by customer, monthly trend, summary and the previous period change (lines verbatim)
//  - controllers/admin/salesOrderExpenseController.js getGpAnalysisData: the expense split per order (lines verbatim)
//  - src/Admin/SpendDashboard/SpendDashboard.jsx: calculatePoAmount and the gross profit row maths (lines verbatim), and
//    src/utils/helper.js calculateTotalAmountFromParts
// Reads {checkouts, prevCheckouts, expenses, pos, taxMode, period}; checkouts are the joined rows the backend aggregates
// (userId, companyInfo, quoteId unwound). Run with TZ=UTC.
const input = JSON.parse(require("fs").readFileSync(process.argv[2], "utf8"));
const period = input.period || "monthly";
const CHECKOUTS = input.checkouts;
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


const calculateTotalAmountFromParts = (
  partsData = [],
  taxes = []
) => {
  if (!Array.isArray(partsData) || partsData.length === 0) {
    return 0;
  }

  const taxCount = Array.isArray(taxes) ? taxes.length : 0;

  const total = partsData.reduce((grandTotal, part) => {
    const price = Number(part?.price) || 0;
    const qty = Number(part?.qty) || 0;

    const baseAmount = price * qty;

    if (taxCount === 0) {
      return grandTotal + baseAmount;
    }

    const taxAmount = Array.from({ length: taxCount }).reduce(
      (sum, _, taxIndex) => {
        const taxValue = Number(part?.[`tax${taxIndex + 1}`]) || 0;
        return sum + (baseAmount * taxValue) / 100;
      },
      0
    );

    return grandTotal + baseAmount + taxAmount;
  }, 0);

  return total;
};

const totalsFor = (item) => {
  const taxes = [
    { label: item?.companyInfo?.taxesLabel, tax: Number(item?.companyInfo?.taxes) || 0 },
    { label: item?.companyInfo?.taxes2Label, tax: Number(item?.companyInfo?.taxes2) || 0 },
  ].filter((t) => t.tax > 0);
  const selectedShipMethod = item?.quoteSelectedShipMethod;
  const totalWithTax = Number(calculateQuoteTotalByShipMethodByPercentageValue(item.quoteId, selectedShipMethod, taxes, item.orderCertificationsCost, item.shippingCharge)) || 0;
  const totalWithoutTax = Number(calculateQuoteTotalByShipMethodByPercentageValue(item.quoteId, selectedShipMethod, [], item.orderCertificationsCost, item.shippingCharge)) || 0;
  return { totalWithTax, totalWithoutTax };
};
const calculatedCheckouts = CHECKOUTS.map((item) => {
  const { totalWithTax, totalWithoutTax } = totalsFor(item);
  return {
    companyId: item?.companyInfo?._id || null,
    companyName: item?.companyInfo?.companyName || "Individual Customer",
    country: item?.billingAddress?.country || item?.companyInfo?.zohoBillingAddress?.country || "Unknown",
    state: item?.billingAddress?.state || item?.companyInfo?.zohoBillingAddress?.state || "Unknown",
    createdAt: item.createdAt,
    exTaxSpend: totalWithoutTax,
    incTaxSpend: totalWithTax,
  };
});
// 1. Spends by Customer
    const customerMap = new Map();
    calculatedCheckouts.forEach(item => {
      const cId = item.companyId ? item.companyId.toString() : "individual";
      if (!customerMap.has(cId)) {
        customerMap.set(cId, {
          _id: item.companyId,
          companyName: item.companyName,
          country: item.country,
          state: item.state,
          totalExTax: 0,
          totalIncTax: 0,
          orderCount: 0
        });
      }
      const existing = customerMap.get(cId);
      existing.totalExTax += item.exTaxSpend;
      existing.totalIncTax += item.incTaxSpend;
      existing.orderCount += 1;
    });
    const spendsByCustomer = Array.from(customerMap.values()).sort((a, b) => b.totalExTax - a.totalExTax);

    // 2. Spend Trend
    const getPeriodKey = (date, period) => {
      const d = new Date(date);
      const year = d.getFullYear();
      if (period === 'yearly') {
        return `${year}`;
      }
      const month = String(d.getMonth() + 1).padStart(2, '0');
      if (period === 'quarterly') {
        const q = Math.floor(d.getMonth() / 3) + 1;
        return `${year}-Q${q}`;
      }
      return `${year}-${month}`; // monthly
    };

    const trendMap = new Map();
    calculatedCheckouts.forEach(item => {
      const key = getPeriodKey(item.createdAt, period);
      if (!trendMap.has(key)) {
        trendMap.set(key, {
          period: key,
          totalSpend: 0,
          totalSpendIncTax: 0,
          orderCount: 0
        });
      }
      const existing = trendMap.get(key);
      existing.totalSpend += item.exTaxSpend;
      existing.totalSpendIncTax += item.incTaxSpend;
      existing.orderCount += 1;
    });
    const spendTrend = Array.from(trendMap.values()).sort((a, b) => a.period.localeCompare(b.period));

    // 3. Summary
    let totalSpendExTax = 0;
    let totalSpendIncTax = 0;
    let totalOrders = 0;
    spendsByCustomer.forEach(c => {
      totalSpendExTax += c.totalExTax;
      totalSpendIncTax += c.totalIncTax;
      totalOrders += c.orderCount;
    });

    const activeCustomers = spendsByCustomer.filter(c => c._id).length;
let percentageChange = 0, percentageChangeIncTax = 0;
let prevTotalSpendExTax = 0, prevTotalSpendIncTax = 0;
(input.prevCheckouts || []).forEach((item) => { const t = totalsFor(item); prevTotalSpendExTax += t.totalWithoutTax; prevTotalSpendIncTax += t.totalWithTax; });
      if (prevTotalSpendExTax > 0) {
        percentageChange = ((totalSpendExTax - prevTotalSpendExTax) / prevTotalSpendExTax) * 100;
      } else if (totalSpendExTax > 0) {
        percentageChange = 100;
      }

      if (prevTotalSpendIncTax > 0) {
        percentageChangeIncTax = ((totalSpendIncTax - prevTotalSpendIncTax) / prevTotalSpendIncTax) * 100;
      } else if (totalSpendIncTax > 0) {
        percentageChangeIncTax = 100;
      }

// ---- gross profit analysis (expenses per order, then the page's row maths) ----
const expensesBySoId = new Map();
input.expenses.forEach(exp => {
  const k = exp.salesOrderId.toString();
  if (!expensesBySoId.has(k)) expensesBySoId.set(k, []);
  expensesBySoId.get(k).push(exp);
});
const gpCustomers = new Map();
CHECKOUTS.forEach(item => {
  const { totalWithTax: soValueIncTax, totalWithoutTax: soValueExTax } = totalsFor(item);
  const key = item?.companyInfo?._id ? item.companyInfo._id.toString() : "individual";
  if (!gpCustomers.has(key)) gpCustomers.set(key, { companyName: item?.companyInfo?.companyName || "Individual Customer", soValueExTax: 0, soValueIncTax: 0, extProcessExTax: 0, extProcessIncTax: 0, logisticsExTax: 0, logisticsIncTax: 0, orderCount: 0, salesOrderIds: [], extProcessItems: [], logisticsItems: [] });
  const cust = gpCustomers.get(key);
  const soIdStr = item._id.toString();
  const soItemsRef = item?.orderRefId || item?.purchaseOrderNumber || "-";
      const orderExpenses = expensesBySoId.get(soIdStr) || [];

      let orderExtProcessExTax = 0;
      let orderExtProcessIncTax = 0;
      let orderLogisticsExTax = 0;
      let orderLogisticsIncTax = 0;

      orderExpenses.forEach(exp => {
        const amt = Number(exp.amount) || 0;
        const amtTax = Number(exp.amountWithTax) || amt;

        if (exp.expenseCategory === "EXTERNAL_PROCESS") {
          orderExtProcessExTax += amt;
          orderExtProcessIncTax += amtTax;
          cust.extProcessItems.push({
            soId: soIdStr,
            soRefId: soItemsRef,
            type: exp.expenseType,
            refNumber: exp.refNumber,
            date: exp.date,
            amount: amt,
            amountWithTax: amtTax
          });
        } else if (exp.expenseCategory === "LOGISTICS") {
          orderLogisticsExTax += amt;
          orderLogisticsIncTax += amtTax;
          cust.logisticsItems.push({
            soId: soIdStr,
            soRefId: soItemsRef,
            type: exp.expenseType,
            refNumber: exp.refNumber,
            date: exp.date,
            amount: amt,
            amountWithTax: amtTax
          });
        }
      });

      cust.soValueExTax += soValueExTax;
      cust.soValueIncTax += soValueIncTax;
      cust.extProcessExTax += orderExtProcessExTax;
      cust.extProcessIncTax += orderExtProcessIncTax;
      cust.logisticsExTax += orderLogisticsExTax;
      cust.logisticsIncTax += orderLogisticsIncTax;
  cust.orderCount += 1;
  cust.salesOrderIds.push(item._id);
});
const taxMode = input.taxMode;
const posBySalesOrderId = new Map();
(input.pos || []).forEach(po => {
  const soId = (po.salesOrderId || "").toString();
  if (soId) { if (!posBySalesOrderId.has(soId)) posBySalesOrderId.set(soId, []); posBySalesOrderId.get(soId).push(po); }
});
    const calculatePoAmount = (po, mode) => {
      const selectedParts = (po?.supplierRfqOfferId?.partsData || []).filter(
        (part) => part?.isPartSelected !== false && !part?.isDeleted
      );
      let baseAmount = Number(po?.totalAmount) || 0;
      if (selectedParts.length > 0) {
        const partsBaseTotal = calculateTotalAmountFromParts(selectedParts, []);
        const adj = Number(po?.adjustmentValue) || 0;
        const calculatedBase = partsBaseTotal + adj;
        if (calculatedBase > 0 && calculatedBase <= baseAmount) {
          baseAmount = calculatedBase;
        }
      }
      return mode === "exTax" ? baseAmount : (Number(po?.totalAmount) || 0);
    };
const gpRows = Array.from(gpCustomers.values()).sort((a, b) => b.soValueExTax - a.soValueExTax).map((item) => {
  const customerLinkedPOs = (item.salesOrderIds || []).flatMap(soId => posBySalesOrderId.get((soId || "").toString()) || []);
      const poVal = customerLinkedPOs.reduce((sum, p) => sum + calculatePoAmount(p, taxMode), 0);

      const soVal = taxMode === "exTax" ? (item.soValueExTax || 0) : (item.soValueIncTax || 0);
      const epVal = taxMode === "exTax" ? (item.extProcessExTax || 0) : (item.extProcessIncTax || 0);
      const logVal = taxMode === "exTax" ? (item.logisticsExTax || 0) : (item.logisticsIncTax || 0);

      const totalCost = poVal + epVal + logVal;
      const gp = soVal - totalCost;
      const gpPct = soVal > 0 ? (gp / soVal) * 100 : 0;
  return { companyName: item.companyName, orderCount: item.orderCount, soValue: soVal, poValue: poVal, extProcessValue: epVal, logisticsValue: logVal, totalCost, gp, gpPct };
});
console.log(JSON.stringify({ spendsByCustomer, spendTrend: spendTrend, summary: { totalSpend: totalSpendExTax, totalSpendIncTax, orderCount: totalOrders, activeCustomers, percentageChange, percentageChangeIncTax }, gpRows }));
