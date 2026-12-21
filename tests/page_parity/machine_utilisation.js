// The MES Reports page's machine utilisation rules, copied from the MES server (replit-development 4708e24):
//  - machineRunHours: server/modules/preci/services/machineRunTime.ts (function body verbatim; TypeScript types removed)
//  - countWorkingDays: server/modules/preci/routes/reports.ts (the loop verbatim; the settings and holidays are passed in
//    instead of being read from the database)
//  - the utilisation maths: routes/reports.ts, resource-utilization (lines verbatim; types removed; the downtime-by-reason
//    table is left out because it does not feed utilisation)
// Reads {machines, logs, dtLogs, rangeStart, rangeEnd, workingDays, holidays} from a JSON file and prints machines and fleet.
// Run with TZ=UTC: the MES server counts days in its own local time.
const input = JSON.parse(require("fs").readFileSync(process.argv[2], "utf8"));
const machines = input.machines;
const logs = input.logs;
const dtLogs = input.dtLogs;
const rangeStart = new Date(input.rangeStart);
const rangeEnd = new Date(input.rangeEnd);

function machineRunHours(logs, windowStart, windowEnd) {
  const lo = windowStart.getTime();
  const hi = windowEnd.getTime();
  const byMachine = new Map();
  for (const l of logs) {
    if (!l.machineCode || !l.clockInTime || !l.clockOutTime) continue;
    const s = Math.max(new Date(l.clockInTime).getTime(), lo);
    const e = Math.min(new Date(l.clockOutTime).getTime(), hi);
    if (!Number.isFinite(s) || !Number.isFinite(e) || e <= s) continue;
    const list = byMachine.get(l.machineCode) ?? [];
    list.push([s, e]);
    byMachine.set(l.machineCode, list);
  }
  const out = {};
  byMachine.forEach((intervals, code) => {
    intervals.sort((a, b) => a[0] - b[0]);
    let total = 0;
    let [curS, curE] = intervals[0];
    for (let i = 1; i < intervals.length; i++) {
      const [s, e] = intervals[i];
      if (s > curE) { total += curE - curS; curS = s; curE = e; }
      else if (e > curE) curE = e;
    }
    total += curE - curS;
    out[code] = total / 3_600_000;
  });
  return out;
}


function countWorkingDays(rangeStart, rangeEnd, workingDays, holidayDates) {
  let count = 0;
  const d = new Date(rangeStart);
  d.setHours(0, 0, 0, 0);
  const end = new Date(rangeEnd);
  end.setHours(23, 59, 59, 999);
  while (d <= end) {
    const dayOfWeek = d.getDay();
    const dateStr = d.toISOString().slice(0, 10);
    if (workingDays.includes(dayOfWeek) && !holidayDates.has(dateStr)) {
      count++;
    }
    d.setDate(d.getDate() + 1);
  }
  return count;
}

const workingDayCount = countWorkingDays(rangeStart, rangeEnd, input.workingDays, new Set(input.holidays));
const hoursByMachine = machineRunHours(logs, rangeStart, rangeEnd);
    const dtMinsByMachine = {};
    dtLogs.forEach((d) => {
      const mc = d.machineCode;
      if (mc) dtMinsByMachine[mc] = (dtMinsByMachine[mc] || 0) + (d.durationMinutes || 0);
    });
    const utilization = machines.map((m) => {
      const loggedHours = hoursByMachine[m.code] || 0;
      const downtimeHours = Math.round(((dtMinsByMachine[m.code] || 0) / 60) * 100) / 100;
      const capacityHours = Math.round((m.capacityHoursPerDay || 8) * workingDayCount * 100) / 100;
      const effectiveHours = Math.max(loggedHours - downtimeHours, 0);
      return {
        code: m.code,
        name: m.name,
        category: m.category,
        status: m.status,
        hourlyRate: m.hourlyRate || 0,
        loggedHours: Math.round(loggedHours * 100) / 100,
        downtimeHours,
        capacityHours,
        workingDays: workingDayCount,
        utilizationPct: capacityHours > 0 ? Math.round((loggedHours / capacityHours) * 10000) / 100 : 0,
        effectiveUtilPct: capacityHours > 0 ? Math.round((effectiveHours / capacityHours) * 10000) / 100 : 0,
      };
    });
    const activeUtil = utilization.filter((u) => String(u.status || "").toLowerCase() !== "retired");
    const fleetLogged = activeUtil.reduce((s, u) => s + u.loggedHours, 0);
    const fleetCapacity = activeUtil.reduce((s, u) => s + u.capacityHours, 0);
    const fleetUtilizationPct = fleetCapacity > 0 ? Math.round((fleetLogged / fleetCapacity) * 10000) / 100 : 0;
console.log(JSON.stringify({ machines: utilization, fleet: { activeMachineCount: activeUtil.length, totalMachineCount: utilization.length, workingDays: workingDayCount, loggedHours: Math.round(fleetLogged * 100) / 100, capacityHours: Math.round(fleetCapacity * 100) / 100, utilizationPct: fleetUtilizationPct } }));
