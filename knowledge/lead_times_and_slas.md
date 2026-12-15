# Company Lead Times & Expedite SLAs

> **Source Basis:** Verified against ERP MongoDB master collections (`cnc_materials`, `cnc_surface_finishes`, `cnc_heat_treatments`, `threedleadtimes`, `shipping_rates`, `cnc_machines`) and ERP quoting rules (`commanController.js`, `PricingOptions.jsx`).  
> **Calculation Rule:** Customer delivery date is computed in **business days** (excluding Saturday and Sunday) as `mfg_lead_time + shipping_transit_days`. Orders exceeding auto-quote limits or flagged for review (`review_required`) require manual Engineering scheduling.

---

## 1. Speed Tiers & CNC Machining Base Lead Times (Business Days)

Platform quoting exposes three delivery speed tiers (`selectedShipMethod`):
1. **Rapid (Tier 1):** Express manufacturing where supported by stock/grade.
2. **Standard (Tier 2):** Default production turnaround.
3. **Economy (Tier 3):** Extended economy scheduling.

| Material Group / Process (Verified Catalog) | Rapid (Tier 1) | Standard (Tier 2) | Economy (Tier 3) | Notes / Operational Gate |
| :--- | :---: | :---: | :---: | :--- |
| **CNC — Aluminum `AL 6061-T6`** | **3 days** | **5 days** | **7 days** | Fastest stocked billet turnaround |
| **CNC — Aluminum `AL 6061` / `AL 2014`** | **3–4 days** | **5–7 days** | **7–10 days** | `AL 6061`: 3/7/10; `AL 2014`: 4/5/7 |
| **CNC — Standard Steels, Stainless & Brass** (42+ grades, e.g., `SS 305`, `Brass C464`) | **10 days** | **17 days** | **22 days** | `SS 304` lists `2 days` Rapid in PIPL (`17/22` Std/Econ) |
| **CNC — Specialty / Tool Steels / Delrin** (`AL 7075`, `Tool Steel D2/O2`, `Carbide`, `Delrin White`) | Manual review | **17 days** | **22 days** | Rapid unavailable automatically; Carbide grades trigger review |
| **CNC — Plastics & Unscheduled Grades** (`PEEK`, `Nylon PA6`, `PTFE`, `PMMA`) | Manual review | Manual review | Manual review | Scheduled after Engineering Review (`25–30 days` template baseline where applicable) |
| **3D Printing — `Standard` Finish** (`0–300 cm³` / `301–1500 cm³`) | **4–7 days** / **7–10 days** | **6–10 days** / **10–13 days** | **8–13 days** / **15–16 days** | Tiered by bounding/part volume (`cm³`) |
| **3D Printing — `Painted` Finish** (`0–2000 cm³` / `2001–5000 cm³`) | **7 days** / **8 days** | **9 days** / **11 days** | **11 days** / **13 days** | Other 3D finishes (`Polished`, `Graphite Blasted`, `Custom`) require review |
| **Sheet Metal Fabrication / Injection Moulding** | Manual review | Manual review | Manual review | Processes `selectedProcess >= 3` hide auto-price & lead time for Engineering Review |

---

## 2. Post-Processing, Finishing & Heat Treatment Add-On Days

Add these business days on top of base CNC machining turnaround (per `cnc_surface_finishes` & `cnc_heat_treatments`):

| Secondary Process | Rapid Add-On | Standard Add-On | Economy Add-On | Review Gate |
| :--- | :---: | :---: | :---: | :--- |
| **As Machined / As Supplied** | +0 days | +0 days | +0 days | Auto |
| **Brushed / Buffing** | Manual | **+4 days** | **+5 days** | Auto |
| **Bead Blast** | `+3 days` (PIPL) | **+5 days** | **+7 days** | Auto |
| **Polishing / Clear Lacquering** | Manual | **+5 days** | **+7 days** | Auto |
| **Passivation / Tin Plating / Zinc Plating** | `+3 days` Tin (PIPL) | **+6 days** | **+8 days** | Auto |
| **Chromate Conversion Coating** | Manual | **+6 days** | **+8 days** | Review required |
| **Anodized Type II (Matte)** | `+5 days` (PIPL) | **+7 days** | **+10 days** | Auto |
| **Anodized Clear / Type III Hardcoat / Black Oxide / Electropolish / Nickel Plating** | Manual | **+7 days** | **+10 days** | Auto |
| **Chrome Plating / Powder Coated** | Manual | **+8 days** | **+10 days** | Auto |
| **Teflon Coating** | Manual | **+9 days** | **+12 days** | Review required |
| **Silver Plating / Thermal Spraying** | Manual | **+12 days** | **+15 days** | Review required |
| **Ceramic Coatings / Gold Plating** | Manual | **+14 days** | **+18 days** | Review required |
| **Electroless Nickel Plating (ENP)** | Manual | **+16 days** | **+20 days** | Auto |
| **PVD / CVD / Diamond Compound (DLC)** | Manual | **+16 days** | **+20 days** | Review required |
| **Heat Treatment — Normal Full Hardening** | Manual | **+2 days** | **+2 days** | Auto |
| **Heat Treatment — Case Harden / Induction / Temper / Nitriding / Annealing** | `+5 days` Annealing (PIPL) | **+3 days** | **+3 days** | Auto |

---

## 3. Shipping Transit Zones, Machine Envelopes & Review Gates

* **Shipping Transit Add-On (`shipping_rates`, `0–20 kg` in `0.5 kg` brackets):**
  * **Zone 1 (US):** **+1 business day** (`$20–$40` base slab)
  * **Zone 2 (EU / UK):** **+2 business days** (`30–130` base slab)
  * **Zone 3 (IN / MY / CH):** **+3 business days** (`30–170` base slab)
* **CNC Machine Envelopes (`cnc_machines`):**
  * **CNC Milling:** Max `600 × 300 × 500 mm`, max part weight `15 kg`.
  * **CNC Turning Lathe:** Max length `1000 mm`, max diameter `200 mm`, max part weight `15 kg`.
* **Engineering Review Triggers (`commanController.js`):** Parts exceeding machine envelopes, `hole_diameter < 2 mm`, assembly uploads, unrecognized B-Rep features, `Fine - ISO2768` or custom `2D print` tolerances (`2D drawing required`), or `CMM Report` inspection selection require manual engineering sign-off before Rapid/Standard delivery promises.
* **Daily Order Confirmation Cutoff Time:** `[PENDING OPS VERIFICATION: daily cutoff time IST / EST / CET for same-day T+0 scheduling]`
