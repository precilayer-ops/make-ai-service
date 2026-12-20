# SupplierEmail (SC (Supply Chain))

Data entity `SupplierEmail` in the SC (Supply Chain) application. Defined in `model/SupplierEmailModel.js`. 4 fields.

Summary: Supported actions: fetchEmailContentByIdForSupplier; fetchSupplierPortalEmails; sendMailWithTracking.

## SupplierEmail (SC (Supply Chain)) - fields

| Field | Shown in the UI as | Type | Meaning | Notes |
| --- | --- | --- | --- | --- |
| receiverEmail |  | String |  | required |
| subjectOfEmail |  | String |  | required |
| AWSMessageId |  | String |  | required |
| mailContent |  | String |  | required |

## SupplierEmail (SC (Supply Chain)) - API endpoints

| Method | Path | Handler | Permission | File |
| --- | --- | --- | --- | --- |
| GET | /admin/fetch-supplier-portal-emails | fetchSupplierPortalEmails |  | routes/AdminRoute.js |
| GET | /admin/fetch-email-content-for-supplier/:id | fetchEmailContentByIdForSupplier |  | routes/AdminRoute.js |

## SupplierEmail (SC (Supply Chain)) - backend logic

- `fetchEmailContentByIdForSupplier` (controllers/admin/index.js)
- `fetchSupplierPortalEmails` (controllers/admin/index.js)
- `sendMailWithTracking` (services/EmailService.js)
