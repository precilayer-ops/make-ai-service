# Platform Manufacturing Intelligence, Process Masters & Industry Glossary

This document serves as the master engineering encyclopedia for Make AI Service, detailing supported processes, 131+ platform materials, 28 surface finishes, DFM guidelines, inspection protocols, and industry jargon.

---

## 1. Supported Manufacturing Processes

### A. CNC Machining
* **3-Axis CNC Milling:** Ideal for prismatic components, flat surfaces, shallow cavities, mounting brackets, and manifolds machined from top/bottom.
* **4-Axis CNC Milling (Rotary Table / Trunnion):** Continuous rotation around the X or A axis, ideal for off-axis hole drilling, radial slots on cylinders, and helical cams.
* **5-Axis Simultaneous & Positional (3+2) Milling:** Machining complex sculpted surfaces, impellers, turbine blades, deep pockets, and undercut geometries in a single setup, minimizing fixture error and stack-up tolerance.
* **CNC Turning (Lathe):** High-speed rotation of cylindrical billets against cutting tools for shafts, bushings, flanges, stepped diameters, and external/internal threading.
* **Live-Tooling Mill-Turn & Swiss Machining:** Turning centers equipped with driven milling spindles for cross-drilling, hex flats, and keyways; Swiss-type lathes for miniature precision medical/aerospace pins with guide bushings.
* **Electrical Discharge Machining (EDM):**
  * **Wire EDM:** Precision electrical spark erosion using brass wire for hardened alloys, sharp internal corners (zero radius), extrusion dies, and keyways down to $\pm 0.005\text{ mm}$.
  * **Sinker / Die-Sinking EDM:** Shaped copper/graphite electrode eroded into cavities for injection molds and blind non-circular pockets.
* **Surface & Cylindrical Grinding:** Abrasive stone grinding for mirror finishes (Ra $< 0.4\text{ }\mu\text{m}$) and ultra-tight shaft/bearing fit tolerances ($\pm 0.002\text{ mm}$).

### B. Sheet Metal Fabrication
* **Laser Cutting:** Fiber laser (1 kW – 12 kW) and $\text{CO}_2$ laser for sheet profiles in steel, stainless, and aluminum up to 25 mm thickness with minimal kerf width ($0.2\text{ mm}$).
* **CNC Turret Punching:** High-speed mechanical punching for louvers, knockouts, countersinks, and repetitive hole grids.
* **Press Brake Bending:** Air bending, bottoming, and coining using V-dies; governed by K-factor ($K = t/T$), bend deduction (BD), and minimum bend radius ($R \ge \text{material thickness}$).
* **Hardware Insertion:** Automated pneumatic/hydraulic insertion of self-clinching PEM fasteners (nuts, studs, standoffs, blind flush nuts).
* **Welding:** TIG (GTAW) for precision aesthetic seams on aluminum and stainless steel; MIG (GMAW) for structural steel assemblies.

### C. Additive Manufacturing (3D Printing)
* **Selective Laser Sintering (SLS):** High-strength functional nylon parts (PA12, PA12 Glass-Filled) without support structures.
* **Direct Metal Laser Sintering (DMLS / SLM):** Metal additive manufacturing for complex aerospace topology-optimized brackets (AlSi10Mg, Titanium Ti6Al4V, Inconel 718, Stainless 316L).
* **Stereolithography (SLA):** UV laser-cured liquid photopolymers for ultra-smooth appearance prototypes, visual mockups, and microfluidics.
* **Multi Jet Fusion (MJF):** HP infrared fusing agent process for dense, isotropic nylon mechanical components.

---

## 2. Platform Material Masters (131+ Catalog Materials)

### A. Aluminum Alloys
* **AL 6061-T6:** Most common general-purpose alloy; excellent machinability, high strength-to-weight ratio, great weldability, and superior anodizing responsiveness. Density: $2.70\text{ g/cm}^3$.
* **AL 7075-T6:** High-strength zinc-alloyed "aircraft aluminum"; yield strength comparable to mild steel (~500 MPa), excellent fatigue resistance, harder to anodize than 6061. Density: $2.81\text{ g/cm}^3$.
* **AL 2024-T3 / T4:** High-copper alloy with exceptional fatigue strength, primarily used in fuselage skins and tension members; poor corrosion resistance (often requires Alclad or chem-film). Density: $2.78\text{ g/cm}^3$.
* **AL 5052-H32:** High-magnesium sheet alloy; exceptional formability for sheet metal bending and superior saltwater marine corrosion resistance.

### B. Steels & Alloy Steels
* **Mild Steel 1018 / A36:** Low-carbon steel; easy to machine, weld, and case-harden; economical for mounting plates, baseplates, and structural framing. Density: $7.85\text{ g/cm}^3$.
* **Alloy Steel 4140 (Chromoly):** Medium carbon steel with chromium and molybdenum; high torsional toughness; readily heat-treated to 28–32 HRC (pre-hardened) or 50+ HRC.
* **Tool Steels (D2, O1, A2, H13):** High wear resistance and edge-retention; D2 for punching dies and shear blades; H13 for hot-work dies and plastic injection molds.

