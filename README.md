# Beethoven 5 — Single-Stage Micro Gas Turbine (~40 N Class)

**Status:** First-pass parametric concept CAD model & purchasable BOM ("Design to the Shelf").  
**Disclaimer:** This model is a first-pass packaging and dimensional concept only. It is **NOT** structurally, thermally, aerodynamically, or rotordynamically validated. Do not machine or run hardware without completing CFD (rotating & stationary domains), FEA (burst/creep/thermal), rotordynamic critical-speed analysis, X-ray inspection of cast hot-section parts, and dynamic rotor balancing.

---

![Beethoven 5 half-section cutaway](beethoven5_half_section_render.png)

*Half-section cutaway of the Beethoven 5 assembly. Files: [`step/beethoven5_half_section.step`](step/beethoven5_half_section.step), [`stl/beethoven5_half_section.stl`](stl/beethoven5_half_section.stl).*

## Launch starter (concept)

![Beethoven 5 launch starter concept diagram](starter/beethoven5_starter_diagram.png)

*Concept diagram of the launch starter. PDF: [`starter/beethoven5_starter_diagram.pdf`](starter/beethoven5_starter_diagram.pdf).*

## 1. Design Philosophy & Fixed Envelope

Built around purchasable off-the-shelf anchor components rather than scaling an existing engine:

| Parameter | Value | Driven By |
|---|---|---|
| **Overall Outer Diameter** | **76.2 mm** (3.0" standard SS321 tube) | Matches Wren 44 (75 mm) class |
| **Overall Length** | **185.4 mm** (bellmouth lip to nozzle exit) | Between KingTech K45 (158 mm) & Wren 44 (215 mm) |
| **Turbine Wheel (Anchor)** | **Ø54.0 mm** tip OD (with matching NGV) | AliExpress Bhfr012 54 mm wheel + NGV set |
| **Compressor Wheel (Anchor)** | **Ø40.0 mm inducer / Ø52.0 mm exducer** | TurboSystems 40/52 mm billet wheel (€29, 6+6 split) |
| **Bearings (Anchor)** | **GRW D608/602839** (8 × 22 × 7 mm, ×2) | Principle Engineering UK (£77 ea); 65.5 mm C2C span |
| **Main Shaft Journals** | **Ø8.0 mm** bearings / **Ø4.0 mm** comp / **Ø6.0 mm** turb | Keyed to GRW 608 + TurboSystems wheel + assumed turbine bore |
| **Target Thrust / PR** | **~40 N** @ ~195,000–220,000 rpm, PR ~1.7–1.9 | KingTech K45 / Wren 44 benchmark |

---

## 2. Files in `/workspace/beethoven5/`

- `params.py` — Single source of truth for every dimension (purchased anchors + derived custom geometry). Edit one parameter here and re-run `build_cad.py` to regenerate the entire engine.
- `build_cad.py` — Parametric CadQuery assembly generator (24 modeled parts: 16 custom + 8 purchased envelopes).
- `render_views.py` — Generates the 2D section view and 3D cutaway/exploded renders directly from the exported STL meshes.
- `step/beethoven5_assembly.step` — Full colored 3D STEP assembly.
- `step/01_*.step` … `24_*.step` — Individual STEP files for all 16 custom-machined / fabricated parts.
- `stl/` — Individual STL meshes for all 24 parts + `beethoven5_assembly.stl`.
- `beethoven5_section.png` — True 2D axial section view (`Y = 0`) with dimensions and callouts.
- `beethoven5_iso_exploded.png` — 3D shaded cutaway isometric and axially exploded assembly views.
- `bom.csv` — Complete 32-line BOM (purchased core parts, standard hardware, ancillaries, and custom parts with materials and URLs).

---

## 3. Open Assumptions & Seller Confirmations Required Before Machining

The following dimensions are **NOT published** on the vendor listings and are parameterized as assumptions in `params.py`. **Confirm every item below with the seller (or measure the physical part in hand) before machining any mating custom part:**

1. **AliExpress 54 mm Turbine Wheel + Matching NGV** (`https://www.aliexpress.com/i/1005011681556004.html`):
   - **Alloy verification:** Listing does not explicitly state Inconel 713C. Confirm material cert / alloy grade and whether the rotor is X-ray inspected and dynamically balanced.
   - **Exact geometry to confirm:**
     - `turb_hub_d` (assumed `34.0 mm`) and blade height (assumed `10.0 mm`)
     - `turb_bore_d` (assumed `6.0 mm`) — directly drives main shaft rear journal and M6 Inconel 718 turbine nut
     - `turb_axial_len` (assumed `14.0 mm`) and `turb_blade_count` (assumed `12`)
     - `ngv_flange_od` (assumed `73.8 mm` to pilot inside 74.0 mm casing ID), `ngv_outer_shroud_d` (assumed `54.8 mm`), `ngv_inner_shroud_d` (assumed `34.0 mm`), `ngv_axial_len` (assumed `16.0 mm`), `ngv_vane_count` (assumed `15`).
   - **Backup if unavailable or unverified:** YiLi Casting custom 713C investment casting (~$50/pc, MOQ 2, `https://turbineblade.en.made-in-china.com/product/ZSXQAvMGXnRK/China-Kj66-RC-Turbo-Jet-Engine-Parts-Turbine-Wheel-NGV-Compressor-Wheel.html`) + third-party X-ray and dynamic balancing.

2. **TurboSystems 40/52 mm Billet Compressor Wheel** (`https://www.turbosystems.info/product-page/billet-compressor-wheel-for-hybrid-turbocharger-40-52mm`):
   - Published shaft bore is **4.0 mm**. At 195,000–220,000 rpm, a 4 mm cantilevered compressor journal may have low bending stiffness; check rotordynamic critical speeds and consider precision-reaming the wheel bore to 5.0–6.0 mm (or sourcing a 5.08 mm bore wheel such as Kinugawa GT1852V when back in stock).
   - Confirm exact shroud contour profile (spline/arc) and hub nose diameter (assumed `12.0 mm`) before CNC-machining the Al 7075-T6 compressor shroud (`02_compressor_housing`).

3. **FADEC ECU & Fuel System:**
   - Xicoy FADEC V-10 is discontinued at Turbine Solutions and MiniJets FADEC ($275) is currently out of stock. Confirm an available universal micro-turbine ECU (or open-source/custom ECU) before ordering the fuel pump and solenoids.
   - Do **not** buy the AeroPanda Xicoy X45/X60 digital pump ($182) — it is locked exclusively to Xicoy factory engines.

4. **Dynamic Balancing & X-Ray Inspection:**
   - Budget an additional **$150–$300** for professional high-speed dynamic balancing of the rotating assembly (shaft + compressor wheel + turbine wheel + nuts) and X-ray inspection of the cast turbine wheel if not certified by the seller.
