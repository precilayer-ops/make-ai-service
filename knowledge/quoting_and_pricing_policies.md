# Company Quoting, Commercial & Pricing Policies

> **Source Basis:** Verified against `commanController.js`, `Terms.js`, and ERP MongoDB masters (`cnc_machines`, `cnc_surface_finishes`, `cnc_heat_treatments`, `cnc_tolerances`, `cnc_certifications`, `certifications`, `quotationnotetemplates`).  
> **Rule for AI:** Quote exact master rates, review gates, and contractual clauses below. Where a commercial policy item is marked `[PENDING FINANCE/SALES VERIFICATION]`, state clearly that it is pending formal confirmation rather than guessing.

---

## 1. Instant Auto-Quote Ceilings & Manual Review Gates

Instant online pricing (`cnc_part_show_cost` / `isPriceHide` in `commanController.js`) is shown automatically **only** when all order-level and part-level rules pass:

* **Order-Level Auto-Quote Limits (`PIPL` & `NDCS`):**
  * Maximum line items per instant quote: **10 parts** (`partsData.length <= 10`)
  * Maximum total batch weight: **20 kg** (`totalWeightOfPartsData <= 20`)
  * Maximum instant total quotation value: **< 2,000** (system quoting currency baseline; `_8xParts` ceiling is `< 5,000` and max qty `< 100`)
  * Maximum instant line-item quantity (`PIPL` & `NDCS`): **< 10 pcs** per part (`>= 10 pcs` or `> 100 pcs` hides instant price and triggers manual Engineering Review)
  * Supported instant processes: **CNC Machining (`1`)** and **3D Printing (`2`)**. **Sheet Metal (`>= 3`)** and **Injection Moulding** always trigger Engineering Review.
* **Part-Level Review Triggers:**
  * Unrecognized B-Rep features, assembly files, or dimensions exceeding `CNC_MILLING` (`600 × 300 × 500 mm`) / `CNC_LATHE` (`Ø200 × 1000 mm`) / `15 kg` part weight.
  * Minimum hole diameter `< 2 mm`.
  * Tight / custom tolerances (`Fine - ISO2768` or `Ω Tolerances (as per 2D print)`) requiring a **2D technical drawing**.
  * Any selected item with `review_required == true` (15 specialty metals/carbides, 7 specialty coatings such as DLC/PVD/Gold/Ceramic/Chromate/Teflon/Thermal Spray, and `CMM Report`).

---

## 2. Workshop Costing Rates, Lot Minimums & Tolerance Factors

* **CNC Machine Rates (`cnc_machines`):**
  * **CNC Milling:** Shop rate **120/hr (Standard Tier 2)** / **100/hr (Economy Tier 3)**; min programming **50 (Std) / 30 (Econ)** + **3 / 2 per feature**; min setup **10 (Std) / 7.5 (Econ)** + **5 / 2.5 per feature**; tapping **50 (Rapid) / 5 (Std) / 2 (Econ) per thread**.
* **Tolerance Machining Multipliers (`cnc_tolerances`, applied to roughing + finishing cost):**
  * `Fine - ISO2768`: **+20%** (2D drawing required)
  * `Fine Tolerance ISO 2768` (PIPL): **+15%**
  * `Medium Tolerance ISO2768 MK` / `ASME Y14.5M` (PIPL): **+10%**
  * `Medium - ISO2768` / `Not Applicable`: **+1%**
* **Surface Finish & Heat Treatment Lot Minimum Charges (`cnc_sf_min_cost2`, amortized across line qty):**
  * **0:** As Machined, As Supplied | **30:** Brushed, Buffing, Polishing | **40:** Bead Blast | **50:** Clear Lacquering, Chromate, Grit Polish, Zinc Plating | **60:** Anodized Type II, Anodized Clear, Black Oxide, Passivation, Powder Coated, Tin Plating | **80:** Anodized Type III Hardcoat, Electropolish, Nickel Plating, All active Heat Treatments | **100:** Chrome Plating | **150:** Electroless Nickel Plating, Teflon Coating | **180:** Thermal Spraying | **250:** Ceramic Coatings | **300:** PVD/CVD Coating | **400:** Silver Plating | **800:** Gold Plating, DLC.
* **MOQ / Minimum Order Value (MOV) & Bulk Tier Discounts:** `[PENDING FINANCE/SALES VERIFICATION]` (`bulkpricings` catalog table currently contains `0` active rows).
* **Target Margin Floors & Discount Approval Matrix:** `[PENDING FINANCE/SALES VERIFICATION]` (CAD analytical estimator uses **25%** default gross margin baseline unless overridden).

---

## 3. Quality Documentation & Certification Fees

| Certification / Report | CNC Fee (`cnc_certifications`) | 3D Fee (`certifications`) | Billing Basis | Engineering Review |
| :--- | :---: | :---: | :--- | :---: |
| **Certificate of Conformance (CoC)** | **100** | **10** | Per order | No |
| **Material Specifications Sheet (MSS)** | **100** | **10** | Per line item | No |
| **Dimensional Inspection Report (DIR)** | **250** | **20** | Per line item | No |
| **CMM Report** | Quoted manually | N/A | Per line item | **Yes (`review_required`)** |

---

## 4. Commercial Terms, Drawings Precedence & Claims (`Terms.js` + Quote Templates)

* **Payment Terms:** Active ERP quotation note templates specify **50% advance and 50% against proof of delivery** (tooling payable prior to order acceptance per Section 5.3). For approved credit accounts under General Terms of Sale Section 5.1, invoices are payable within **30 days** from invoice date; overdue balances accrue **2% per month** interest (or max permitted by law, Section 5.7).
* **Cancellation Policy (Section 2.7):** Custom made-to-order parts **cannot be cancelled or terminated once in production**.
* **Drawing & Spec Precedence (Sections 1.3 & 6.2):** Written quote specifications take precedence over general terms; during production, **2D technical drawings govern tolerances and threads**, while **3D CAD data governs nominal geometry**.
* **Export Control Compliance (Section 6.6):** **ITAR**, **EAR beyond EAR99**, and **US Dual-Use** controlled designs are strictly prohibited.
* **Inspection & Defect Claim Window (Sections 8.4–8.5):** Buyers must inspect deliveries and report missing, wrong, defective, or damaged parts in writing within **7 working days** of delivery (and return parts within **10 working days** if requested).
* **DFM Delivery:** Detailed DFM / DFAM review is provided after order confirmation (and prior to tooling approval for Injection Moulding).
* **Quotation Validity Window & Incoterms:** `[PENDING FINANCE/SALES VERIFICATION: exact quote expiry days and Ex-Works / DDP / FOB wording]` (shipping charges per `shipping_rates` weight slabs are prepaid & added to invoice unless agreed otherwise).
