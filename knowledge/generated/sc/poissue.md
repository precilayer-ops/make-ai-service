# poIssue (SC (Supply Chain))

Data entity `poIssue` in the SC (Supply Chain) application. Defined in `model/pOIssueModel.js`. 8 fields.

Summary: Supported actions: getIssuesForPO; handleIssueCloseForPO; submitRaiseIssueForPO.

## poIssue (SC (Supply Chain)) - fields

| Field | Shown in the UI as | Type | Meaning | Notes |
| --- | --- | --- | --- | --- |
| orderId |  | ObjectId |  | links to purchaseOrder |
| partsWithIssue |  | array |  |  |
| qualityRelatedIssue |  | array |  |  |
| orderRelatedIssue |  | array |  |  |
| isPartIssue |  | Boolean |  |  |
| issueDescription |  | String |  | required |
| issueFileAttachment |  | array |  |  |
| isIssueClosed |  | Boolean |  |  |

## poIssue (SC (Supply Chain)) - status changes

- `submitRaiseIssueForPO` sets status to Under Resolution

## poIssue (SC (Supply Chain)) - API endpoints

| Method | Path | Handler | Permission | File |
| --- | --- | --- | --- | --- |
| POST | /admin/submit-issue-for-po | submitRaiseIssueForPO |  | routes/AdminRoute.js |
| POST | /admin/handle-close-issue-for-po | handleIssueCloseForPO |  | routes/AdminRoute.js |
| GET | /common/get-all-po-issue | getIssuesForPO |  | routes/CommonRoute.js |

## poIssue (SC (Supply Chain)) - backend logic

- `getIssuesForPO` (controllers/common/index.js)
- `handleIssueCloseForPO` (controllers/admin/index.js)
- `submitRaiseIssueForPO` (controllers/admin/index.js)
