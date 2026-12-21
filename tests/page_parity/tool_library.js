// The Tool Library page's rules, copied from the MES client (replit-development 4708e24, client/src/pages/tool-library-page.tsx):
// the stock buckets and totalOwned, the status filter (matchesStatus; the page's statusFilter is a parameter here) and the
// On Machine / In Spare decision (the slot map and the slot ternary). Reads {defs, assemblies, slots, machines, status}.
const input = JSON.parse(require("fs").readFileSync(process.argv[2], "utf8"));
const status = input.status;
const machines = input.machines, slots = input.slots;
const machineById = Object.fromEntries(machines.map((m) => [m._id, m]));
const BUCKETS = [
  { key: "qtyOnHand", label: "Available", text: "text-green-700", chip: "bg-green-100 text-green-800 border-green-200" },
  { key: "qtyInUse", label: "In Use", text: "text-blue-700", chip: "bg-blue-100 text-blue-800 border-blue-200" },
  { key: "qtyAtRegrind", label: "At Regrind", text: "text-orange-700", chip: "bg-orange-100 text-orange-800 border-orange-200" },
  { key: "qtyAtRepair", label: "At Repair", text: "text-amber-700", chip: "bg-amber-100 text-amber-800 border-amber-200" },
  { key: "qtyScrapped", label: "Scrapped", text: "text-red-700", chip: "bg-red-100 text-red-800 border-red-200" },
];

const totalOwned = (d) => BUCKETS.reduce((sum, b) => sum + (d[b.key] || 0), 0);

const matchesStatus = (d) => {
    switch (status) {
      case "IN_USE": return (d.qtyInUse || 0) > 0;
      case "AT_REGRIND": return (d.qtyAtRegrind || 0) > 0;
      case "AT_REPAIR": return (d.qtyAtRepair || 0) > 0;
      case "SCRAPPED": return (d.qtyScrapped || 0) > 0;
      case "LOW_STOCK": return (d.qtyOnHand || 0) <= (d.reorderLevel || 5);
      default: return true;
    }
};

// slot map (verbatim logic)
const slotByAssemblyId = {};
for (const s of slots) {
  const aid = typeof s.toolAssemblyId === "object" ? s.toolAssemblyId?._id : s.toolAssemblyId;
  if (aid) slotByAssemblyId[aid] = s;
}

const defs = input.defs.map((d) => ({ id: d._id, total: totalOwned(d), matches: matchesStatus(d), low: (d.qtyOnHand || 0) <= (d.reorderLevel || 5) }));
const assemblies = input.assemblies.map((a) => {
  const slot = slotByAssemblyId[a._id];
  const machine = slot ? machineById[typeof slot.machineId === "object" ? slot.machineId?._id : slot.machineId] : null;
  return slot
    ? { id: a._id, where: "On Machine", machine: machine ? machine.name : null, slot: slot.slotNumber }
    : { id: a._id, where: "In Spare", crib: a.cribLocation || null };
});
console.log(JSON.stringify({ defs, assemblies }));
