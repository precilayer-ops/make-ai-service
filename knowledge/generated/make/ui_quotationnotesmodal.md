# QuotationNotesModal screen (MAKE (ERP))

User interface file `components/QuotationNotesModal/QuotationNotesModal.js` in the MAKE (ERP) application.
Shown inside: AdminQuote.

## QuotationNotesModal screen (MAKE (ERP)) - buttons and actions

- **Add** (handler `handleOpenAddNew`)
- **Delete** (handler `handleDelete`): asks first: "Delete Note Template"; calls DELETE /admin/quotation-note-templates/:param; calls GET /admin/quotation-note-templates
- **Save** (handler `handleSave`): calls POST /admin/quotation-note-templates; calls GET /admin/quotation-note-templates; shows: "Please enter both Header and Notes content"
- **Cancel** (handler `setIsEditing`): changes what is shown on the screen (isEditing)
- **Edit Note** (handler `handleOpenEdit`)
- **Append this note to existing quotation notes** (handler `onApplyNote`)
- **Replace quotation notes with this note** (handler `onApplyNote`)

## QuotationNotesModal screen (MAKE (ERP)) - data loaded

- GET /admin/quotation-note-templates
