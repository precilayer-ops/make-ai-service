# dev-db-sync-card screen (MES (shop floor))

User interface file `components/admin/dev-db-sync-card.tsx` in the MES (shop floor) application.
Shown inside: admin-page.

## dev-db-sync-card screen (MES (shop floor)) - buttons and actions

- **Check connections** (handler `syncMutation.mutate`): calls POST /api/dev/db-sync/run
- **Confirm & Start Sync** (handler `setIsConfirmOpen`): calls POST /api/dev/db-sync/run

## dev-db-sync-card screen (MES (shop floor)) - data loaded

- GET /api/dev/db-sync/status
