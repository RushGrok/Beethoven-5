<div align="center">

# BEETHOVEN 5

### American drones need American-made jet engines. This is one.

**A 40 N class, single-stage micro gas turbine, fully modeled in CAD, part by part.**

![Thrust](https://img.shields.io/badge/thrust-40%20N%20class-black?style=for-the-badge)
![Parts](https://img.shields.io/badge/parts-37-black?style=for-the-badge)
![Class](https://img.shields.io/badge/family-KJ66-black?style=for-the-badge)
![License](https://img.shields.io/badge/license-MIT-black?style=for-the-badge)

**[▶ Launch the simulator](https://rushgrok.github.io/Beethoven-5/)** &nbsp;·&nbsp; **[Download the engine](#download-the-model)** &nbsp;·&nbsp; **[Parts list](#parts)**

![Beethoven 5 realistic cutaway with labels](images/realistic_topdown_cutaway_labeled.png)

| Casing | Length | Parts | Modeled mass | Part overlaps |
|:-:|:-:|:-:|:-:|:-:|
| **124 mm OD** | **~197 mm** | **37** | **~2.4 kg** | **0** |

</div>

---

## The mission

A drone is only as independent as its engine. Small jet engines are the hardest part of a drone to design and the easiest part of the supply chain to lose. Beethoven 5 is a step toward a small turbine that is designed, understood, and built in America, with every drawing open and every part ready for an American shop once the design is validated.

**I'm Colton Sullivan ([@Colton_Rush](https://x.com/Colton_Rush)), and I can bring this engine to Boom Supersonic ([@BoomSupersonic](https://x.com/BoomSupersonic)) as a new product.** I want to start a line of single-stage micro turbine jet engines at Boom, built on Beethoven 5, to power the drone defense of our nation.

## The simulator

[![Beethoven 5 simulator](images/simulator_screenshot.png)](https://rushgrok.github.io/Beethoven-5/)

**[Open it in your browser](https://rushgrok.github.io/Beethoven-5/).** Start the engine, push the power lever, and watch thrust, rpm, and every station's temperature and pressure respond at the KJ66-class design point.

## Inside the engine

![Beethoven 5 realistic cutaway](images/realistic_topdown_cutaway_v3.png)

| | |
|:-:|:-:|
| ![Realistic cutaway, alternate lighting](images/realistic_topdown_cutaway_v2.png)<br>**Cutaway, alternate lighting** | ![Realistic cutaway, first pass](images/realistic_topdown_cutaway.png)<br>**Cutaway, studio view** |
| ![Diffuser vane profiles](images/diffuser_vanes_v2.png)<br>**Diffuser vane profiles** | ![Fuel needle detail](images/fuel_needle_detail.png)<br>**Fuel needle and vaporizer detail** |

> [!WARNING]
> Beethoven 5 is a CAD design that has not been built or run. It is not structurally, thermally, aerodynamically, or rotordynamically validated. Do not machine or run hardware without CFD, FEA, rotordynamic critical-speed analysis, X-ray inspection of cast hot-section parts, and dynamic rotor balancing.

## Download the model

| File | Format | Size |
|---|:-:|--:|
| [Full assembly](cad/step/00_assembly_microturbine_40N.step) | STEP | 84 MB |
| [Full assembly](cad/stl/00_assembly_microturbine_40N.stl) | STL | 20 MB |
| [Assembly, casing and inlet cover removed](cad/stl/00_assembly_microturbine_40N_no_cover.stl) | STL | 44 MB |
| Every part on its own | [STEP](cad/step) · [STL](cad/stl) | |
| Diffuser family, rings A to D on one backplate | [STEP and STL](cad/diffuser_family) | |

## Parts

37 parts. Masses come from the CAD volumes and each part's material density ([`docs/mass_report.json`](docs/mass_report.json)). The bearings are modeled as rings only.

<details>
<summary><b>Show all 37 parts</b></summary>

| Part | Description | Material | Mass (g) | Files |
|---|---|---|--:|---|
| `01_compressor_impeller` | Compressor impeller | Al 7075 | 75.8 | [STEP](cad/step/01_compressor_impeller.step) · [STL](cad/stl/01_compressor_impeller.stl) |
| `05_inlet_compressor_cover` | Inlet and compressor cover | Al 7075 | 331.7 | [STEP](cad/step/05_inlet_compressor_cover.step) · [STL](cad/stl/05_inlet_compressor_cover.stl) |
| `02a_diffuser_common_backplate` | Diffuser common backplate (18 straightening vanes) | Al 7075 | 134.0 | [STEP](cad/step/02a_diffuser_common_backplate.step) · [STL](cad/stl/02a_diffuser_common_backplate.stl) |
| `02b_diffuser_ring_A_66mm` | Diffuser ring A, 66 mm (KJ66) | Al 7075 | 57.0 | [STEP](cad/step/02b_diffuser_ring_A_66mm.step) · [STL](cad/stl/02b_diffuser_ring_A_66mm.stl) |
| `02c_impeller_seat_spacer_A` | Impeller seat spacer A | Al 7075 | 1.9 | [STEP](cad/step/02c_impeller_seat_spacer_A.step) · [STL](cad/stl/02c_impeller_seat_spacer_A.stl) |
| `03_combustor_liner` | Combustor liner | Inconel 713C | 279.6 | [STEP](cad/step/03_combustor_liner.step) · [STL](cad/stl/03_combustor_liner.stl) |
| `03s1_vaporizer_stick` | Vaporizer stick 1 of 6 | Inconel 713C | 5.6 | [STEP](cad/step/03s1_vaporizer_stick.step) · [STL](cad/stl/03s1_vaporizer_stick.stl) |
| `03s2_vaporizer_stick` | Vaporizer stick 2 of 6 | Inconel 713C | 5.6 | [STEP](cad/step/03s2_vaporizer_stick.step) · [STL](cad/stl/03s2_vaporizer_stick.stl) |
| `03s3_vaporizer_stick` | Vaporizer stick 3 of 6 | Inconel 713C | 5.6 | [STEP](cad/step/03s3_vaporizer_stick.step) · [STL](cad/stl/03s3_vaporizer_stick.stl) |
| `03s4_vaporizer_stick` | Vaporizer stick 4 of 6 | Inconel 713C | 5.6 | [STEP](cad/step/03s4_vaporizer_stick.step) · [STL](cad/stl/03s4_vaporizer_stick.stl) |
| `03s5_vaporizer_stick` | Vaporizer stick 5 of 6 | Inconel 713C | 5.6 | [STEP](cad/step/03s5_vaporizer_stick.step) · [STL](cad/stl/03s5_vaporizer_stick.stl) |
| `03s6_vaporizer_stick` | Vaporizer stick 6 of 6 | Inconel 713C | 5.6 | [STEP](cad/step/03s6_vaporizer_stick.step) · [STL](cad/stl/03s6_vaporizer_stick.stl) |
| `03r_fuel_manifold_ring` | Fuel manifold ring (hollow) | Inconel 713C | 8.0 | [STEP](cad/step/03r_fuel_manifold_ring.step) · [STL](cad/stl/03r_fuel_manifold_ring.stl) |
| `03n1_fuel_needle` | Fuel needle 1 of 6 | Inconel 713C | 0.0 | [STEP](cad/step/03n1_fuel_needle.step) · [STL](cad/stl/03n1_fuel_needle.stl) |
| `03n2_fuel_needle` | Fuel needle 2 of 6 | Inconel 713C | 0.0 | [STEP](cad/step/03n2_fuel_needle.step) · [STL](cad/stl/03n2_fuel_needle.stl) |
| `03n3_fuel_needle` | Fuel needle 3 of 6 | Inconel 713C | 0.0 | [STEP](cad/step/03n3_fuel_needle.step) · [STL](cad/stl/03n3_fuel_needle.stl) |
| `03n4_fuel_needle` | Fuel needle 4 of 6 | Inconel 713C | 0.0 | [STEP](cad/step/03n4_fuel_needle.step) · [STL](cad/stl/03n4_fuel_needle.stl) |
| `03n5_fuel_needle` | Fuel needle 5 of 6 | Inconel 713C | 0.0 | [STEP](cad/step/03n5_fuel_needle.step) · [STL](cad/stl/03n5_fuel_needle.stl) |
| `03n6_fuel_needle` | Fuel needle 6 of 6 | Inconel 713C | 0.0 | [STEP](cad/step/03n6_fuel_needle.step) · [STL](cad/stl/03n6_fuel_needle.stl) |
| `06_exit_nozzle` | Exit nozzle | Inconel 713C | 376.3 | [STEP](cad/step/06_exit_nozzle.step) · [STL](cad/stl/06_exit_nozzle.stl) |
| `06b_tail_cone` | Tail cone (hollow) | inconel625 | 24.5 | [STEP](cad/step/06b_tail_cone.step) · [STL](cad/stl/06b_tail_cone.stl) |
| `06c_nozzle_perforated_liner` | Nozzle perforated liner | Inconel 713C | 60.3 | [STEP](cad/step/06c_nozzle_perforated_liner.step) · [STL](cad/stl/06c_nozzle_perforated_liner.stl) |
| `04_casing_body` | Casing body | Al 6061 (Steel option: 811.4 g) | 279.1 | [STEP](cad/step/04_casing_body.step) · [STL](cad/stl/04_casing_body.stl) |
| `07_ngv_ring` | Nozzle guide vane ring (25 vanes) | Inconel 713C | 173.7 | [STEP](cad/step/07_ngv_ring.step) · [STL](cad/stl/07_ngv_ring.stl) |
| `08_turbine_wheel` | Turbine wheel (27 blades) | Inconel 713C | 118.0 | [STEP](cad/step/08_turbine_wheel.step) · [STL](cad/stl/08_turbine_wheel.stl) |
| `09_bearing_tunnel` | Bearing tunnel | Steel | 198.1 | [STEP](cad/step/09_bearing_tunnel.step) · [STL](cad/stl/09_bearing_tunnel.stl) |
| `10_shaft` | Shaft | Steel | 48.8 | [STEP](cad/step/10_shaft.step) · [STL](cad/stl/10_shaft.stl) |
| `11a_bearing_front_608` | Front bearing, 608 size | Bearing steel | 16.2 | [STEP](cad/step/11a_bearing_front_608.step) · [STL](cad/stl/11a_bearing_front_608.stl) |
| `11b_bearing_rear_608` | Rear bearing, 608 size | Bearing steel | 16.2 | [STEP](cad/step/11b_bearing_rear_608.step) · [STL](cad/stl/11b_bearing_rear_608.stl) |
| `12_bearing_spacer` | Bearing spacer | Steel | 36.9 | [STEP](cad/step/12_bearing_spacer.step) · [STL](cad/stl/12_bearing_spacer.stl) |
| `13_glow_plug_boss` | Glow plug boss | Steel | 4.2 | [STEP](cad/step/13_glow_plug_boss.step) · [STL](cad/stl/13_glow_plug_boss.stl) |
| `13b_glow_plug` | Glow plug | Steel | 5.8 | [STEP](cad/step/13b_glow_plug.step) · [STL](cad/stl/13b_glow_plug.stl) |
| `14_fuel_inlet_fitting` | Fuel inlet fitting | Steel | 3.2 | [STEP](cad/step/14_fuel_inlet_fitting.step) · [STL](cad/stl/14_fuel_inlet_fitting.stl) |
| `14b_fuel_feed_tube` | Fuel feed tube | Steel | 0.6 | [STEP](cad/step/14b_fuel_feed_tube.step) · [STL](cad/stl/14b_fuel_feed_tube.stl) |
| `15_egt_sensor_boss` | EGT sensor boss | Steel | 1.9 | [STEP](cad/step/15_egt_sensor_boss.step) · [STL](cad/stl/15_egt_sensor_boss.stl) |
| `15b_egt_probe` | EGT probe | Steel | 1.4 | [STEP](cad/step/15b_egt_probe.step) · [STL](cad/stl/15b_egt_probe.stl) |
| `16_starter_mount` | Starter mount | Steel | 67.9 | [STEP](cad/step/16_starter_mount.step) · [STL](cad/stl/16_starter_mount.stl) |

</details>

## Engineering notes

- [`docs/validation.json`](docs/validation.json): solid validity, part placement, and the overlap check.
- [`docs/validation_vanes_v2.json`](docs/validation_vanes_v2.json): the check for the updated diffuser vanes.
- [`docs/mass_report.json`](docs/mass_report.json): per-part volume and mass.
- [`docs/analysis`](docs/analysis): fuel system flow scripts.
- [`docs/IMPROVEMENTS.md`](docs/IMPROVEMENTS.md): planned improvements, including the D-Squirrel flow straightener idea.

## The Beethoven family

| Engine | What it is |
|---|---|
| [Beethoven No. 8](https://github.com/RushGrok/JetEngineDesignProjectOpenSource) | Five-stage variable-stator turbojet with a browser simulator |
| [Beethoven 11](https://github.com/RushGrok/Beethoven-11) | Mach 2 engine study |
| **Beethoven 5** | 40 N single-stage micro gas turbine (this repo) |

## Repository layout

```
index.html           the browser simulator, served by GitHub Pages
cad/
  step/              37 parts plus the full assembly
  stl/               the same set as STL, plus the no-cover assembly
  diffuser_family/   interchangeable diffuser rings and assemblies
  source/            Python build and render scripts
docs/                validation, mass, analysis, and improvements
images/              renders and the simulator screenshot
archive/v1/          the first-pass Beethoven 5 concept, kept for reference
```

## License

MIT. See [LICENSE](LICENSE).

<div align="center">

Designed by **Colton Sullivan** · [@Colton_Rush](https://x.com/Colton_Rush) · [github.com/RushGrok](https://github.com/RushGrok)

</div>
