// The admin Quotations page's quotation totals, copied from the ERP frontend (dev 39700d07):
//  - src/utils/helper.js: calculateTaxAmount, calculateTotalTaxByTaxIndex, calculateQuoteTotalByShipMethodByPercentageValue (verbatim)
//  - src/Admin/Orders/Quotes.js lines 1502-1506: each row's taxes list (verbatim). Each option cell shows
//    `item?.priceN ? total(item, N, taxes) : 0`; the Organization Currency column shows it before conversion to the customer's currency.
// Reads quotation rows (userId populated with companySiteId, as the page receives them) and prints, per _id, the RAPID,
// STANDARD and ECONOMY totals in the organization currency.
const quotes = JSON.parse(require("fs").readFileSync(process.argv[2], "utf8"));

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

  const partsTax = quote?.partsData?.reduce((acc, item) => {
    const price = Number(item?.[`price${priceIndex}`]) || 0;
    const tax = Number(item?.[`tax${taxIndex}`]) || 0;
    const qty = Number(item?.Qty) || 0;

    return acc + calculateTaxAmount(price, tax) * qty;
  }, 0) || 0;

  const certificationBase =
    orderCertificationsCost ??
    quote?.orderCertificationsCost ??
    0;

  const certificationTax = calculateTaxAmount(
    certificationBase,
    Number(quote?.[`certificationTax${taxIndex}`]) || 0
  );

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
  const n = (v) => Number(v) || 0;

  const priceIndex = selectedShipMethod;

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
  const totalTax = (Array.isArray(taxes) ? taxes : []).reduce((acc, _, index) => {
    const taxIndex = index + 1;

    const taxAmount = calculateTotalTaxByTaxIndex(
      quote,
      priceIndex,
      taxIndex,
      certification,
      shipping
    );

    return acc + taxAmount;
  }, 0);

  return (
    n(price) +
    n(shipping) +
    n(certification) +
    n(totalTax)
  );
};

const out = {};
quotes.forEach((item) => {
                        const companyData = item?.userId?.companySiteId;
                        const taxes = [{ label: companyData?.taxesLabel, tax: companyData?.taxes || 0 }]
                        if (companyData?.taxes2Label && companyData?.taxes2) {
                          taxes.push({ label: companyData?.taxes2Label, tax: companyData?.taxes2 || 0 });
                        };
  out[item._id] = [1, 2, 3].map((n) => (item?.[`price${n}`] ? calculateQuoteTotalByShipMethodByPercentageValue(item, n, taxes) : 0));
});
console.log(JSON.stringify(out));
