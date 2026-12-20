# qualityRelatedIssue (MAKE (ERP))

Data entity `qualityRelatedIssue` in the MAKE (ERP) application. Defined in `models/QualityRelatedIssueModel.js`. 1 fields.

Summary: Supported actions: addQualityRelatedIssue; deleteQualityRelatedIssue; getQualityRelatedIssue.

## qualityRelatedIssue (MAKE (ERP)) - fields

| Field | Shown in the UI as | Type | Meaning | Notes |
| --- | --- | --- | --- | --- |
| name | Name, Company Name, Supplier Name | String |  |  |

## qualityRelatedIssue (MAKE (ERP)) - related entities

Referenced by: issue

## qualityRelatedIssue (MAKE (ERP)) - API endpoints

| Method | Path | Handler | Permission | File |
| --- | --- | --- | --- | --- |
| GET | /admin/getQualityRelatedIssue | getQualityRelatedIssue |  | routes/AdminRoute.js |
| POST | /admin/addQualityRelatedIssue | addQualityRelatedIssue |  | routes/AdminRoute.js |
| DELETE | /admin/deleteQualityRelatedIssue | deleteQualityRelatedIssue |  | routes/AdminRoute.js |
| GET | /comman/getQualityRelatedIssue | getQualityRelatedIssue |  | routes/commonRoute.js |

## qualityRelatedIssue (MAKE (ERP)) - backend logic

- `addQualityRelatedIssue` (controllers/admin/index.js)
- `deleteQualityRelatedIssue` (controllers/admin/index.js)
- `getQualityRelatedIssue` (controllers/admin/index.js)