### C. Stainless Steels
* **SS 303:** Free-machining austenitic stainless alloyed with sulfur; highest machinability among stainless grades; ideal for high-volume threaded fittings and shafts; slightly lower corrosion resistance than 304.
* **SS 304 / 304L:** Standard 18/8 food and pharmaceutical grade austenitic stainless; excellent corrosion resistance, non-magnetic; prone to work-hardening during machining. Density: $7.93\text{ g/cm}^3$.
* **SS 316 / 316L:** Marine and medical grade with 2–3% molybdenum; superior resistance to chlorides, pitting, and acidic washdowns. Density: $8.00\text{ g/cm}^3$.
* **17-4 PH (630):** Precipitation-hardening martensitic stainless; combines 304-level corrosion resistance with very high tensile strength (up to 1300 MPa after H900/H1150 aging).

### D. Superalloys & Non-Ferrous
* **Titanium Grade 5 (Ti-6Al-4V):** The workhorse titanium alloy; biocompatible, extreme strength-to-weight ratio, operating temps up to 400°C; requires low cutting speeds, high torque, and rigid setups due to low thermal conductivity. Density: $4.43\text{ g/cm}^3$.
* **Inconel X750 & Inconel 718:** Nickel-chromium superalloys for jet engines and gas turbines; retains strength above 700°C; severe work-hardening, requires ceramic or carbide tooling. Density: $8.20\text{ g/cm}^3$.
* **Copper C110 (ETP):** 99.9% pure electrical copper; exceptional electrical and thermal conductivity (388 W/m·K); gummy to machine, requires sharp positive rake tools. Density: $8.92\text{ g/cm}^3$.
* **Brass C360 (Free Cutting):** Standard 100% machinability index baseline; creates crisp, broken chips; ideal for valves, gears, fittings, and aesthetic gold-like hardware. Density: $8.50\text{ g/cm}^3$.

### E. Engineering Plastics & Composites
* **Delrin / Acetal / POM-C:** High stiffness, low friction, dimensional stability in moisture; the gold standard for machined plastic gears, rollers, and bushings. Density: $1.41\text{ g/cm}^3$.
* **PEEK (Victrex 450G):** High-performance polyetheretherketone; autoclave-resistant, continuous operating temp to 250°C, chemical resistance; replaces metal in semiconductor and medical implants. Density: $1.32\text{ g/cm}^3$.
* **PTFE (Teflon / Bronze-filled PTFE):** Extreme chemical inertness and lowest coefficient of friction; soft and pliable, creep under load. Density: $2.18\text{ g/cm}^3$.
* **Garolite G-7 / G-10 / FR4:** Glass-epoxy laminate; electrical insulation and structural stiffness; abrasive dust during milling. Density: $1.90\text{ g/cm}^3$.

---

## 3. Platform Surface Finishes (28 Catalog Finishes)

1. **As-Machined:** Ra $3.2\text{ }\mu\text{m}$ ($125\text{ }\mu\text{in}$); tool marks visible; no secondary cost.
2. **Smooth Machined:** Ra $1.6\text{ }\mu\text{m}$ ($63\text{ }\mu\text{in}$) or Ra $0.8\text{ }\mu\text{m}$ for O-ring and gasket sealing surfaces.
3. **Bead Blast:** Uniform satin matte texture; masks tool paths; available in Glass Bead #8 (fine) or Aluminum Oxide #36 (coarse).
4. **Anodize Type II (MIL-A-8625 Type II):** Sulfuric acid bath producing $10\text{–}25\text{ }\mu\text{m}$ porous oxide layer for dye coloring (Clear, Black, Red, Blue, Gold); corrosion protection.
5. **Anodize Type III Hardcoat (MIL-A-8625 Type III):** Dense low-temperature acid bath creating $25\text{–}50\text{ }\mu\text{m}$ sapphire-hard layer ($60\text{–}70\text{ HRC}$); extreme abrasive wear resistance; dark grey/bronze natural color.
6. **Chemical Film / Alodine / SurTec 650 (MIL-DTL-5541):** Hexavalent/Trivalent chromate conversion coating; preserves electrical conductivity while providing corrosion resistance; primer for painting.
7. **Electroless Nickel Plating (ENP / MIL-C-26074):** Autocatalytic chemical reduction of nickel-phosphorus alloy; 100% uniform thickness on external and internal pockets; no edge buildup like electroplating.
8. **Passivation (ASTM A967 / AMS 2700):** Citric or nitric acid treatment to dissolve free iron from stainless steel surfaces, accelerating the formation of a passive chromium oxide protective barrier.
9. **Electropolishing (ASTM B912):** Reverse electrochemical bath removing micro-peaks; creates ultra-smooth specular mirror finish on stainless steel for pharmaceutical, food, and high-vacuum chambers.
10. **PVD / CVD Coatings (TiN, TiCN, AlTiN, DLC):** Physical/Chemical Vapor Deposition; Titanium Nitride (gold, high hardness 2400 HV), Diamond-Like Carbon (DLC, low friction $<0.1$, extreme wear protection).
11. **Powder Coating:** Electrostatic powder application baked at 200°C; thick ($50\text{–}100\text{ }\mu\text{m}$) durable exterior impact-resistant coating in custom RAL colors.
12. **Zinc Plating / Galvanizing:** Sacrificial anode coating on carbon steels with clear, yellow, or black hexavalent-free passivation.
13. **Black Oxide (MIL-DTL-13924):** Conversion coating on steel for optical non-reflective parts and minor rust protection when oiled; zero dimensional change ($<0.5\text{ }\mu\text{m}$).

