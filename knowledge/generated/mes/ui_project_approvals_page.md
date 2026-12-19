# project-approvals-page screen (MES (shop floor))

User interface file `pages/project-approvals-page.tsx` in the MES (shop floor) application.

## project-approvals-page screen (MES (shop floor)) - buttons and actions

- **Open review** (handler `setSelectedId`): changes what is shown on the screen (selectedId)
- **View** (handler `setSelectedId`): changes what is shown on the screen (selectedId)
- **Back** (handler `setSelectedId`): changes what is shown on the screen (selectedId)
- **Download PDF** (handler `setPdfBusy`): changes what is shown on the screen (pdfBusy)
- **Reset approval flow** (handler `window.confirm`): calls PUT /api/preci/feasibility/:param/form
- **Cancel** (handler `setRouteDialogOpen`): changes what is shown on the screen (routeDialogOpen)
- **Approve &amp; send onward** (handler `setRouteDialogOpen`): calls POST /api/preci/feasibility/:param/approve

## project-approvals-page screen (MES (shop floor)) - fields and columns

- Process Capability = `processCapability`
- Material Capability / RM Availability = `materialCapability`
- Part Size fits Machine Envelope = `machineEnvelope`
- Machine Capacity for the Delivery Schedule = `machineCapacity`
- Tooling & Fixture Availability = `toolingAvailability`
- External Service / Outsourcing Required = `externalService`
- Resources (Men) = `resources`
- Instrument / Gauge Availability = `instrumentAvailability`
- CMM Capability for the Part = `cmmCapability`
- Drawing & Tolerance Clarity = `drawingClarity`
- Heat Treatment Required = `heatTreatmentRequired`
- Special Coatings Required = `specialCoatingsRequired`
- Material Test Certificate Required = `materialTestCertificate`
- Material NABL Certificate Required = `nablCertRequired`
- PPAP Process Required = `ppapRequired`
- FAIR Report Required = `fairReportRequired`
- Shipment Option = `shipmentOption`
- Incoterms = `incoterms`
- Part Size fits Standard Packing Boxes = `standardPacking`
- Special Packaging Requirements = `specialPackaging`
- New Technology / First-time Process = `newTechnology`
- Manpower Availability = `resourcesMen`
- Raw Material Supply Delay = `rmSupplyDelay`
- Machine Breakdown = `breakdown`
- Outsourced Supplier Delay = `subContractor`
- QA Engineer = `qa_engineer`

## project-approvals-page screen (MES (shop floor)) - data loaded

- GET /api/preci/feasibility
- GET /api/preci/project-codes/tracker
