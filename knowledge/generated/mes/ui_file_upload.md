# file-upload screen (MES (shop floor))

User interface file `components/common/file-upload.tsx` in the MES (shop floor) application.

## file-upload screen (MES (shop floor)) - buttons and actions

- **Upload** (handler `handleUpload`): calls POST /api/preci/qms/ncrs/:param/attachments -> backend `inline` (modules/preci/routes/qms.ncrs.ts)
- **Cancel** (handler `setSelectedFile`): changes what is shown on the screen (selectedFile)

## file-upload screen (MES (shop floor)) - data loaded

- GET /api/attachments
