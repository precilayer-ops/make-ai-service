# index screen (SC (Supply Chain))

User interface file `component/Chat/index.jsx` in the SC (Supply Chain) application.
Shown inside: ThreeDViewerComponent, OrderDetails.

## index screen (SC (Supply Chain)) - buttons and actions

- **Image Click** (handler `handleImageClick`): calls GET /comman/get-signed-url-for-file-name/:param; shows: "Failed to load image"
- **Download** (handler `handleFileDownload`): calls GET /comman/get-signed-url-for-file-name/:param
- **Close chat** (handler `onClose`)
- **Chat** (handler `setActiveTab`): changes what is shown on the screen (activeTab)
- **Attachments** (handler `setActiveTab`): changes what is shown on the screen (activeTab)
- **Attach** (handler `click`)
- **Send** (handler `onSend`)

## index screen (SC (Supply Chain)) - other labels

Close chat

## index screen (SC (Supply Chain)) - data loaded

- GET /comman/get-signed-url-for-file-name/:param
