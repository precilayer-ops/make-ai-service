# PIPL Commercial & Quoting Policy Overrides

* **Operating Entity:** **Precilayer India Private Limited** (`organizationCurrency: INR`, symbol `₹`, invoice prefix `PKPL`).
* **Instant Auto-Quote Ceiling (`PIPL` in `commanController.js`):** Hides auto-price (`isPriceHide = true`) whenever parts count `> 10`, total batch weight `> 20 kg`, total quote price `>= 2,000`, or any line qty `>= 10`.
* **PIPL Extended Tolerance Multipliers (`cnc_tolerances`):**
  * `Fine Tolerance ISO 2768`: **+15%**
  * `Medium Tolerance ISO2768 MK`: **+10%**
  * `ASME Y14.5M`: **+10%**
* **Active ERP Quotation Note Templates (`quotationnotetemplates`, `isActive: true`):**
  * **Payment Terms:** **50% advance & 50% against proof of delivery** across CNC Machining, Sheet Metal Fabrication, and Injection Moulding templates (unless mutually agreed otherwise for tooling/production).
  * **CNC & Sheet Metal Scope:** Detailed DFM review shared upon order confirmation; critical GD&T and finishes governed by approved technical drawings.
  * **Injection Moulding:** DFM shared prior to tooling approval; initial T1 samples submitted for customer approval prior to mass production.
