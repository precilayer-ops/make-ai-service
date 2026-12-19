# index screen (MAKE (ERP))

User interface file `Chat/index.jsx` in the MAKE (ERP) application.
Shown inside: AdminCommentsSection, MyOrdersTable, MyQuoteTable, CreateInstantQuotation, CreateInstantQuotationIFrame.

## index screen (MAKE (ERP)) - buttons and actions

- **Download** (handler `handleFileDownload`): calls GET /comman/get-signed-url-for-file-name/:param -> backend `getSignedUrlForFileName` (routes/commonRoute.js)
- **Close chat** (handler `onClose`)
- **Chat** (handler `setActiveTab`): changes what is shown on the screen (activeTab)
- **Attachments** (handler `setActiveTab`): changes what is shown on the screen (activeTab)
- **Open AI Manufacturing Assistant for this order** (handler `window.dispatchEvent`)
- **Attach** (handler `click`)
- **Ask AI Assistant to help draft response** (handler `message.replace`)
- **Send** (handler `onSend`)

## index screen (MAKE (ERP)) - other labels

Close chat

## index screen (MAKE (ERP)) - data loaded

- GET /comman/get-signed-url-for-file-name/:param
