// The MES Raw Materials page's header KPIs (Active Items, Ordered, Pending Inspection, In Stock, Partially Used, Quarantined,
// Past Items, Active Stock Value), copied from the MES server (replit-development 4708e24):
//  - isRmOnHold / isRmStockAvailable: shared/rmStockPolicy.ts (bodies verbatim; types removed)
//  - heldRmIds / withRmHold: server/modules/preci/services/rmStockHolds.ts (verbatim; types removed)
//  - the KPI loop: server/modules/preci/routes/rawMaterials.ts, buildRawMaterialsAux (lines verbatim; the filter-option sets are left out)
// Reads {lots: [...]} from a JSON file (each lot as the page reads it: _id, stockId, parentStockId, splitFromId, status,
// inspection.decision, quarantineHold, totalPrice) and prints the kpi object.
const fs = require("fs");
function isRmOnHold(item) {
  return item?.status === "On Hold" || item?.inspection?.decision === "On Hold" || item?.inheritedStockHold === true;
}
function isRmStockAvailable(item) {
  return item?.status === "In Stock" && !isRmOnHold(item) && !item?.quarantineHold;
}

function heldRmIds(lots) {
  const held = new Set(lots.filter(l => isRmOnHold(l) || l.quarantineHold).map(l => String(l._id)));
  const byStock = new Map(lots.map(l => [l.stockId, String(l._id)]));
  let changed = true;
  while (changed) {
    changed = false;
    for (const lot of lots) {
      const parent = lot.splitFromId ? String(lot.splitFromId) : byStock.get(lot.parentStockId);
      if (parent && held.has(parent) && !held.has(String(lot._id))) {
        held.add(String(lot._id)); changed = true;
      }
    }
  }
  return held;
}


function withRmHold(lot, held) {
  return held.has(String(lot._id)) && !isRmOnHold(lot) && !lot.quarantineHold
    ? { ...lot, inheritedStockHold: true } : lot;
}


const input = JSON.parse(fs.readFileSync(process.argv[2], "utf8"));
const lite = input.lots;
const held = heldRmIds(lite);
  const PAST = ["Fully Used", "Returned", "Rejected"];
  const kpi = {
    ordered: 0,
    pendingInsp: 0,
    inStock: 0,
    partial: 0,
    past: 0,
    quarantined: 0,
    totalValue: 0,
    total: 0,
  };
  for (const row of lite) {
    const i = withRmHold(row, held);
    if (i.status === "Ordered") kpi.ordered++;
    else if (i.status === "Pending Inspection") kpi.pendingInsp++;
    else if (isRmStockAvailable(i)) kpi.inStock++;
    else if (i.status === "Partially Used") kpi.partial++;
    if (PAST.includes(i.status)) kpi.past++;
    if (i.quarantineHold) kpi.quarantined++;
    if (isRmStockAvailable(i) || (i.status === "Returned" && !isRmOnHold(i) && !i.quarantineHold)) kpi.totalValue += i.totalPrice || 0;
    if (!PAST.includes(i.status)) kpi.total++;
  }
console.log(JSON.stringify(kpi));