---

## 4. DFM (Design for Manufacturability) Golden Rules

* **Internal Pocket Corners (Corner Radii):**
  * Round CNC endmills cannot cut sharp 90° internal vertical corners. Always design corner radii $\ge 1/3 \times \text{pocket depth}$.
  * If a square mating part must fit into a pocket, specify **corner relief** (dog-bone or T-bone overcut).
* **Depth-to-Width Ratio:**
  * Maximum recommended pocket depth is $4\times \text{endmill diameter}$. Depths $> 6\times$ require long-reach tooling, causing tool deflection, chatter, and increased cycle time.
* **Minimum Wall Thickness:**
  * Aluminum alloys: $0.8\text{ mm}$ minimum (preferred $\ge 1.5\text{ mm}$ to prevent deflection).
  * Steels: $0.5\text{ mm}$ minimum.
  * Plastics (Delrin/PEEK): $1.5\text{ mm}$ minimum to avoid thermal warping.
* **Tapped Holes (Threads):**
  * Standard rule: Thread depth should not exceed $2.5\times \text{nominal diameter}$ (e.g., M6 thread depth should be $\le 15\text{ mm}$). Excess depth adds no holding strength and drastically increases tap breakage risk.
  * Always leave at least $1\times \text{diameter}$ unthreaded drill point clearance at the bottom of blind tapped holes.
* **Standard Tool Sizes:**
  * Design with standard fractional inch or metric tooling ($1, 2, 3, 4, 6, 8, 10, 12, 16, 20\text{ mm}$). Non-standard radii require custom ground form tools.

---

## 5. Manufacturing Industry Jargon & Acronyms

* **MRR (Material Removal Rate):** Volume of metal removed per minute ($Q = W \times D \times F$), measured in $\text{cm}^3/\text{min}$ or $\text{mm}^3/\text{min}$.
* **Chip Load / IPT:** Feed per tooth (inches per tooth or mm per tooth), determining tool life, cutting temperature, and surface finish.
* **Chatter:** Harmful self-excited regenerative vibration between cutting tool and workpiece, leaving ripple marks on surfaces.
* **Billet:** Solid raw block or bar of extruded metal from which a part is subtractively machined.
* **Stock Allowance:** Excess material ($1.5\text{ to }3\text{ mm}$ per side) factored into raw billet sizing for facing and squaring ops.
* **Workholding:** Fixturing method to clamp workpiece rigidly against cutting forces (Kurt vise, soft jaws, vacuum chuck, 5-axis dovetail fixture, tombstone).
* **Datum:** Statistically and geometrically exact reference plane, point, or axis (Datum A, B, C per ASME Y14.5) from which part dimensions are measured.
* **Feature Control Frame (FCF):** Rectangular frame containing geometric characteristic symbol, tolerance value, material condition modifier ($\text{Ⓜ}$, $\text{Ⓛ}$), and datum references.
* **CMM (Coordinate Measuring Machine):** High-precision inspection machine using touch probes or optical lasers to verify 3D coordinates against CAD nominals.
* **FAI (First Article Inspection per AS9102):** Exhaustive dimensional inspection verifying every single ballooned callout on the engineering drawing for the first production run.
* **CoC (Certificate of Conformance):** Formal legal document signed by the quality manager certifying the manufactured batch meets all purchase order, drawing, and material specifications.
* **MTR / MTC (Mill Test Report / Certificate per EN 10204 3.1):** Certified chemical assay and mechanical properties test record issued by the raw metal foundry.
* **DIR (Dimensional Inspection Report):** Recorded measurement values of critical dimensions taken during final inspection.
* **OEE (Overall Equipment Effectiveness):** Manufacturing productivity metric: $\text{OEE} = \text{Availability} \times \text{Performance} \times \text{Quality}$.
* **Scrap Rate:** Percentage of parts rejected at machining or QA due to tool wear, operator error, or dimensional non-conformance.
* **Kerf:** Width of material vaporized or eroded away during laser cutting, plasma cutting, or wire EDM.
* **K-Factor:** Ratio of neutral axis location to sheet metal thickness during bending; critical for flat pattern unfolding.
