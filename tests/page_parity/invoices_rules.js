// The card rules of the admin Customer Invoices page, copied verbatim from the ERP backend
// (controllers/admin/index.js, fetchFilteredInvoices). Reads a JSON array of invoices and prints each card's count and total.
const allInvoices = JSON.parse(require("fs").readFileSync(process.argv[2], "utf8"));

    const localDraftInvoice = allInvoices.filter((item) => item.status == "draft");
    const localShipmentNotified = allInvoices.filter((item) => item?.isShippingEmailSent && !item.isSent);
    const localSentInvoice = allInvoices.filter((item) => item.isSent && item.status == "sent" && !item.isPaid);
    const localApprovedInvoices = allInvoices.filter((item) => item.status == "approved" && !item?.isShippingEmailSent);
    const paidInvoices = allInvoices.filter((item) => item.isPaid);

const total = (a) => Math.round(a.reduce((s, i) => s + (Number(i.invoiceTotalAmount) || 0), 0) * 100) / 100;
const card = (a) => ({ count: a.length, total_incl_tax: total(a) });
console.log(JSON.stringify({
  all: card(allInvoices), draft: card(localDraftInvoice), shipment_notified: card(localShipmentNotified),
  sent: card(localSentInvoice), approved: card(localApprovedInvoices), paid: card(paidInvoices),
}));
