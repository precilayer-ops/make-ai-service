# Module: Caching & Redis (`plsw-44`, PR #1231)

## Architecture
- **Service:** `8xp_ndcs_make_backend/Services/RedisService.js` (`RedisManager` using `ioredis`)
  - `_getKey(key, namespace = 'app')` &rarr; `${namespace}:${key}`
  - `get(key, namespace)` &rarr; parses JSON
  - `getRaw(key, namespace)` &rarr; returns raw string for zero-parse pass-through to `sendCachedResponse`
  - `clearNamespace(namespace)` &rarr; uses `scanStream` (`count: 100`) with boundary delimiter (`${namespace}:*` unless already wildcarded or ending in `:`)
- **HTTP Cache / ETag Helper:** `8xp_ndcs_make_backend/utils/utilsFunction.js` &rarr; `sendCachedResponse(req, res, data, uniqueKey, maxAge)`
  - Accepts either object or pre-serialized JSON string.
  - Sets `Cache-Control: public, max-age=${maxAge}, must-revalidate`, quoted `ETag: "${etag}"`, and `Content-Type: application/json`.
  - Matches `If-None-Match` against unquoted, quoted, and weak (`W/"..."`) ETags for HTTP `304`.

## Active Namespaces & Invalidation
| Namespace | Cached Data | Invalidated By | Notes |
| :--- | :--- | :--- | :--- |
| `3D` | `all` (3D technologies/materials/lead times) | `invalidateThreeDTechnologyCache()` in `controllers/admin/index.js` | Also clears `3D:CNC` |
| `3D:CNC` | Material lists by `type` (`getAllMaterialsList`) | `invalidateThreeDTechnologyCache()` & `invalidateCncCache()` | Normalized from `3D:CNC:` in PR #1231 |
| `CNC` | `allMaterialData:*`, `allMachinesWithMaterialsCNC` | `invalidateCncCache()` in `controllers/admin/index.js` & `commanController.js` | Invalidation moved inside controllers post-DB write (removed pre-controller route middleware) |
| `addresses` | `organization` (`getOrganizationAddress`) | `invalidateOrgAddressCache()` in `mastersController.js` | Invalidated on create/update/delete/setDefault |
| `dfmInfo` / `dfmInfoBulk` | DFM part info & bulk lookups | `saveOrUpdateMasterPartDataCNC` / `saveOrUpdateMasterPartDataThreeD` (`commonMastersController.js`) | `dfmInfoBulk` TTL fixed to `86400`s (was `0` infinite) |
| `gpAnalysis` | GP Analysis aggregates | `addExpense`, `editExpense`, `deleteExpense` (`salesOrderExpenseController.js`) | `GP_CACHE_TTL` = `3600`s (1h); new orders don't auto-clear yet |
| `stagingPartData` | `stagingPartData_<id>` | — | `3600`s TTL (`commonQuotationController.js`) |

## Related Route Fix (PR #1231)
- `routes/AdminRoute.js`: `POST /delete/:id` and `DELETE /delete/:id` now point to `AdminController.deleteMaterial` (was erroneously bound to `upsertMaterial`).
