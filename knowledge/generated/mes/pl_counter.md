# pl_counter (MES (shop floor))

Data entity `pl_counter` in the MES (shop floor) application. Defined in `modules/preci/models/Counter.ts`. 2 fields.

Summary: Supported actions: Returns an array of consecutive integers to ensure unique -n suffixes; NNN = serial (3+ digits, starts at 100) SS = customer Cust ID from ove; Generate Project ID in format: NNN; Gets the current split counter value for a project without incrementin; getNextMovementId; ── Same global serial sequencing the manual job-order create uses ────; ── Helper: atomically get the next global job serial ─────────────────.

## pl_counter (MES (shop floor)) - fields

| Field | Shown in the UI as | Type | Meaning | Notes |
| --- | --- | --- | --- | --- |
| key |  | String |  |  |
| next |  | Number |  |  |

## pl_counter (MES (shop floor)) - status changes

- `nextSerial` sets status to RELEASED / Planned

## pl_counter (MES (shop floor)) - backend logic

- `allocateNextSplit` (modules/preci/services/splitCounter.ts): Returns an array of consecutive integers to ensure unique -n suffixes. @param projectId - The project ID (e.g., "100.AA.251026") @param count - Number of split indices to allocate @returns Array of allocated split indice
- `generateProjectId` (modules/preci/services/idgen.ts): NNN = serial (3+ digits, starts at 100) SS = customer Cust ID from overlay YYMMDD = creation date @param zohoCustomerId - The Zoho customer ID (not MongoDB _id)
- `generateProjectId` (modules/preci/services/projectIdGenerator.ts): Generate Project ID in format: NNN.CC.YYMMDD NNN = global serial (3 digits minimum, starting at 100, auto-increment) CC = customer cust_id (2 uppercase letters) YYMMDD = creation date
- `getCurrentSplitCount` (modules/preci/services/splitCounter.ts): Gets the current split counter value for a project without incrementing. @param projectId - The project ID @returns Current counter value (0 if not yet initialized)
- `getNextMovementId` (modules/preci/routes/materialMovements.ts)
- `nextSerial` (modules/preci/routes/integrations.ts): ── Same global serial sequencing the manual job-order create uses ──────────
- `nextSerial` (modules/preci/routes/projects.ts): ── Helper: atomically get the next global job serial ───────────────────────
