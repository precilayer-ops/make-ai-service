# AiChatAssistant screen (MAKE (ERP))

User interface file `components/AiChatAssistant/AiChatAssistant.jsx` in the MAKE (ERP) application.
Shown inside: App.

## AiChatAssistant screen (MAKE (ERP)) - buttons and actions

- **Chat History** (handler `setSidebarOpen`): changes what is shown on the screen (sidebarOpen)
- **New Conversation** (handler `handleNewChat`): calls POST /api/v1/ai/conversations; shows: "Failed to start new conversation: "
- **Minimize** (handler `setIsOpen`): changes what is shown on the screen (isOpen)
- **Refresh** (handler `loadConversations`)
- **New Chat** (handler `handleNewChat`): calls POST /api/v1/ai/conversations; shows: "Failed to start new conversation: "
- **Save Rename** (handler `handleSaveRename`): calls PATCH /api/v1/ai/conversations/:param; shows: "Failed renaming conversation"
- **Rename** (handler `setEditingConvId`): changes what is shown on the screen (editingConvId)
- **Delete** (handler `handleDeleteConv`): calls DELETE /api/v1/ai/conversations/:param; shows: "Failed deleting conversation"
- **Send Message** (handler `handleSendMessage`): calls POST /api/v1/ai/conversations; shows: "Failed to start chat session: "
- **Continue** (handler `handleSendMessage`): calls POST /api/v1/ai/conversations; shows: "Failed to start chat session: "
- **Retry** (handler `handleSendMessage`): calls POST /api/v1/ai/conversations; shows: "Failed to start chat session: "
- **Attach 2D Blueprint (.pdf), 3D CAD (.step), or CNC (.nc/.gcode)** (handler `click`)
- **Stop Generating** (handler `handleStopGenerating`)
- **Force Bedrock AI engineering costing instead of rigid CAD/ERP formulas** (handler `setAiEstimateMode`): changes what is shown on the screen (aiEstimateMode)
