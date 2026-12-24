// The MES Time Tracking report's By Resource figures, copied from the MES server (replit-development 396135b,
// server/modules/preci/routes/reports.ts):
//  - buildJoFinalScaler: the sums and resolveLog verbatim; TypeScript types removed, and the job finals are passed in
//    instead of being read with Project.find
//  - /time-tracking: the byResource lines of the logs loop and finalizeBucket verbatim (the operator, activity and shift
//    tables are left out because they do not feed By Resource)
// Reads {logs, finals: [[projectId, finalProducedQty, finalRejectedQty]]} from a JSON file and prints byResource.
const input = JSON.parse(require("fs").readFileSync(process.argv[2], "utf8"));
const logs = input.logs;

const finals = new Map();
for (const [projectId, finalProducedQty, finalRejectedQty] of input.finals) {
  finals.set(projectId, {
    fp: Number(finalProducedQty || 0),
    fr: Number(finalRejectedQty || 0),
  });
}
const sums = new Map();
for (const l of logs) {
  const pid = l.projectId || "";
  if (!pid) continue;
  const cur = sums.get(pid) || { p: 0, r: 0, h: 0 };
  cur.p += Number(l.qtyProduced || 0);
  cur.r += Number(l.qtyRejected || 0);
  cur.h += Number(l.totalHours || 0);
  sums.set(pid, cur);
}
const joScaler = {
  resolveLog(log) {
    const pid = log.projectId || "";
    const final = finals.get(pid);
    const lp = Number(log.qtyProduced || 0);
    const lr = Number(log.qtyRejected || 0);
    if (!final) return { produced: lp, rejected: lr, scaled: false };
    const sum = sums.get(pid);
    if (sum && sum.p > 0) {
      const share = lp / sum.p;
      return { produced: final.fp * share, rejected: final.fr * share, scaled: true };
    }
    if (sum && sum.h > 0) {
      const share = Number(log.totalHours || 0) / sum.h;
      return { produced: final.fp * share, rejected: final.fr * share, scaled: true };
    }
    return { produced: lp, rejected: lr, scaled: false };
  },
};

const mkBucket = () => ({ hours: 0, count: 0, produced: 0, rejected: 0, fpyPct: null, scrapPct: null, qtyAwareCount: 0, qtyDataQuality: "none" });
const byResource = {};
logs.forEach((log) => {
  const hours = log.totalHours || 0;
  const mc = log.machineCode || "No Resource";
  const resolved = joScaler.resolveLog(log);
  const hasQty = log.qtyProduced != null || resolved.scaled;
  const prod = hasQty ? resolved.produced : 0;
  const rej = hasQty ? resolved.rejected : 0;
  if (!byResource[mc]) byResource[mc] = mkBucket();
  byResource[mc].hours += hours;
  byResource[mc].count++;
  byResource[mc].produced += prod;
  byResource[mc].rejected += rej;
  if (hasQty) byResource[mc].qtyAwareCount++;
});
const finalizeBucket = (v) => {
  if (v.produced > 0) {
    v.fpyPct = Math.round(((v.produced - v.rejected) / v.produced) * 10000) / 100;
    v.scrapPct = Math.round((v.rejected / v.produced) * 10000) / 100;
  }
  if (v.count === 0) v.qtyDataQuality = "none";
  else if (v.qtyAwareCount === v.count) v.qtyDataQuality = "complete";
  else if (v.qtyAwareCount > 0) v.qtyDataQuality = "partial";
  else v.qtyDataQuality = "legacy";
};
Object.values(byResource).forEach(finalizeBucket);
console.log(JSON.stringify(byResource));
