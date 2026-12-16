# Make AI Service - Manufacturing, DFM & GD&T Standards

This document establishes the manufacturing specifications, 3D CAD quoting heuristics, and GD&T conventions used for instant part estimation and engineering advisory.

---

## 1. Supported CNC Materials & Baseline Properties

| Material Family | Common Alloy / Grade | Density ($\text{g/cm}^3$) | Machinability Rating | Typical Raw Cost Base |
| :--- | :--- | :---: | :---: | :---: |
| **Aluminum** | 6061-T6 (General purpose) | $2.70$ | High (100%) | Baseline ($1.0\times$) |
| **Aluminum** | 7075-T6 (High-strength aerospace) | $2.81$ | Moderate (70%) | $1.4\times$ |
| **Stainless Steel** | 304 (Corrosion resistant) | $8.00$ | Moderate (45%) | $1.8\times$ |
| **Stainless Steel** | 316L (Marine / Medical grade) | $8.00$ | Lower (36%) | $2.2\times$ |
| **Mild / Alloy Steel** | 1018 / 4140 (Structural / Shafts) | $7.85$ | Good (65%) | $0.9\times$ |
| **Engineering Plastics**| POM / Delrin / Acetal | $1.41$ | Very High (120%)| $1.1\times$ |
| **Engineering Plastics**| PEEK (High-temp performance) | $1.32$ | Moderate (60%) | $6.5\times$ |
| **Brass / Copper** | C360 Brass / C101 Copper | $8.50$ | Very High (100%)| $1.9\times$ |

---

## 2. Standard CNC Tolerances (ISO 2768-m)

Unless tighter tolerances are specified on a 2D technical drawing:
* **Linear Dimensions:**
  * $0.5\text{ to }3\text{ mm}$: $\pm 0.1\text{ mm}$
  * $3\text{ to }6\text{ mm}$: $\pm 0.1\text{ mm}$
  * $6\text{ to }30\text{ mm}$: $\pm 0.2\text{ mm}$
  * $30\text{ to }120\text{ mm}$: $\pm 0.3\text{ mm}$
  * $120\text{ to }400\text{ mm}$: $\pm 0.5\text{ mm}$
* **Precision CNC Machining:** Standard precision achievable is $\pm 0.025\text{ mm}$ ($\pm 0.001\text{ in}$) on milled features and $\pm 0.012\text{ mm}$ on turned diameters.

---

## 3. Surface Finishes & Post-Processing

* **As-Machined (Standard):** Typical Ra $3.2\text{ }\mu\text{m}$ ($125\text{ }\mu\text{in}$) with visible tool marks.
* **Smooth Machined:** Ra $1.6\text{ }\mu\text{m}$ ($63\text{ }\mu\text{in}$).
* **Bead Blast:** Satin uniform matte appearance, removes minor tool passes.
* **Anodize Type II (Sulfuric):** Corrosion resistance + aesthetic color dyeing (clear, black, blue, red). Thickness $10\text{ to }25\text{ }\mu\text{m}$.
* **Anodize Type III (Hardcoat):** Wear resistance and electrical insulation. Thickness $25\text{ to }50\text{ }\mu\text{m}$.
* **Passivation:** Chemical dissolution of free iron on stainless steel surfaces per ASTM A967.
* **Electroless Nickel (ENP):** Uniform corrosion and hardness coating for complex internal cavities.

---

## 4. GD&T Feature Control Frame Formatting

Feature Control Frames must be formatted cleanly in monospaced code blocks or standard markdown tables:

```text
[ Feature | Tolerance [Modifier] | Datum A | Datum B | Datum C ]
```

### Examples:
* **Surface Flatness:**
```text
[ ⏥ | 0.05 ]
```
* **True Position with Maximum Material Condition (MMC):**
```text
[ ⌖ | ⌀ 0.10 Ⓜ | A | B | C ]
```
* **Perpendicularity to Primary Datum:**
```text
[ ⟂ | 0.02 | A ]
```
* **Concentricity / Coaxiality:**
```text
[ ◎ | 0.03 | A-B ]
```

---

## 5. Output Formatting & Physical Unit Standards

* **Bounding Box & Part Dimensions:** Always format as clean plain text: `45 mm × 30 mm × 15 mm` (using standard `×`, never LaTeX `$45\text{ mm}$`).
* **Weights & Masses:** Always format as clean plain text: `35.7 grams` or `35.7 g` (never `$35.7\text{ grams}$`).
* **Cycle Times:** Always format as clean plain text: `0.77 minutes`, `4.20 minutes`, `6.47 minutes` (never `$0.77\text{ minutes}$`).
* **Tolerances & Thicknesses:** Clean plain text: `± 0.05 mm`, `2.0 mm`.
* **Prices:** Plain text currency: `$80/hr`, `$27.65/pc`, `$1,382.50`.
* **Strict Rule:** Never wrap dimensions, weights, cycle times, or physical units in LaTeX `$ ... $`.
