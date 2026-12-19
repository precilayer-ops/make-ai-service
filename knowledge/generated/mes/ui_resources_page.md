# resources-page screen (MES (shop floor))

User interface file `pages/resources-page.tsx` in the MES (shop floor) application.

## resources-page screen (MES (shop floor)) - buttons and actions

- **Add Resource** (handler `openCreate`): opens Dialog
- **Clear** (handler `setCatFilter`): changes what is shown on the screen (catFilter)
- **Cancel** (handler `closeDialog`)
- **Save** (handler `handleSave`): calls POST /api/preci/machines; calls PATCH /api/preci/machines/:param
- **Cancel** (handler `setDeleteId`): changes what is shown on the screen (deleteId)

## resources-page screen (MES (shop floor)) - other labels

Code *, Name *, Resource Category *, Status, Capacity (hours/day), Hourly Rate (₹), Location, Operating Shifts, Manufacturer, Model, Serial No., Notes, Controller Brand, Controller Model / Series, Units, Default Post Profile, Program Numbering Rule, Tool Numbering Rule, Tool Length Offset, Tool Diameter / Wear Offset

## resources-page screen (MES (shop floor)) - data loaded

- GET /api/preci/machines
