// The MES Reports page's GP Analysis by Account tab, from the MES code itself (replit-development 396135b). Each piece is
// copied as it stands, with only its TypeScript types blanked out and "export " dropped:
//  - shared/rmCost.ts (whole file); isRmOnHold from shared/rmStockPolicy.ts
//  - server/modules/preci/services/rmStockHolds.ts heldRmIds, withRmHold, rmJobDisplay
//  - server/modules/preci/services/rmLots.ts buildRmLotsByJob, resolveJobRmCostFull
//  - server/modules/preci/routes/reports.ts: the filter helpers, buildCustomerByProjectCode and the GET /project-cost handler body
//  - client/src/components/reports/GpByAccountTab.tsx: the grouping (its two useMemo bodies run once) and the cell figures
//  - client/src/pages/reports-page.tsx fmt (the money shown in the tab)
// The database reads are stand-ins that return the records the test read (the database query results):
// {query, projects, jobsInWin, logs, lots, codes, machines, operators}. Production dates (buildProductionStartMap) are
// not part of the tab, so that map is empty. Prints {projFilter, logWindow, rows, accounts, total}.
const fs = require("fs");
const INPUT = JSON.parse(fs.readFileSync(process.argv[2], "utf8"));
const leanOf = (rows) => ({ find: () => ({ lean: async () => rows }) });
const Project = leanOf(INPUT.projects);
const TimeLog = leanOf(INPUT.logs);
const RawMaterial = leanOf(INPUT.lots);
const ProjectCode = leanOf(INPUT.codes);
const Machine = leanOf(INPUT.machines);
const MasterData = leanOf(INPUT.operators);
async function loadRmHoldIds() { return heldRmIds(INPUT.lots); }
async function buildProductionStartMap() { return new Map(); }
async function buildJobsInProductionWindow() { return INPUT.jobsInWin === null ? null : new Set(INPUT.jobsInWin); }

// ── shared/rmCost.ts

// Shared raw-material cost resolver used by both the server (Project Cost /
// Cost of Quality reports) and the client (Job Order RM section, MCS PDF).
// A Job Order's RM figures are auto-derived from the linked raw-material
// stock lots unless the job is flagged `rmManualOverride`. The cost a job
// "consumed" is the value of material issued (withdrawn) to it; when nothing
// has been issued yet but a lot was linked at the ordering stage, the lot's
// total value is attributed (split evenly across all linked jobs).

// ── Note on data model ──────────────────────────────────────────────────────
// Withdrawals always persist `quantityWithdrawn` (never `weightWithdrawn`), so
// issued cost is resolved per unit; see `lotCostForJob`.

function num(v     )         {
  const n = Number(v);
  return Number.isFinite(n) ? n : 0;
}

// Total purchase value of a whole lot, used as the fallback attribution when
// a lot is linked to a job but nothing has been withdrawn yet.
function lotTotalValue(lot             )         {
  if (lot?.totalPrice != null && lot.totalPrice !== "") return num(lot.totalPrice);
  const mode = lot?.pricingMode;
  if (mode === "per_kg") return num(lot.ratePerKg) * num(lot.originalWeightKg ?? lot.weightKg);
  if (mode === "per_unit") return num(lot.ratePerUnit) * num(lot.quantity);
  return 0;
}

// Cost of the material this specific job consumed from a single lot.
// `issued` is true when the figure comes from actual withdrawals (vs. the
// order-stage linked fallback).
function lotCostForJob(lot             , jobId        )                                    {
  const withdrawals                 = Array.isArray(lot?.withdrawals) ? lot.withdrawals : [];
  const forJob = withdrawals.filter(
    (w) => w?.jobId === jobId || (Array.isArray(w?.jobIds) && w.jobIds .includes(jobId)),
  );
  if (forJob.length) {
    const mode = lot?.pricingMode;
    const total = lotTotalValue(lot);
    // The withdraw flow only ever persists `quantityWithdrawn`, so cost is
    // resolved by unit count: exact `ratePerUnit` for per-unit lots, the
    // (rarely present) `weightWithdrawn × ratePerKg` for per-kg lots, and a
    // quantity-fraction of the lot's total value for everything else
    // (per-kg without a captured weight, and lumpsum). The denominator is the
    // lot's original unit count, falling back to the sum of all withdrawals.
    let lotQty = num(lot.quantity);
    if (lotQty <= 0) {
      lotQty = withdrawals.reduce((s, w) => s + num(w?.quantityWithdrawn), 0);
    }
    let cost = 0;
    for (const w of forJob) {
      const qw = num(w.quantityWithdrawn);
      if (mode === "per_unit" && num(lot.ratePerUnit) > 0) {
        cost += qw * num(lot.ratePerUnit);
      } else if (mode === "per_kg" && num(w.weightWithdrawn) > 0) {
        cost += num(w.weightWithdrawn) * num(lot.ratePerKg);
      } else if (lotQty > 0) {
        cost += total * (qw / lotQty);
      } else {
        // No way to prorate (no qty captured anywhere): a full withdrawal
        // consumes the whole lot value; otherwise nothing can be attributed.
        cost += w.isFullWithdrawal ? total : 0;
      }
    }
    return { cost, issued: true };
  }
  // Fallback: linked at ordering stage, not yet withdrawn → attribute the
  // lot's value split evenly across every job it is linked to.
  const linked           = Array.isArray(lot?.linkedJobIds) ? lot.linkedJobIds : [];
  if (linked.includes(jobId)) {
    const n = linked.length || 1;
    return { cost: lotTotalValue(lot) / n, issued: false };
  }
  return { cost: 0, issued: false };
}

