# Beethoven 5

**American drones need American-made jet engines. This is one.**

![Beethoven 5 labeled cutaway](images/cutaway_github.png)

### [▶ Launch the simulator](https://rushgrok.github.io/Beethoven-5/)

[![Beethoven 5 simulator](images/simulator_screenshot.png)](https://rushgrok.github.io/Beethoven-5/)

A live, in-browser model of Beethoven 5 at its KJ66-class design point. Start the engine, move the power lever, and watch thrust, rpm, and station temperatures respond. Click the picture to open it.

Beethoven 5 is a 40 N class, single-stage micro gas turbine in the KJ66 family, designed in CAD by Colton Sullivan ([@Colton_Rush](https://x.com/Colton_Rush)). Every one of its 34 parts is modeled as its own solid, from the compressor impeller and 25-vane nozzle guide ring to the 27-blade turbine wheel and a 340-hole perforated nozzle liner, and the full assembly checks clean with zero part overlaps.

| Casing diameter | Length | Parts | Modeled mass | Overlaps |
|:-:|:-:|:-:|:-:|:-:|
| **124 mm** | **~197 mm** | **34** | **~2.6 kg** | **0 of 561 pairs** |

## Why it matters

A drone is only as independent as its engine. Small jet engines are the hardest part of a drone to design and the easiest part of the supply chain to lose. Beethoven 5 is a step toward a small turbine that is designed, understood, and built in America, with every drawing open and every part ready to be made by an American shop once the design is validated.

## A product line for Boom

I'm Colton Sullivan, and I can bring this engine to Boom Supersonic ([@BoomSupersonic](https://x.com/BoomSupersonic)) as a new product. I want to start a line of single-stage micro turbine jet engines at Boom, built on Beethoven 5, to power the drone defense of our nation.

Part of the Beethoven family: [Beethoven No. 8](https://github.com/RushGrok/JetEngineDesignProjectOpenSource), a five-stage variable-stator turbojet, and [Beethoven 11](https://github.com/RushGrok/Beethoven-11), a Mach 2 engine study.

> [!WARNING]
> Beethoven 5 is a CAD design that has not been built or run. It is not structurally, thermally, aerodynamically, or rotordynamically validated. Do not machine or run hardware without CFD, FEA, rotordynamic critical-speed analysis, X-ray inspection of cast hot-section parts, and dynamic rotor balancing.

## Gallery

| | |
|:-:|:-:|
| ![Full engine cutaway](images/hd_full_engine_cutaway.png)<br>Full engine cutaway | ![Compressor inlet close-up](images/hd_compressor_inlet_closeup.png)<br>Compressor inlet |
| ![Combustor section](images/hd_combustor_section.png)<br>Combustor section | ![Turbine stage close-up](images/hd_turbine_stage_closeup.png)<br>Turbine stage |
| ![Nozzle liner close-up](images/hd_nozzle_liner_closeup.png)<br>Perforated nozzle liner | ![Nozzle liner section](images/nozzle_liner_section.png)<br>Nozzle liner section |

## Download the model

- Full assembly: [STEP](cad/step/00_assembly_microturbine_40N.step) (67 MB) · [STL](cad/stl/00_assembly_microturbine_40N.stl) (23 MB)
- Assembly with the casing and inlet cover removed so the insides show: [STL](cad/stl/00_assembly_microturbine_40N_no_cover.stl) (21 MB)
- Every part as its own STEP and STL in [`cad/step`](cad/step) and [`cad/stl`](cad/stl)
- Diffuser family (rings A through D on one common backplate) in [`cad/diffuser_family`](cad/diffuser_family)

## Parts

34 parts. Masses come from the CAD volumes and the listed material densities ([`docs/mass_report.json`](docs/mass_report.json)); the bearings are modeled as rings only.

| Part | Description | Material | Mass (g) | Files |
|---|---|---|--:|---|
| `01_compressor_impeller` | Compressor impeller | Al 7075 | 75.8 | [STEP](cad/step/01_compressor_impeller.step) · [STL](cad/stl/01_compressor_impeller.stl) |
| `05_inlet_compressor_cover` | Inlet and compressor cover | Al 7075 | 331.7 | [STEP](cad/step/05_inlet_compressor_cover.step) · [STL](cad/stl/05_inlet_compressor_cover.stl) |
| `02a_diffuser_common_backplate` | Diffuser common backplate (18 straightening vanes) | Al 7075 | 134.0 | [STEP](cad/step/02a_diffuser_common_backplate.step) · [STL](cad/stl/02a_diffuser_common_backplate.stl) |
| `02b_diffuser_ring_A_66mm` | Diffuser ring A, 66 mm (KJ66) | Al 7075 | 57.0 | [STEP](cad/step/02b_diffuser_ring_A_66mm.step) · [STL](cad/stl/02b_diffuser_ring_A_66mm.stl) |
| `02c_impeller_seat_spacer_A` | Impeller seat spacer A | Al 7075 | 1.9 | [STEP](cad/step/02c_impeller_seat_spacer_A.step) · [STL](cad/stl/02c_impeller_seat_spacer_A.stl) |
| `03_combustor_liner` | Combustor liner | Inconel 713C | 277.3 | [STEP](cad/step/03_combustor_liner.step) · [STL](cad/stl/03_combustor_liner.stl) |
| `03s1_vaporizer_stick` | Vaporizer stick 1 of 6 | Inconel 713C | 5.2 | [STEP](cad/step/03s1_vaporizer_stick.step) · [STL](cad/stl/03s1_vaporizer_stick.stl) |
| `03s2_vaporizer_stick` | Vaporizer stick 2 of 6 | Inconel 713C | 5.2 | [STEP](cad/step/03s2_vaporizer_stick.step) · [STL](cad/stl/03s2_vaporizer_stick.stl) |
| `03s3_vaporizer_stick` | Vaporizer stick 3 of 6 | Inconel 713C | 5.2 | [STEP](cad/step/03s3_vaporizer_stick.step) · [STL](cad/stl/03s3_vaporizer_stick.stl) |
| `03s4_vaporizer_stick` | Vaporizer stick 4 of 6 | Inconel 713C | 5.2 | [STEP](cad/step/03s4_vaporizer_stick.step) · [STL](cad/stl/03s4_vaporizer_stick.stl) |
| `03s5_vaporizer_stick` | Vaporizer stick 5 of 6 | Inconel 713C | 5.2 | [STEP](cad/step/03s5_vaporizer_stick.step) · [STL](cad/stl/03s5_vaporizer_stick.stl) |
| `03s6_vaporizer_stick` | Vaporizer stick 6 of 6 | Inconel 713C | 5.2 | [STEP](cad/step/03s6_vaporizer_stick.step) · [STL](cad/stl/03s6_vaporizer_stick.stl) |
| `03r_fuel_manifold_ring` | Fuel manifold ring | Inconel 713C | 22.2 | [STEP](cad/step/03r_fuel_manifold_ring.step) · [STL](cad/stl/03r_fuel_manifold_ring.stl) |
| `03n1_fuel_needle` | Fuel needle 1 of 6 | Inconel 713C | 0.0 | [STEP](cad/step/03n1_fuel_needle.step) · [STL](cad/stl/03n1_fuel_needle.stl) |
| `03n2_fuel_needle` | Fuel needle 2 of 6 | Inconel 713C | 0.0 | [STEP](cad/step/03n2_fuel_needle.step) · [STL](cad/stl/03n2_fuel_needle.stl) |
| `03n3_fuel_needle` | Fuel needle 3 of 6 | Inconel 713C | 0.0 | [STEP](cad/step/03n3_fuel_needle.step) · [STL](cad/stl/03n3_fuel_needle.stl) |
| `03n4_fuel_needle` | Fuel needle 4 of 6 | Inconel 713C | 0.0 | [STEP](cad/step/03n4_fuel_needle.step) · [STL](cad/stl/03n4_fuel_needle.stl) |
| `03n5_fuel_needle` | Fuel needle 5 of 6 | Inconel 713C | 0.0 | [STEP](cad/step/03n5_fuel_needle.step) · [STL](cad/stl/03n5_fuel_needle.stl) |
| `03n6_fuel_needle` | Fuel needle 6 of 6 | Inconel 713C | 0.0 | [STEP](cad/step/03n6_fuel_needle.step) · [STL](cad/stl/03n6_fuel_needle.stl) |
| `06_exit_nozzle` | Exit nozzle | Inconel 713C | 376.4 | [STEP](cad/step/06_exit_nozzle.step) · [STL](cad/stl/06_exit_nozzle.stl) |
| `06b_tail_cone` | Tail cone | Inconel 713C | 255.0 | [STEP](cad/step/06b_tail_cone.step) · [STL](cad/stl/06b_tail_cone.stl) |
| `06c_nozzle_perforated_liner` | Nozzle perforated liner (340 holes, 1.5 mm) | Inconel 713C | 60.3 | [STEP](cad/step/06c_nozzle_perforated_liner.step) · [STL](cad/stl/06c_nozzle_perforated_liner.stl) |
| `04_casing_body` | Casing body | Al 6061 (steel option: 811.6 g) | 279.1 | [STEP](cad/step/04_casing_body.step) · [STL](cad/stl/04_casing_body.stl) |
| `07_ngv_ring` | Nozzle guide vane ring (25 vanes) | Inconel 713C | 173.7 | [STEP](cad/step/07_ngv_ring.step) · [STL](cad/stl/07_ngv_ring.stl) |
| `08_turbine_wheel` | Turbine wheel (27 blades) | Inconel 713C | 118.0 | [STEP](cad/step/08_turbine_wheel.step) · [STL](cad/stl/08_turbine_wheel.stl) |
| `09_bearing_tunnel` | Bearing tunnel | Steel | 198.1 | [STEP](cad/step/09_bearing_tunnel.step) · [STL](cad/stl/09_bearing_tunnel.stl) |
| `10_shaft` | Shaft | Steel | 48.8 | [STEP](cad/step/10_shaft.step) · [STL](cad/stl/10_shaft.stl) |
| `11a_bearing_front_608` | Front bearing, 608 size | Bearing steel | 16.2 | [STEP](cad/step/11a_bearing_front_608.step) · [STL](cad/stl/11a_bearing_front_608.stl) |
| `11b_bearing_rear_608` | Rear bearing, 608 size | Bearing steel | 16.2 | [STEP](cad/step/11b_bearing_rear_608.step) · [STL](cad/stl/11b_bearing_rear_608.stl) |
| `12_bearing_spacer` | Bearing spacer | Steel | 36.9 | [STEP](cad/step/12_bearing_spacer.step) · [STL](cad/stl/12_bearing_spacer.stl) |
| `13_glow_plug_boss` | Glow plug boss | Steel | 3.3 | [STEP](cad/step/13_glow_plug_boss.step) · [STL](cad/stl/13_glow_plug_boss.stl) |
| `14_fuel_inlet_fitting` | Fuel inlet fitting | Steel | 2.9 | [STEP](cad/step/14_fuel_inlet_fitting.step) · [STL](cad/stl/14_fuel_inlet_fitting.stl) |
| `15_egt_sensor_boss` | EGT sensor boss | Steel | 1.9 | [STEP](cad/step/15_egt_sensor_boss.step) · [STL](cad/stl/15_egt_sensor_boss.stl) |
| `16_starter_mount` | Starter mount | Steel | 67.9 | [STEP](cad/step/16_starter_mount.step) · [STL](cad/stl/16_starter_mount.stl) |

The full overlap check and per-part geometry are in [`docs/validation.json`](docs/validation.json).

Planned improvements, including the D-Squirrel flow straightener idea, are in [`docs/IMPROVEMENTS.md`](docs/IMPROVEMENTS.md).

## Repository layout

```
cad/
  step/              34 parts plus the full assembly
  stl/               the same set as STL
  diffuser_family/   interchangeable diffuser rings and assemblies
  source/            Python build and render scripts
docs/                validation and mass reports, improvements log
images/              renders and the simulator screenshot
index.html           the browser simulator, served by GitHub Pages
archive/v1/          the first-pass Beethoven 5 concept, kept for reference
```


## License

MIT. See [LICENSE](LICENSE).
