# Beethoven 5

**Small jet power for American drones, designed here, built from parts you can buy.**

![Beethoven 5 half-section cutaway](images/half_section_cutaway.png)

Beethoven 5 is a first-pass parametric concept by Colton Sullivan ([@Colton_Rush](https://x.com/Colton_Rush)). Instead of scaling down an existing engine, it is designed to the shelf: the turbine wheel and guide vanes, compressor wheel, and bearings are off-the-shelf parts, and every custom part is sized around them.

## Why it matters

American drones need American-made jet engines. A drone is only as independent as its engine, and small jet engines are the part that is hardest to design, hardest to make, and easiest to lose control of in the supply chain. Beethoven 5 is a step toward an engine that is designed, understood, and eventually built at home, from the drawings and the parameter file to the last bolt.

It starts honest. Today the turbine wheel and guide vanes in the parts list come from an overseas seller, because that is what can be bought right now. Every custom part is open and parametric, drawn so an American shop can machine it once the design is validated, and each purchased part is a slot that a U.S.-made part can fill next.

## A product line for Boom

I'm Colton Sullivan, and I can bring this engine to Boom Supersonic ([@BoomSupersonic](https://x.com/BoomSupersonic)) as a new product. I want to start a line of single-stage micro turbine jet engines at Boom, built on Beethoven 5, to power the drone defense of our nation.

| Diameter | Length | Target thrust | Speed | Pressure ratio |
|:-:|:-:|:-:|:-:|:-:|
| **76.2 mm** | **185.4 mm** | **~40 N** | **~195,000 to 220,000 rpm** | **~1.7 to 1.9** |

Part of the Beethoven family: [Beethoven No. 8](https://github.com/RushGrok/JetEngineDesignProjectOpenSource), a five-stage variable-stator turbojet, and [Beethoven 11](https://github.com/RushGrok/Beethoven-11), a Mach 2 engine study.

> [!WARNING]
> This is a packaging and dimensional concept only. It is not structurally, thermally, aerodynamically, or rotordynamically validated. Do not machine or run hardware without CFD, FEA, rotordynamic critical-speed analysis, X-ray inspection of cast hot-section parts, and dynamic rotor balancing.

## Gallery

<table>
<tr>
<td align="center" width="50%"><img src="images/axial_section.png" alt="Axial section"><br><b>Axial section</b><br>True 2D section at Y = 0, with dimensions and callouts.</td>
<td align="center" width="50%"><img src="images/iso_exploded.png" alt="Isometric cutaway and exploded view"><br><b>Cutaway and exploded view</b><br>Shaded cutaway and the parts spread along the axis.</td>
</tr>
<tr>
<td align="center"><img src="images/half_section_cutaway.png" alt="Half-section cutaway"><br><b>Half-section cutaway</b><br>Full assembly cut in half to show the inside.</td>
<td align="center"><img src="images/launch_starter_diagram.png" alt="Launch starter concept"><br><b>Launch starter (concept)</b><br>Concept diagram. <a href="docs/launch_starter_diagram.pdf">PDF</a>.</td>
</tr>
</table>

## Design envelope

| Parameter | Value | Driven By |
|

## 3D models

- [Full assembly STL](cad/stl/beethoven5_assembly.stl) opens in GitHub's 3D viewer. [STEP](cad/step/beethoven5_assembly.step).
- [Half-section STL](cad/stl/beethoven5_half_section.stl) and [STEP](cad/step/beethoven5_half_section.step).
- All 24 parts as STL in [`cad/stl`](cad/stl/), numbered to match the parts list. The 16 custom parts are also in STEP in [`cad/step`](cad/step/).

## Parts list

Estimated total of listed line items: about $1,644. Full details, key dimensions, and notes are in [`docs/bom.csv`](docs/bom.csv).

| # | Part | Qty | Type | Material / spec | Est. line total |
|---|---|---|---|---|---|
| 1 | Intake Bellmouth | 1 | Custom | Al 6061-T6 | $15 |
| 2 | Compressor Housing (Shroud & Front Cover) | 1 | Custom | Al 7075-T6 | $30 |
| 3 | [Centrifugal Compressor Wheel](https://www.turbosystems.info/product-page/billet-compressor-wheel-for-hybrid-turbocharger-40-52mm) | 1 | Purchased | Billet Aluminum (6+6 split blade) | $32 |
| 4 | Diffuser Vane Ring | 1 | Custom | Al 7075-T6 | $35 |
| 5 | Compressor Spinner Nut | 1 | Custom | Alloy Steel (M4x0.7) | $5 |
| 6 | Main Shaft | 1 | Custom | 4340 or M50 High-Strength Steel | $25 |
| 7 | Shaft Tunnel (Bearing Housing) | 1 | Custom | 4140 Steel | $25 |
| 8 | [Front Bearing](https://principleeng.co.uk/product/model-jet-gas-turbine-bearing-d608-602839/) | 1 | Purchased | GRW D608/602839 Hybrid Ceramic (Si3N4) | $98 |
| 9 | [Rear Bearing](https://principleeng.co.uk/product/model-jet-gas-turbine-bearing-d608-602839/) | 1 | Purchased | GRW D608/602839 Hybrid Ceramic (Si3N4) | $98 |
| 10 | [Bearing Preload Wave Spring](https://www.mcmaster.com/) | 1 | Purchased | Spring Steel (22 mm OD wave spring) | $15 |
| 11 | Bearing Spacer Sleeve | 1 | Custom | Alloy Steel | $10 |
| 12 | [Combustor Outer Liner](https://www.surepure.com/Sheet-Foil-Ribbon-Strip-Alloy-625-Inconel-625-UNS-No.-N06625/a/2) | 1 | Custom | Inconel 625 (0.8 mm sheet) | $150 |
| 13 | Combustor Inner Liner | 1 | Custom | Inconel 625 (0.8 mm sheet) | $0 |
| 14 | Combustor Dome (End Plate) | 1 | Custom | Inconel 625 (0.8 mm sheet) | $0 |
| 15 | Fuel Manifold Ring | 1 | Custom | 316 Stainless Steel tube | $15 |
| 16 | Fuel Injectors (Vaporizer Tubes) | 6 | Custom | Inconel 625 seamless tube | $30 |
| 17 | [Glow Plug (Startup Igniter)](https://www.towerhobbies.com/product/os-engines-8-glow-plug-long-medium-air-car/OSMG2691.html) | 1 | Purchased | O.S. Engines #8 (OSMG2691) | $10 |
| 18 | [Fuel Inlet Fitting](https://dreamworksrc.com/product/festo-m5-4mm-threaded-straight-push-in/) | 1 | Purchased | Festo M5 to 4 mm Straight Push-In | $5 |
| 19 | Bearing Lube Line | 1 | Custom | 316 Stainless Steel capillary tube | $10 |
| 20 | [Nozzle Guide Vane (NGV) Ring](https://www.aliexpress.com/i/1005011681556004.html) | 1 | Purchased | Cast Superalloy (matched to 54mm rotor) | $0 |
| 21 | [Axial Turbine Wheel (54 mm)](https://www.aliexpress.com/i/1005011681556004.html) | 1 | Purchased | Cast 713C (material unstated on listing) | $240 |
| 22 | [Turbine Nut](https://www.onlinemetals.com/en/buy/nickel-round-bar-718) | 1 | Custom | Inconel 718 (M6) | $20 |
| 23 | Outer Casing | 1 | Custom | 321 Stainless Steel tube | $35 |
| 24 | Exhaust Nozzle & Inner Tailcone | 1 | Custom | Inconel 625 (0.8 mm sheet) | $0 |
| 25 | [Cold-Side Fasteners (Front Cover & Diffuser)](https://www.mcmaster.com/) | 8 | Purchased | A2-70 Stainless M3 SHCS | $8 |
| 26 | [Hot-Side Fasteners (NGV/Case & Exhaust)](https://www.mcmaster.com/) | 10 | Purchased | A286 High-Temp Alloy M3 Screws | $30 |
| 27 | [Cold-Side O-Rings](https://www1.mcmaster.com/9263K49/) | 2 | Purchased | Viton Fluoroelastomer | $10 |
| 28 | [Crush Washers (Fuel & Lube Fittings)](https://www.mcmaster.com/) | 2 | Purchased | Annealed Copper | $8 |
| 29 | [Fuel Pump (Ancillary)](https://www.turbinesolutions.co.uk/turbine-accessories?orderby=11&pagesize=36) | 1 | Purchased | Hausl ZP3R725F Micro Turbine Pump | $162 |
| 30 | [Starter Motor w/ Bendix (Ancillary)](https://www.turbinesolutions.co.uk/turbine-accessories?orderby=11&pagesize=36) | 1 | Purchased | Wren 44/45i Class Starter w/ Bendix | $96 |
| 31 | [Fuel & Gas Solenoid Valves (Ancillary)](https://www.turbinesolutions.co.uk/turbine-accessories?orderby=11&pagesize=36) | 2 | Purchased | Festo 3 mm Solenoid Valve | $152 |
| 32 | [FADEC ECU + RPM Sensor + EGT Probe (Ancillary)](https://www.minijetengine.com/collections/all) | 1 | Purchased | Universal Micro-Turbine FADEC (Xicoy V10 / MiniJets / DIY) | $275 |

## Known issues in the first-pass model

The half-section check found 17 places where parts overlap, listed in [`docs/half_section_interferences.json`](docs/half_section_interferences.json). The largest are the diffuser vane ring and shaft tunnel (1,037 mm³), the compressor wheel and shaft tunnel (851 mm³), and the compressor housing and outer casing (779 mm³). These need to be fixed before any part is made.

## Before machining: open assumptions

The following dimensions are **NOT published** on the vendor listings and are parameterized as assumptions in [`params.py`](cad/source/params.py). **Confirm every item below with the seller (or measure the physical part in hand) before machining any mating custom part:**

1. **AliExpress 54 mm Turbine Wheel + Matching NGV** ([listing](https://www.aliexpress.com/i/1005011681556004.html)):
   - **Alloy verification:** Listing does not explicitly state Inconel 713C. Confirm material cert / alloy grade and whether the rotor is X-ray inspected and dynamically balanced.
   - **Exact geometry to confirm:**
     - `turb_hub_d` (assumed `34.0 mm`) and blade height (assumed `10.0 mm`)
     - `turb_bore_d` (assumed `6.0 mm`) — directly drives main shaft rear journal and M6 Inconel 718 turbine nut
     - `turb_axial_len` (assumed `14.0 mm`) and `turb_blade_count` (assumed `12`)
     - `ngv_flange_od` (assumed `73.8 mm` to pilot inside 74.0 mm casing ID), `ngv_outer_shroud_d` (assumed `54.8 mm`), `ngv_inner_shroud_d` (assumed `34.0 mm`), `ngv_axial_len` (assumed `16.0 mm`), `ngv_vane_count` (assumed `15`).
   - **Backup if unavailable or unverified:** YiLi Casting custom 713C investment casting (~$50/pc, MOQ 2, [listing](https://turbineblade.en.made-in-china.com/product/ZSXQAvMGXnRK/China-Kj66-RC-Turbo-Jet-Engine-Parts-Turbine-Wheel-NGV-Compressor-Wheel.html)) + third-party X-ray and dynamic balancing.

2. **TurboSystems 40/52 mm Billet Compressor Wheel** ([listing](https://www.turbosystems.info/product-page/billet-compressor-wheel-for-hybrid-turbocharger-40-52mm)):
   - Published shaft bore is **4.0 mm**. At 195,000–220,000 rpm, a 4 mm cantilevered compressor journal may have low bending stiffness; check rotordynamic critical speeds and consider precision-reaming the wheel bore to 5.0–6.0 mm (or sourcing a 5.08 mm bore wheel such as Kinugawa GT1852V when back in stock).
   - Confirm exact shroud contour profile (spline/arc) and hub nose diameter (assumed `12.0 mm`) before CNC-machining the Al 7075-T6 compressor shroud ([`02_compressor_housing`](cad/step/02_compressor_housing.step)).

3. **FADEC ECU & Fuel System:**
   - Xicoy FADEC V-10 is discontinued at Turbine Solutions and MiniJets FADEC ($275) is currently out of stock. Confirm an available universal micro-turbine ECU (or open-source/custom ECU) before ordering the fuel pump and solenoids.
   - Do **not** buy the AeroPanda Xicoy X45/X60 digital pump ($182) — it is locked exclusively to Xicoy factory engines.

4. **Dynamic Balancing & X-Ray Inspection:**
   - Budget an additional **$150–$300** for professional high-speed dynamic balancing of the rotating assembly (shaft + compressor wheel + turbine wheel + nuts) and X-ray inspection of the cast turbine wheel if not certified by the seller.

## Repository layout

```
images/        renders and the starter diagram
cad/step/      STEP files: assembly, half section, and the 16 custom parts
cad/stl/       STL files: assembly, half section, and all 24 parts
cad/source/    parametric CadQuery source (params.py is the single source of truth) and render scripts
docs/          parts list, interference report, starter diagram PDF
```

The CadQuery scripts in `cad/source/` were written to run in a working folder and write their outputs there, so set the output folder at the top of each script before running it.

## License

MIT. See [LICENSE](LICENSE).
