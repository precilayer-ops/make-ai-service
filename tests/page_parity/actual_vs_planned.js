// The MES Reports page's Actual vs Planned tab, from the MES code itself (replit-development 39ec525). Each piece is copied as
// it stands, with only its TypeScript types removed and "export " dropped:
//  - server/modules/preci/routes/reports.ts: the filter helpers and the GET /actual-vs-planned handler
//  - server/modules/preci/services/reportReadModels.ts hoursByJobPipeline
// The tab (client/src/pages/reports-page.tsx) shows the handler's result as it is. The database reads are stand-ins that
// return the records the test read and keep each query: {query, projects, jobsInWin, mcs, hours}. Prints the handler's
// result with {projFilter, mcsQuery, pipeline}.
const fs = require("fs");
const INPUT = JSON.parse(fs.readFileSync(process.argv[2], "utf8"));
const SEEN = {};
const Project = { find: (q) => { SEEN.projFilter = q; return { lean: async () => INPUT.projects }; } };
const MCS = { find: (q) => { SEEN.mcsQuery = q; return { lean: async () => INPUT.mcs }; } };
const TimeLog = { aggregate: async (pipeline) => { SEEN.pipeline = pipeline; return INPUT.hours; } };
async function buildProductionStartMap() { return new Map(); }
async function buildJobsInProductionWindow() { return INPUT.jobsInWin === null ? null : new Set(INPUT.jobsInWin); }
let handler;
const router = { get: (path, fn) => { handler = fn; } };

function parseStandardFilters(req) {
  const q = req.query;
  let statusList = null;
  if (q.statuses) {
    const arr = Array.isArray(q.statuses) ? q.statuses : String(q.statuses).split(",");
    const cleaned = arr.map((s) => String(s).trim()).filter(Boolean);
    if (cleaned.length > 0) statusList = cleaned;
  }
  const toDateStart = (v) => v ? new Date(String(v)) : null;
  const toDateEnd = (v) => v ? new Date(String(v) + "T23:59:59.999Z") : null;
  return {
    statusList,
    projStart: toDateStart(q.projStartDate),
    projEnd: toDateEnd(q.projEndDate),
    prodStart: toDateStart(q.prodStartDate),
    prodEnd: toDateEnd(q.prodEndDate),
    projectCode: q.projectCode ? String(q.projectCode) : null,
  };
}

