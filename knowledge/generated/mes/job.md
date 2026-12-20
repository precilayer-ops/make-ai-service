# Job (MES (shop floor))

Data entity `Job` in the MES (shop floor) application. Defined in `modules/preci/models/Job.ts`. 13 fields.

Summary: priority can be Low, Medium, High, Urgent. status can be RFQ, Estimation, RMPlanning, HybridPlan, QuoteSubmitted, Won, OnHold, Production, InQC, Dispatch. Shown in the UI by: JobSelector; movement-job-details.test; movement-job-details (inside movement-job-details.test, material-movements-page); job-tooling-page.

## Job (MES (shop floor)) - fields

| Field | Shown in the UI as | Type | Meaning | Notes |
| --- | --- | --- | --- | --- |
| code | Code | String |  | required |
| customer |  | String |  | required |
| partNumber | Part Number | String |  | required |
| revision |  | String |  |  |
| qtyOrdered |  | Number |  | required |
| dueDate | Due, Due Date | Date |  | required |
| priority | Priority | String |  | one of: Low, Medium, High, Urgent |
| status | Status | String |  | one of: RFQ, Estimation, RMPlanning, HybridPlan, QuoteSubmitted, Won, OnHold, Production, InQC, Dispatch, Closed |
| processType | Process Type * | String |  | required; one of: CNC, Turning, 3DP, VacuumCasting, InjectionMolding, SheetMetal, Other |
| isHybrid |  | Boolean |  |  |
| zoho |  | String |  |  |
| createdById |  | String |  |  |
| updatedById |  | String |  |  |

## Job (MES (shop floor)) - statuses and allowed values

- priority: Low, Medium, High, Urgent
- status: RFQ, Estimation, RMPlanning, HybridPlan, QuoteSubmitted, Won, OnHold, Production, InQC, Dispatch, Closed
- processType: CNC, Turning, 3DP, VacuumCasting, InjectionMolding, SheetMetal, Other

## Job (MES (shop floor)) - related entities

Referenced by: Clock, Operation

## Job (MES (shop floor)) - API endpoints

| Method | Path | Handler | Permission | File |
| --- | --- | --- | --- | --- |
| GET | /reports/job-status | inline |  | modules/preci/routes/reports.ts |

## Job (MES (shop floor)) - screens and UI

- `components/selectors/JobSelector.tsx`
- `lib/movement-job-details.test.ts`
- `lib/movement-job-details.ts` - shown inside: lib/movement-job-details.test.ts, pages/material-movements-page.tsx
- `pages/job-tooling-page.tsx`
