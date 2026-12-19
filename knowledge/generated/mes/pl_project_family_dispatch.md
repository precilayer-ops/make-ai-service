# pl_project_family_dispatch (MES (shop floor))

Data entity `pl_project_family_dispatch` in the MES (shop floor) application. Defined in `modules/preci/models/ProjectFamilyDispatch.ts`. 2 fields.

Summary: Supported actions: batches; qcBoardMoveHandler; recomputeFamilyDispatchStatus; update; Validate schedule body: invoice unique per family + items refer to pro.

## pl_project_family_dispatch (MES (shop floor)) - fields

| Field | Shown in the UI as | Type | Meaning | Notes |
| --- | --- | --- | --- | --- |
| familyCode | Project Code | String |  | required |
| schedules |  | DispatchScheduleSchema[] |  |  |

## pl_project_family_dispatch (MES (shop floor)) - status changes

- `batches` sets status to failed / closed / RELEASED / Ready to Dispatch / Planned (only when status is Unplanned / Cancelled / Ready to Dispatch / Dispatched)
- `recomputeFamilyDispatchStatus` sets status to Dispatched (only when status is Ready to Dispatch / Dispatched)

## pl_project_family_dispatch (MES (shop floor)) - backend logic

- `batches` (modules/preci/routes/projects.ts)
- `qcBoardMoveHandler` (modules/preci/routes/qcBoardMoves.ts)
- `recomputeFamilyDispatchStatus` (modules/preci/routes/projects.ts)
- `update` (modules/preci/routes/qcBoard.test.ts)
- `validateScheduleBody` (modules/preci/routes/projects.ts): Validate schedule body: invoice unique per family + items refer to projects in this family
