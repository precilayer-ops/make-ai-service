# MakeEmail (MAKE (ERP))

Data entity `MakeEmail` in the MAKE (ERP) application. Defined in `models/MakeEmailModel.js`. 4 fields.

Summary: Supported actions: fetchEmailContentByIdForMake; fetchMakePortalEmails; sendMailWithTracking.

## MakeEmail (MAKE (ERP)) - fields

| Field | Shown in the UI as | Type | Meaning | Notes |
| --- | --- | --- | --- | --- |
| receiverEmail |  | String |  | required |
| subjectOfEmail |  | String |  | required |
| AWSMessageId |  | String |  | required |
| mailContent |  | String |  | required |

## MakeEmail (MAKE (ERP)) - API endpoints

| Method | Path | Handler | Permission | File |
| --- | --- | --- | --- | --- |
| GET | /admin/fetch-make-portal-emails | fetchMakePortalEmails |  | routes/AdminRoute.js |
| GET | /admin/fetch-email-content-for-make/:id | fetchEmailContentByIdForMake |  | routes/AdminRoute.js |

## MakeEmail (MAKE (ERP)) - backend logic

- `fetchEmailContentByIdForMake` (controllers/admin/index.js)
- `fetchMakePortalEmails` (controllers/admin/index.js)
- `sendMailWithTracking` (Services/EmailService.js)