// Decide, per the **issued-first** rule, which lots actually contribute to a
// job's RM cost (and should be displayed for it):
//   • If ANY lot was issued (withdrawn) to the job, only the issued lots count.
//   • Otherwise the order-stage *linked* lots are used (value split across the
//     jobs they are linked to).
// This prevents a mixed job (some material issued + other lots merely linked)
// from double-counting the linked fallback on top of the issued cost. Lots with
// no relationship to the job are excluded.
function effectiveLotsForJob(
  lots                 ,
  jobId        ,
)                                                {
  const all = (lots || []).map((lot) => ({ lot, ...lotCostForJob(lot, jobId) }));
  const issued = all.filter((r) => r.issued);
  if (issued.length) return issued;
  return all.filter(
    (r) => Array.isArray(r.lot?.linkedJobIds) && r.lot.linkedJobIds.includes(jobId),
  );
}

// Aggregate RM cost for a job across the lots that effectively apply to it.
function jobRmCostFromLots(
  lots                 ,
  jobId        ,
)                                                      {
  let cost = 0;
  let anyIssued = false;
  let lotCount = 0;
  for (const r of effectiveLotsForJob(lots, jobId)) {
    cost += r.cost;
    lotCount++;
    if (r.issued) anyIssued = true;
  }
  return { cost, issued: anyIssued, lotCount };
}

// ── shared/rmStockPolicy.ts

function isRmOnHold(item     )          {
  return item?.status === "On Hold" || item?.inspection?.decision === "On Hold" || item?.inheritedStockHold === true;
}

// ── rmStockHolds.ts

