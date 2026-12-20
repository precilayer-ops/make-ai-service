# Attachment (MES (shop floor))

Data entity `Attachment` in the MES (shop floor) application. Defined in `schemas/attachment.ts`. 8 fields.

Summary: no endpoints or screens were linked to this entity.

## Attachment (MES (shop floor)) - fields

| Field | Shown in the UI as | Type | Meaning | Notes |
| --- | --- | --- | --- | --- |
| fileName |  | String |  | required |
| originalName |  | String |  | required |
| filePath |  | String |  | required |
| fileSize |  | Number |  | required |
| mimeType |  | String |  | required |
| projectId | Project, Job ID | ObjectId |  | links to Project |
| partId |  | ObjectId |  | links to Part |
| uploadedBy |  | ObjectId |  | links to User |

## Attachment (MES (shop floor)) - API endpoints

| Method | Path | Handler | Permission | File |
| --- | --- | --- | --- | --- |
| POST | /:id/attachments | inline |  | modules/preci/routes/qms.ncrs.ts |
| GET | /:id/attachments/:attId/file | inline |  | modules/preci/routes/qms.ncrs.ts |
| DELETE | /:id/attachments/:attId | inline |  | modules/preci/routes/qms.ncrs.ts |
