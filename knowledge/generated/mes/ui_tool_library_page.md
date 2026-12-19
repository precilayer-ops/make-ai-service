# tool-library-page screen (MES (shop floor))

User interface file `pages/tool-library-page.tsx` in the MES (shop floor) application.

## tool-library-page screen (MES (shop floor)) - buttons and actions

- **Cancel** (handler `onClose`)
- **Export Excel** (handler `filtered.map`)
- **Add Tool Definition** (handler `openCreate`): opens Dialog
- **Cancel** (handler `setOpen`): changes what is shown on the screen (open)
- **Add Assembly** (handler `openCreate`): opens Dialog
- **Send whole assembly** (handler `openSend`)
- **Cancel** (handler `setSendAssembly`): changes what is shown on the screen (sendAssembly)
- **Add Location** (handler `openCreateLoc`): opens Dialog
- **Cancel** (handler `setLocOpen`): changes what is shown on the screen (locOpen)

## tool-library-page screen (MES (shop floor)) - fields and columns

- Available = `qtyOnHand`
- In Use = `qtyInUse`
- At Regrind = `qtyAtRegrind`
- At Repair = `qtyAtRepair`
- Scrapped = `qtyScrapped`

## tool-library-page screen (MES (shop floor)) - other labels

From, Quantity *, Notes, Kind *, Name *, Manufacturer, Part Number, Diameter (mm), Flute Count, Flute Length (mm), Overall Length (mm), Shank Ø (mm), Corner Radius (mm), Coating, Material Class, Coolant Pref, Qty Available (on shelf), Unit Cost (₹), Reorder Level, Location / Bin

## tool-library-page screen (MES (shop floor)) - data loaded

- GET /api/preci/tools/definitions
- GET /api/preci/tools/movements
- GET /api/preci/tools/crib
- GET /api/preci/tools/assemblies
- GET /api/preci/machines
- GET /api/preci/tools/slots