function buildProjectFilter(f, baseFilter = {}) {
  const filter = { ...baseFilter };
  if (f.statusList) {
    // intersect with any pre-existing status filter; if disjoint, force empty result
    if (filter.status?.$in) {
      const existing = filter.status.$in;
      const intersected = existing.filter(s => f.statusList.includes(s));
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

async function maybeBuildProductionStartMap(
  projectIds,
  prodStart,
  prodEnd,
) {
  if (!prodStart && !prodEnd) return new Map();
  return buildProductionStartMap(projectIds);
}

function buildLogWindow(f) {
  const starts = [f.projStart, f.prodStart].filter((d) => !!d);
  const ends = [f.projEnd, f.prodEnd].filter((d) => !!d);
  const gte = starts.length ? new Date(Math.max(...starts.map(d => d.getTime()))) : null;
  const lte = ends.length ? new Date(Math.min(...ends.map(d => d.getTime()))) : null;
  if (!gte && !lte) return undefined;
  const w = {};
  if (gte) w.$gte = gte;
  if (lte) w.$lte = lte;
  return w;
}

function filterByLogsInWindow(
  projects,
  _startMap,
  jobsInWin,
  prodStart,
  prodEnd,
) {
  if (!prodStart && !prodEnd) return projects;
  if (!jobsInWin) return projects;
  return projects.filter((p) => {
    const pid = "projectId" in p ? p.projectId : undefined;
    if (typeof pid !== "string" || !pid) return false;
    return jobsInWin.has(pid);
  });
}

function hoursByJobPipeline(match) {
  return [
    { $match: match },
    { $group: { _id: "$projectId", totalHours: { $sum: { $ifNull: ["$totalHours", 0] } } } },
  ];
}

router.get("/actual-vs-planned", async (req, res) => {
  try {
    const filters = parseStandardFilters(req);
    // Default to in-flight + ready/dispatched when no statuses provided (legacy behaviour)
    const effectiveFilters = {
      ...filters,
      statusList: filters.statusList ?? ["In QC", "QC", "In External Processing", "Ready to Dispatch", "Dispatched"],
    };
    const projFilter = buildProjectFilter(effectiveFilters);
    const allProjects = await Project.find(
      projFilter,
      "projectId partName partNumber totalQty status dueDate operations.estimatedMinutes createdAt"
    ).lean();
    const allIds = allProjects.map((p) => p.projectId).filter(Boolean);
    const startMap = await maybeBuildProductionStartMap(allIds, effectiveFilters.prodStart, effectiveFilters.prodEnd);
    const jobsInWin = await buildJobsInProductionWindow(allIds, effectiveFilters);
    const projects = filterByLogsInWindow(allProjects, startMap, jobsInWin, effectiveFilters.prodStart, effectiveFilters.prodEnd);

    const projectIds = projects.map((p) => p._id);
    const allMcs = await MCS.find(
      { projectId: { $in: projectIds }, status: { $ne: "SUPERSEDED" } },
      "projectId setupPlan.cycleTimeMin"
    ).lean();

    const mcsMap = new Map();
    for (const m of allMcs) {
      const pid = m.projectId?.toString();
      const setupMin = (m.setupPlan || []).reduce((s, sp) => s + (sp.cycleTimeMin || 0), 0);
      mcsMap.set(pid, (mcsMap.get(pid) || 0) + setupMin);
    }

    const projectIdStrings = projects.map((p) => p.projectId).filter(Boolean);
    const logQuery = { clockOutTime: { $exists: true }, projectId: { $in: projectIdStrings } };
    const avpWin = buildLogWindow(effectiveFilters);
    if (avpWin) logQuery.clockInTime = avpWin;
    const logs = await TimeLog.aggregate(hoursByJobPipeline(logQuery));
    const actualByJob = {};
    logs.forEach((l) => {
      if (l._id) actualByJob[l._id] = l.totalHours || 0;
    });

    const rows = projects.map((p) => {
      const ops = p.operations || [];
      const opMinutes = ops.reduce((s, op) => s + (op.estimatedMinutes || 0), 0);
      const perPartMcsMin = mcsMap.get(p._id?.toString()) || 0;
      const qty = p.totalQty ?? 0;
      const plannedMin = perPartMcsMin > 0
        ? perPartMcsMin * (qty || 1)
        : opMinutes * (qty || 1);
      const plannedHrs = Math.round((plannedMin / 60) * 100) / 100;
      const actualHrs = Math.round((actualByJob[p.projectId] || 0) * 100) / 100;
      const varianceHrs = actualHrs > 0 && plannedHrs > 0
        ? Math.round((actualHrs - plannedHrs) * 100) / 100
        : null;
      const variancePct = varianceHrs !== null && plannedHrs > 0
        ? Math.round((varianceHrs / plannedHrs) * 10000) / 100
        : null;

      return {
        projectId: p.projectId,
        partName: p.partName || p.partNumber || "",
        status: p.status,
        qty,
        plannedHrs,
        actualHrs,
        varianceHrs,
        variancePct,
        dueDate: p.dueDate,
      };
    });

    const withBothData = rows.filter(r => r.plannedHrs > 0 && r.actualHrs > 0);
    const overCount = withBothData.filter(r => (r.varianceHrs || 0) > 0).length;
    const underCount = withBothData.filter(r => (r.varianceHrs || 0) <= 0).length;
    const avgVariancePct = withBothData.length > 0
      ? Math.round(withBothData.reduce((s, r) => s + (r.variancePct || 0), 0) / withBothData.length * 100) / 100
      : null;

    res.json({
      totalJobs: rows.length,
      jobsWithBothData: withBothData.length,
      overEstimate: overCount,
      underEstimate: underCount,
      avgVariancePct,
      rows,
    });
  } catch (e) {
    res.status(500).json({ error: e.message });
  }
});

handler({ query: INPUT.query }, {
  json: (out) => console.log(JSON.stringify({ ...out, ...SEEN })),
  status: () => ({ json: (out) => { console.error(out.error); process.exit(1); } }),
});