function heldRmIds(lots       )              {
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

function withRmHold(lot     , held             )      {
  return held.has(String(lot._id)) && !isRmOnHold(lot) && !lot.quarantineHold
    ? { ...lot, inheritedStockHold: true } : lot;
}

function rmJobDisplay(lot     , held             )      {
  const display = withRmHold(lot, held);
  // Preserve already-issued/returned/rejected lifecycle labels; expose hold as
  // a separate warning instead of implying those quantities are remaining stock.
  const unavailable = isRmOnHold(display) || display.quarantineHold;
  return { ...display, stockHold: unavailable,
    status: unavailable && !["Fully Used", "Returned", "Rejected"].includes(display.status) ? "On Hold" : display.status };
}

// ── rmLots.ts

async function buildRmLotsByJob(jobIds          )                                 {
  const byJob                        = {};
  if (!jobIds.length) return byJob;
  const lots = await RawMaterial.find(
    { $or: [{ linkedJobIds: { $in: jobIds } }, { "withdrawals.jobId": { $in: jobIds } }, { "withdrawals.jobIds": { $in: jobIds } }] },
    "stockId status inspection.decision quarantineHold parentStockId splitFromId pricingMode ratePerUnit ratePerKg totalPrice originalWeightKg weightKg quantity linkedJobIds withdrawals",
  ).lean();
  const held = await loadRmHoldIds();
  for (const row of lots         ) {
    const lot = rmJobDisplay(row, held);
    const jobs = new Set        ();
    (lot.linkedJobIds || []).forEach((j        ) => j && jobs.add(j));
    (lot.withdrawals || []).forEach((w     ) => {
      if (w?.jobId) jobs.add(w.jobId);
      (w?.jobIds || []).forEach((j        ) => j && jobs.add(j));
    });
    for (const j of Array.from(jobs)) {
      if (!byJob[j]) byJob[j] = [];
      byJob[j].push(lot);
    }
  }
  return byJob;
}

function resolveJobRmCostFull(p     , qty        , rmLotsByJob                       )         {
  if (p?.rmManualOverride === true) return (p.rmCost || 0) * qty;
  return jobRmCostFromLots(rmLotsByJob[p.projectId] || [], p.projectId).cost;
}

// ── reports.ts

function parseStandardFilters(req                 )                  {
  const q = req.query       ;
  let statusList                  = null;
  if (q.statuses) {
    const arr = Array.isArray(q.statuses) ? q.statuses : String(q.statuses).split(",");
    const cleaned = arr.map((s     ) => String(s).trim()).filter(Boolean);
    if (cleaned.length > 0) statusList = cleaned;
  }
  const toDateStart = (v     ) => v ? new Date(String(v)) : null;
  const toDateEnd = (v     ) => v ? new Date(String(v) + "T23:59:59.999Z") : null;
  return {
    statusList,
    projStart: toDateStart(q.projStartDate),
    projEnd: toDateEnd(q.projEndDate),
    prodStart: toDateStart(q.prodStartDate),
    prodEnd: toDateEnd(q.prodEndDate),
    projectCode: q.projectCode ? String(q.projectCode) : null,
  };
}

function buildProjectFilter(f                 , baseFilter      = {})      {
  const filter      = { ...baseFilter };
  if (f.statusList) {
    // intersect with any pre-existing status filter; if disjoint, force empty result
    if (filter.status?.$in) {
      const existing           = filter.status.$in;
      const intersected = existing.filter(s => f.statusList .includes(s));
      filter.status = { $in: intersected };
    } else {
      filter.status = { $in: f.statusList };
    }
  }
  if (f.projStart || f.projEnd) {
    filter.startDate = {};
    if (f.projStart) filter.startDate.$gte = f.projStart;
    if (f.projEnd) filter.startDate.$lte = f.projEnd;
  }
  if (f.projectCode) {
    const escaped = f.projectCode.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
    filter.projectId = { $regex: `^${escaped}-` };
  }
  return filter;
}

function buildLogWindow(f                 )                                           {
  const starts = [f.projStart, f.prodStart].filter((d)            => !!d);
  const ends = [f.projEnd, f.prodEnd].filter((d)            => !!d);
  const gte = starts.length ? new Date(Math.max(...starts.map(d => d.getTime()))) : null;
  const lte = ends.length ? new Date(Math.min(...ends.map(d => d.getTime()))) : null;
  if (!gte && !lte) return undefined;
  const w                               = {};
  if (gte) w.$gte = gte;
  if (lte) w.$lte = lte;
  return w;
}

function filterByLogsInWindow                  (
  projects     ,
  _startMap                   ,
  jobsInWin                    ,
  prodStart             ,
  prodEnd             ,
)      {
  if (!prodStart && !prodEnd) return projects;
  if (!jobsInWin) return projects;
  return projects.filter((p) => {
    const pid = "projectId" in p ? p.projectId : undefined;
    if (typeof pid !== "string" || !pid) return false;
    return jobsInWin.has(pid);
  });
}

function classifyQtyQuality(
  logs                                   ,
)                                             {
  if (!logs.length) return "none";
  let captured = 0;
  for (const l of logs) if (l.qtyProduced != null) captured++;
  if (captured === logs.length) return "complete";
  if (captured > 0) return "partial";
  return "legacy";
}

async function buildCustomerByProjectCode(jobIds          )                               {
  const codes = Array.from(new Set(jobIds.map((id) => String(id).split("-")[0]).filter(Boolean)));
  const out = new Map                ();
  if (codes.length === 0) return out;
  const docs = await ProjectCode.find({ code: { $in: codes } }, "code customer notes").lean();
  for (const d of docs         ) {
    const fromNotes = /^Customer:[ \t]*(.+)$/m.exec(d.notes || "")?.[1] || "";
    const name = String(d.customer || fromNotes).replace(/\s+/g, " ").trim();
    if (name) out.set(d.code, name);
  }
  return out;
}

// ── GpByAccountTab.tsx

const SELLING_PRICE_FACTOR = 0.7;
const emptyTotals = ()         => ({ jobs: 0, sales: 0, rmCost: 0, convCost: 0, qualityCost: 0, noTarget: 0 });
function accountFromProjectCode(code        )         {
  const m = /^\d*(.+)$/.exec(code || "");
  return (m?.[1] || code || "Unknown").toUpperCase();
}
function addJob(t        , p     ) {
  const rm = Number(p.rmCost || 0);
  const conv = Number(p.totalCost || 0);
  if (p.isQualityCost) {
    t.jobs++;
    t.qualityCost += rm + conv;
  } else if (p.noTarget) {
    t.noTarget++;
  } else {
    t.jobs++;
    t.sales += Number(p.targetCost || 0) / SELLING_PRICE_FACTOR;
    t.rmCost += rm;
    t.convCost += conv;
  }
}
const totalCost = (t        ) => t.rmCost + t.convCost + t.qualityCost;
const grossProfit = (t        ) => t.sales - totalCost(t);
const gpPct = (t        ) => (t.sales > 0 ? (grossProfit(t) / t.sales) * 100 : null);
const pctText = (t        ) => { const v = gpPct(t); return v === null ? "—" : `${v.toFixed(1)}%`; };

// ── reports-page.tsx

function fmt(n        ) { return `₹${n.toLocaleString("en-IN", { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`; }

async function projectCost(req) {
  // ── reports.ts GET /project-cost, the handler body
    const filters = parseStandardFilters(req);
    const projFilter = buildProjectFilter(filters);
    const allProjects = await Project.find(
      projFilter,
      "_id projectId partNumber partName totalQty rmCost rmManualOverride externalProcCost additionalCosts.totalCost partTargetCost status startDate dueDate material grade repeatType repeatOf failureCategory triggeringNcrId finalProducedQty finalAcceptedQty finalRejectedQty finalQtyCapturedAt"
    ).lean();
    const allIds = allProjects.map((p     ) => p.projectId).filter(Boolean);
    const startMap = await buildProductionStartMap(allIds);
    const jobsInWin = await buildJobsInProductionWindow(allIds, filters);
    const projects = filterByLogsInWindow(allProjects, startMap, jobsInWin, filters.prodStart, filters.prodEnd);
    // Index by _id so we can resolve parent projectId for quality-cost rollup
    const projectByObjId = new Map             ();
    projects.forEach((p     ) => projectByObjId.set(String(p._id), p));
    const machines = await Machine.find({}, "code name hourlyRate").lean();
    const operators = await MasterData.find({ category: "operator" }, "label hourlyRate").lean();
    const machineRates                         = {};
    machines.forEach((m     ) => { machineRates[m.code] = m.hourlyRate || 0; });
    const opRates                         = {};
    operators.forEach((o     ) => { opRates[o.label] = o.hourlyRate || 0; });
    const projectIdStrings = projects.map((p     ) => p.projectId).filter(Boolean);
    // Task #136: linked-stock RM cost source for non-override jobs.
    const rmLotsByJob = await buildRmLotsByJob(projectIdStrings);
    const customerByCode = await buildCustomerByProjectCode(projectIdStrings);
    const logFilter      = { clockOutTime: { $exists: true }, projectId: { $in: projectIdStrings } };
    const projCostWin = buildLogWindow(filters);
    // Task #134: fetch ALL completed TimeLogs for the in-scope projects (NOT
    // window-clipped at the DB) so we can compute both window-clipped totals
    // (resource/crew cost, windowed produced qty) AND full-job totals
    // (denominator for the prorate share). Window clipping happens per-log
    // below via `inWin()`.
    const allLogsUnclipped = await TimeLog.find(
      logFilter,
      "projectId operatorName machineCode totalHours activityType laborRate machineRate clockInTime qtyProduced qtyAccepted qtyRejected"
    ).lean();
    const logsByJob                        = {};
    allLogsUnclipped.forEach((l     ) => {
      const key = l.projectId || "";
      if (!logsByJob[key]) logsByJob[key] = [];
      logsByJob[key].push(l);
    });
    // Task #134: proration is gated STRICTLY on the Production Date filter
    // (not Project Date). buildLogWindow above intersects both filters and is
    // used for resource/crew clipping; proration must only activate when the
    // user is asking "what happened inside this production window?". With
    // only a Project Date filter the prior full-job behavior is preserved.
    const hasProdWin = !!(filters.prodStart || filters.prodEnd);
    const prodWinStart = filters.prodStart ? filters.prodStart.getTime() : -Infinity;
    const prodWinEnd = filters.prodEnd ? filters.prodEnd.getTime() : Infinity;
    // `inWin` is the per-log clip used by every existing window-aware
    // aggregate on this handler. Keep it aligned with the intersection
    // window (projCostWin) so behavior under a project-date-only filter is
    // unchanged for resource/crew/yield maths.
    const winStart = projCostWin?.$gte ? new Date(projCostWin.$gte).getTime() : -Infinity;
    const winEnd = projCostWin?.$lte ? new Date(projCostWin.$lte).getTime() : Infinity;
    const hasAnyWin = !!projCostWin;
    const inWin = (d     ) => {
      if (!hasAnyWin) return true;
      if (!d) return false;
      const t = new Date(d).getTime();
      if (isNaN(t)) return false;
      return t >= winStart && t <= winEnd;
    };
    // Separate per-log clip used ONLY to compute windowProducedQty for the
    // proration share, so the share denominator/numerator is locked to the
    // production-date slice the user picked.
    const inProdWin = (d     ) => {
      if (!hasProdWin) return true;
      if (!d) return false;
      const t = new Date(d).getTime();
      if (isNaN(t)) return false;
      return t >= prodWinStart && t <= prodWinEnd;
    };
    const results = projects.map((p     ) => {
      const allJobLogs = logsByJob[p.projectId] || [];
      // `logs` preserves the prior contract: window-clipped logs feed all
      // existing aggregates (resource/crew, monthly buckets, etc.).
      const logs = hasAnyWin ? allJobLogs.filter((l     ) => inWin(l.clockInTime)) : allJobLogs;
      const qty = p.totalQty || 1;
      // Per-log qty fallback: only logs whose `qtyProduced` was actually
      // captured by the operator contribute to producedQty / acceptedQty;
      // legacy logs (qty undefined) are excluded from yield maths so we
      // don't pretend they produced zero.
      const qtyAwareLogs = logs.filter((l     ) => l.qtyProduced != null);
      const qtyDataQuality = classifyQtyQuality(logs);
      const totalLogCount = logs.length;
      const qtyAwareLogCount = qtyAwareLogs.length;
      // Task #122: JO-level final qty (captured at Production Complete) is
      // authoritative; running TimeLog sums are only a live estimate. Read
      // final first, fall back to summed logs.
      const hasFinalQty = p.finalProducedQty != null;
      const producedQty = hasFinalQty
        ? Number(p.finalProducedQty || 0)
        : qtyAwareLogs.reduce((s        , l     ) => s + Number(l.qtyProduced || 0), 0);
      const rejectedQty = hasFinalQty
        ? Number(p.finalRejectedQty || 0)
        : qtyAwareLogs.reduce((s        , l     ) => s + Number(l.qtyRejected || 0), 0);
      const acceptedQty = hasFinalQty
        ? Number(p.finalAcceptedQty ?? Math.max(0, Number(p.finalProducedQty || 0) - Number(p.finalRejectedQty || 0)))
        : qtyAwareLogs.reduce((s        , l     ) => s + Number(l.qtyAccepted ?? Math.max(0, Number(l.qtyProduced || 0) - Number(l.qtyRejected || 0))), 0);
      const fpyPct = producedQty > 0 ? Math.round(((producedQty - rejectedQty) / producedQty) * 10000) / 100 : null;
      const scrapRatePct = producedQty > 0 ? Math.round((rejectedQty / producedQty) * 10000) / 100 : null;
      // Task #134: Production-window proration.
      // When a Production Date window is active, Target / RM / Ext-Proc costs
      // are scaled by `windowProducedQty / fullProducedQty` so they are
      // comparable to the window-clipped resource + crew costs. Without a
      // window, share = 1 (no change). Legacy jobs with no captured qty
      // anywhere fall back to full values and are flagged via
      // `prorationFallback`.
      const fullQtyAwareLogs = allJobLogs.filter((l     ) => l.qtyProduced != null);
      const fullProducedQtyFromLogs = fullQtyAwareLogs.reduce(
        (s        , l     ) => s + Number(l.qtyProduced || 0), 0
      );
      const fullProducedQty = hasFinalQty
        ? Number(p.finalProducedQty || 0)
        : fullProducedQtyFromLogs;
      // For proration we lock the numerator to logs in the Production-Date
      // window (independent of any Project-Date intersection on `logs`).
      const prodWinQtyAwareLogs = hasProdWin
        ? allJobLogs.filter((l     ) => l.qtyProduced != null && inProdWin(l.clockInTime))
        : qtyAwareLogs;
      const windowProducedQty = prodWinQtyAwareLogs.reduce(
        (s        , l     ) => s + Number(l.qtyProduced || 0), 0
      );
      const windowAcceptedQty = prodWinQtyAwareLogs.reduce(
        (s        , l     ) => s + Number(
          l.qtyAccepted ?? Math.max(0, Number(l.qtyProduced || 0) - Number(l.qtyRejected || 0))
        ), 0
      );
      let share = 1;
      let prorationFallback = false;
      let prorationMethod                                                          = "none";
      // Hybrid proration denominator (Task #134 refinement):
      // Prefer the authoritative `finalProducedQty` (set at Production
      // Complete or by the historical backfill) over the rolled-up
      // qty-aware log sum. This stops backfilled jobs whose ONLY window
      // activity is an incidental non-production log from being credited
      // with full Target / RM / Ext-Proc just because no qty was ever
      // captured on their logs.
      const denomFinal = Number(p.finalProducedQty || 0);
      const denomQty = denomFinal > 0 ? denomFinal : fullProducedQtyFromLogs;
      // Hour-based fallback inputs (used only when there are NO qty-aware
      // logs inside the production window but the job still has known
      // total qty via finalProducedQty or out-of-window qty-logs).
      const fullHours = allJobLogs.reduce((s        , l     ) => s + Number(l.totalHours || 0), 0);
      const windowHours = hasProdWin
        ? allJobLogs.filter((l     ) => inProdWin(l.clockInTime))
            .reduce((s        , l     ) => s + Number(l.totalHours || 0), 0)
        : fullHours;
      if (hasProdWin) {
        if (prodWinQtyAwareLogs.length > 0 && denomQty > 0) {
          // Best path: operator captured per-piece qty inside the window.
          share = Math.min(1, windowProducedQty / denomQty);
          prorationMethod = "qty";
        } else if (fullHours > 0) {
          // No qty captured in window, but the job has logged hours. Use
          // window-hours / full-hours ratio as a proxy for share. This
          // collapses to 0 when the window holds no production activity
          // (e.g. legacy dispatched jobs whose only in-window log is an
          // incidental approval — windowHours = 0).
          share = Math.min(1, windowHours / fullHours);
          prorationMethod = "hours";
        } else if (allJobLogs.length === 0) {
          // Job has ZERO completed time-logs ever and was only pulled
          // into the window by an incidental in-progress clock-in (a
          // stub timer with no clockOut, no hours, no qty). It has no
          // actual production in this window — exclude it from window
          // totals instead of crediting full target cost. Distinct from
          // "hours" path because there is no hours-ratio to display.
          share = 0;
          prorationMethod = "zero-activity";
        } else {
          // Job has completed logs but neither qty nor hours captured
          // (degenerate). Keep full and flag so the user knows.
          share = 1;
          prorationFallback = true;
          prorationMethod = "fallback";
        }
      }
      const rmCostFull = resolveJobRmCostFull(p, qty, rmLotsByJob);
      let extProcCostFull = p.externalProcCost || 0;
      if (Array.isArray(p.additionalCosts) && p.additionalCosts.length > 0) {
        extProcCostFull = p.additionalCosts.reduce((sum        , c     ) => sum + (c.totalCost || 0), 0);
      }
      const rmCost = rmCostFull * share;
      const extProcCost = extProcCostFull * share;
      let resourceCost = 0;
      let crewCost = 0;
      let qtyAwareConvCost = 0;
      const crewBreakdown                         = {};
      const resourceBreakdown                         = {};
      const hoursByActivity                         = {};
      logs.forEach((l     ) => {
        const hours = l.totalHours || 0;
        const activity = (l.activityType || "production").toLowerCase();
        hoursByActivity[activity] = (hoursByActivity[activity] || 0) + hours;
        let logConv = 0;
        if (l.machineCode) {
          const mRate = (l.machineRate != null) ? l.machineRate : (machineRates[l.machineCode] || 0);
          const cost = hours * mRate;
          resourceCost += cost;
          resourceBreakdown[l.machineCode] = (resourceBreakdown[l.machineCode] || 0) + cost;
          logConv += cost;
        }
        if (l.operatorName) {
          const lRate = (l.laborRate != null) ? l.laborRate : (opRates[l.operatorName] || 0);
          const cost = hours * lRate;
          crewCost += cost;
          crewBreakdown[activity] = (crewBreakdown[activity] || 0) + cost;
          logConv += cost;
        }
        if (l.qtyProduced != null) qtyAwareConvCost += logConv;
      });
      const hoursByActivityRounded                         = {};
      for (const [k, v] of Object.entries(hoursByActivity)) {
        hoursByActivityRounded[k] = Math.round(v * 100) / 100;
      }
      // Total Cost is the actual conversion cost on the shop floor. RM is a
      // pass-through and is reported as its own column, NOT included here.
      const totalCost = extProcCost + resourceCost + crewCost;
      const noTarget = !p.partTargetCost || p.partTargetCost <= 0;
      const isQualityCost = p.repeatType === "Rework" || p.repeatType === "Remake" || p.repeatType === "Repair";
      // Quality-cost jobs (Rework/Remake/Repair) don't carry their own target cost —
      // they are an internal quality cost that gets rolled up into the parent's "Quality Cost" column.
      // Target cost is also prorated by the same share so it stays
      // comparable to the windowed Total Cost.
      const targetCost = noTarget || isQualityCost ? 0 : (p.partTargetCost || 0) * qty * share;
      // Cost Delta = Target − RM − Total (conversion). RM is a real cash outflow
      // that the target must absorb, so it is deducted from the delta even
      // though it stays in its own column for visibility.
      const costDelta = targetCost - rmCost - totalCost;
      const costDeltaPct = targetCost > 0 ? Math.round((costDelta / targetCost) * 10000) / 100 : 0;
      const prodDate = startMap.get(p.projectId);
      const productionDate                = prodDate ? prodDate.toISOString() : null;
      const parentDoc = p.repeatOf ? projectByObjId.get(String(p.repeatOf)) : null;

      // ── Month-wise breakdown ─────────────────────────────────────────
      // Bucket each TimeLog by its clockInTime calendar month (UTC) and
      // emit per-month qty + crew/resource costs. RM / Ext-Proc are
      // pro-rated to each month by qtyProduced share; if no qty was
      // captured anywhere on the job (legacy), the full RM / Ext-Proc
      // lands on the earliest production month and the row is flagged.
      // Target Cost per month = partTargetCost × monthQtyProduced.

      const monthMap                              = {};
      logs.forEach((l     ) => {
        if (!l.clockInTime) return;
        const d = new Date(l.clockInTime);
        if (isNaN(d.getTime())) return;
        const key = `${d.getUTCFullYear()}-${String(d.getUTCMonth() + 1).padStart(2, "0")}`;
        if (!monthMap[key]) {
          monthMap[key] = {
            month: key, producedQty: 0, acceptedQty: 0, rejectedQty: 0,
            crewCost: 0, resourceCost: 0, totalHours: 0,
            qtyAwareLogCount: 0, totalLogCount: 0,
          };
        }
        const m = monthMap[key];
        m.totalLogCount++;
        const hours = l.totalHours || 0;
        m.totalHours += hours;
        if (l.machineCode) {
          const mRate = (l.machineRate != null) ? l.machineRate : (machineRates[l.machineCode] || 0);
          m.resourceCost += hours * mRate;
        }
        if (l.operatorName) {
          const lRate = (l.laborRate != null) ? l.laborRate : (opRates[l.operatorName] || 0);
          m.crewCost += hours * lRate;
        }
        if (l.qtyProduced != null) {
          m.qtyAwareLogCount++;
          m.producedQty += Number(l.qtyProduced || 0);
          m.rejectedQty += Number(l.qtyRejected || 0);
          m.acceptedQty += Number(
            l.qtyAccepted ?? Math.max(0, Number(l.qtyProduced || 0) - Number(l.qtyRejected || 0))
          );
        }
      });
      const monthKeys = Object.keys(monthMap).sort();
      const earliestMonth = monthKeys[0];
      const hasAnyQty = producedQty > 0;
      const monthlyBreakdown = monthKeys.map((key) => {
        const m = monthMap[key];
        let monthRm = 0;
        let monthExt = 0;
        let fallback = false;
        if (hasAnyQty) {
          const share = m.producedQty / producedQty;
          monthRm = rmCost * share;
          monthExt = extProcCost * share;
        } else if (key === earliestMonth) {
          monthRm = rmCost;
          monthExt = extProcCost;
          fallback = true;
        }
        const monthTotalCost = m.crewCost + m.resourceCost + monthExt;
        const monthTargetCost = (noTarget || isQualityCost)
          ? 0
          : (p.partTargetCost || 0) * m.producedQty;
        const monthCostDelta = (noTarget || isQualityCost)
          ? 0
          : monthTargetCost - monthRm - monthTotalCost;
        const monthCostDeltaPct = (!noTarget && !isQualityCost && monthTargetCost > 0)
          ? Math.round((monthCostDelta / monthTargetCost) * 10000) / 100
          : 0;
        const monthFpyPct = m.producedQty > 0
          ? Math.round(((m.producedQty - m.rejectedQty) / m.producedQty) * 10000) / 100
          : null;
        return {
          month: key,
          producedQty: m.producedQty,
          acceptedQty: m.acceptedQty,
          rejectedQty: m.rejectedQty,
          fpyPct: monthFpyPct,
          crewCost: Math.round(m.crewCost * 100) / 100,
          resourceCost: Math.round(m.resourceCost * 100) / 100,
          extProcCost: Math.round(monthExt * 100) / 100,
          rmCost: Math.round(monthRm * 100) / 100,
          totalCost: Math.round(monthTotalCost * 100) / 100,
          targetCost: Math.round(monthTargetCost * 100) / 100,
          costDelta: Math.round(monthCostDelta * 100) / 100,
          costDeltaPct: monthCostDeltaPct,
          totalHours: Math.round(m.totalHours * 100) / 100,
          totalLogCount: m.totalLogCount,
          qtyAwareLogCount: m.qtyAwareLogCount,
          fallback,
        };
      });

      return {
        _id: String(p._id),
        projectId: p.projectId,
        customerName: customerByCode.get(String(p.projectId || "").split("-")[0]) || "",
        startDate: p.startDate || null,
        productionDate,
        partNumber: p.partNumber,
        partName: p.partName,
        qty,
        status: p.status,
        material: p.material,
        grade: p.grade,
        partTargetCost: p.partTargetCost || 0,
        noTarget,
        repeatType: p.repeatType || null,
        failureCategory: p.failureCategory || null,
        triggeringNcrId: p.triggeringNcrId ? String(p.triggeringNcrId) : null,
        isQualityCost,
        parentProjectId: parentDoc?.projectId || null,
        rmCost: Math.round(rmCost * 100) / 100,
        externalProcCost: Math.round(extProcCost * 100) / 100,
        resourceCost: Math.round(resourceCost * 100) / 100,
        crewCost: Math.round(crewCost * 100) / 100,
        crewBreakdown,
        resourceBreakdown,
        hoursByActivity: hoursByActivityRounded,
        totalCost: Math.round(totalCost * 100) / 100,
        targetCost: Math.round(targetCost * 100) / 100,
        costDelta: Math.round(costDelta * 100) / 100,
        costDeltaPct,
        totalLogHours: Math.round(logs.reduce((s        , l     ) => s + (l.totalHours || 0), 0) * 100) / 100,
        producedQty,
        acceptedQty,
        rejectedQty,
        fpyPct,
        scrapRatePct,
        qtyDataQuality,
        totalLogCount,
        qtyAwareLogCount,
        finalQtyCaptured: hasFinalQty,
        finalQtyCapturedAt: p.finalQtyCapturedAt || null,
        // Per-run cost when qty was captured: divide ONLY the conversion cost
        // of qty-aware logs by their reported acceptedQty (no mixing of legacy
        // costs into the qty-aware denominator). Falls back to legacy rolled-up
        // (totalCost / totalQty) when no log carries qty.
        // Task #134: when proration is active we must keep the cost/good-part
        // numerator and denominator both in the window. `qtyAwareConvCost` is
        // already window-clipped (it sums conv cost from `logs`, which is
        // window-filtered above), but `acceptedQty` may be the full-job final
        // qty when a finalQty was captured. Use the windowed accepted qty in
        // that case so the ratio is internally consistent.
        costPerGoodPart: (() => {
          // Use qty-aware path only when we actually have qty captured in
          // the window (prorationMethod === "qty"). Hour-based proration
          // has no qty numerator, so fall through to the legacy per-piece
          // figure (totalCost / qty) for those rows.
          const usingWindowQty = hasProdWin && prorationMethod === "qty";
          const denom = usingWindowQty ? windowAcceptedQty : acceptedQty;
          const useQtyAware = usingWindowQty
            ? (prodWinQtyAwareLogs.length > 0 && denom > 0)
            : (!hasProdWin && qtyAwareLogs.length > 0 && denom > 0);
          if (useQtyAware) return Math.round((qtyAwareConvCost / denom) * 100) / 100;
          if (logs.length > 0 && qty > 0) return Math.round((totalCost / qty) * 100) / 100;
          return null;
        })(),
        costPerGoodPartFallback: (() => {
          const usingWindowQty = hasProdWin && prorationMethod === "qty";
          const denom = usingWindowQty ? windowAcceptedQty : acceptedQty;
          const useQtyAware = usingWindowQty
            ? (prodWinQtyAwareLogs.length > 0 && denom > 0)
            : (!hasProdWin && qtyAwareLogs.length > 0 && denom > 0);
          return !useQtyAware && logs.length > 0 && qty > 0;
        })(),
        qtyAwareConvCost: Math.round(qtyAwareConvCost * 100) / 100,
        // Task #134: production-window proration flags.
        // `prorated` is true when the row's Target/RM/Ext-Proc were scaled
        // (either by captured qty or by hours fallback).
        // `prorationFallback` is true ONLY when there's no qty/hour evidence
        // at all and the row kept full values — user should be warned.
        // `prorationMethod` tells the UI which path was taken: "qty" (best),
        // "hours" (proxy), "fallback" (kept full), or "none" (no window).
        prorated: hasProdWin && !prorationFallback && share < 1,
        prorationShare: hasProdWin ? Math.round(share * 10000) / 10000 : 1,
        prorationFallback,
        prorationMethod,
        windowProducedQty: hasProdWin ? windowProducedQty : null,
        fullProducedQty: hasProdWin ? denomQty : null,
        windowHours: hasProdWin ? Math.round(windowHours * 100) / 100 : null,
        fullHours: hasProdWin ? Math.round(fullHours * 100) / 100 : null,
        monthlyBreakdown,
      };
    });
  return { projFilter, results, projCostWin };
}

function gpTab(projectCost) {
  // ── GpByAccountTab.tsx, the accounts useMemo
  const accounts = (() => {
    const map = new Map                                                       ();
    for (const p of projectCost || []) {
      const code = String(p.projectId || "").split("-")[0] || "Unknown";
      const account = accountFromProjectCode(code);
      let a = map.get(account);
      if (!a) {
        a = { account, customer: "", codes: [], names: new Map(), ...emptyTotals() };
        map.set(account, a);
      }
      if (p.customerName) a.names.set(p.customerName, (a.names.get(p.customerName) || 0) + 1);
      let c = a.codes.find((x) => x.code === code);
      if (!c) {
        c = { code, ...emptyTotals() };
        a.codes.push(c);
      }
      addJob(a, p);
      addJob(c, p);
    }
    return Array.from(map.values())
      .map(({ names, ...a }) => ({
        ...a,
        customer: Array.from(names.entries()).sort((x, y) => y[1] - x[1])[0]?.[0] || "",
        codes: a.codes.sort((x, y) => y.sales - x.sales),
      }))
      .filter((a) => a.jobs > 0 || a.noTarget > 0)
      .sort((x, y) => y.sales - x.sales);
  })();
  // ── GpByAccountTab.tsx, the total useMemo
  const total = (() => {
    const t = emptyTotals();
    for (const a of accounts) {
      t.jobs += a.jobs; t.sales += a.sales; t.rmCost += a.rmCost; t.convCost += a.convCost;
      t.qualityCost += a.qualityCost; t.noTarget += a.noTarget;
    }
    return t;
  })();
  return { accounts, total };
}

const shown = (t) => ({ ...t, salesText: fmt(t.sales), rmText: fmt(t.rmCost), convText: fmt(t.convCost), qualityText: fmt(t.qualityCost),
  totalCostText: fmt(totalCost(t)), grossProfitText: fmt(grossProfit(t)), gpPctText: pctText(t) });

(async () => {
  const { projFilter, results, projCostWin } = await projectCost({ query: INPUT.query });
  const { accounts, total } = gpTab(results);
  console.log(JSON.stringify({
    projFilter, logWindow: projCostWin || null,
    rows: results.map((r) => ({ projectId: r.projectId, customerName: r.customerName, rmCost: r.rmCost, totalCost: r.totalCost,
      targetCost: r.targetCost, noTarget: r.noTarget, isQualityCost: r.isQualityCost })),
    accounts: accounts.map((a) => ({ ...shown(a), codes: a.codes.map(shown) })),
    total: shown(total),
  }));
})().catch((e) => { console.error(e.stack || e); process.exit(1); });
