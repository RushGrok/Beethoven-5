"""
Beethoven 5 Single-Stage Micro Gas Turbine (~40 N class)
Single Source of Truth: Parametric Dimensions

Design philosophy: "Design to the shelf"
- Every custom part dimension is derived from the purchased anchor components below.
- Dimensions marked [ASSUMED - CONFIRM WITH SELLER] are not published on the vendor page
  and must be measured/confirmed before machining any mating custom part.
- First-pass concept model only; NOT structurally, thermally, or rotordynamically validated.
"""

from dataclasses import dataclass
import json


@dataclass(frozen=True)
class Beethoven5Params:
    # =========================================================================
    # 1. PURCHASED ANCHOR: TURBINE WHEEL & MATCHING NGV
    # Source: AliExpress Bhfr012 store (54 mm turbine wheel + matching NGV)
    # URL: https://www.aliexpress.com/i/1005011681556004.html (~C$284 + C$47 ship)
    # Backup: MiniJets 52 mm Inconel 713C rotor ($190, currently sold out)
    # =========================================================================
    turb_tip_d: float = 54.0          # [PUBLISHED] mm, rotor outer tip diameter
    turb_hub_d: float = 34.0          # [ASSUMED - CONFIRM WITH SELLER] mm, rotor hub OD
    turb_bore_d: float = 6.0          # [ASSUMED - CONFIRM WITH SELLER] mm, rotor shaft bore
    turb_axial_len: float = 14.0      # [ASSUMED - CONFIRM WITH SELLER] mm, rotor hub/blade axial length
    turb_blade_count: int = 12        # [ASSUMED - CONFIRM WITH SELLER] axial turbine blades
    turb_tip_clearance: float = 0.4   # mm, radial tip clearance inside shroud/exhaust ring

    ngv_outer_shroud_d: float = 54.8  # [ASSUMED - CONFIRM WITH SELLER] mm, gas-path outer dia
    ngv_inner_shroud_d: float = 34.0  # [ASSUMED - CONFIRM WITH SELLER] mm, gas-path inner dia
    ngv_flange_od: float = 73.8       # [ASSUMED - CONFIRM WITH SELLER] mm, fits inside 74.0 mm casing ID
    ngv_axial_len: float = 16.0       # [ASSUMED - CONFIRM WITH SELLER] mm, NGV axial length
    ngv_vane_count: int = 15          # [ASSUMED - CONFIRM WITH SELLER] stationary guide vanes
    ngv_rotor_gap: float = 1.5        # mm, axial gap between NGV TE and turbine LE

    # =========================================================================
    # 2. PURCHASED ANCHOR: BILLET COMPRESSOR WHEEL
    # Source: TurboSystems Billet Compressor Wheel (40 / 52 mm), EUR 29.00
    # URL: https://www.turbosystems.info/product-page/billet-compressor-wheel-for-hybrid-turbocharger-40-52mm
    # =========================================================================
    comp_inducer_d: float = 40.0      # [PUBLISHED] mm
    comp_exducer_d: float = 52.0      # [PUBLISHED] mm
    comp_bore_d: float = 4.0          # [PUBLISHED] mm (NOTE: verify rotordynamics; may ream to 5-6 mm)
    comp_tip_h: float = 4.6           # [PUBLISHED] mm, exducer blade tip height
    comp_total_h: float = 22.5        # [PUBLISHED] mm, overall wheel axial height
    comp_nose_d: float = 12.0         # [ASSUMED] mm, hub nose diameter at inducer
    comp_backplate_t: float = 2.5     # [ASSUMED] mm, wheel backplate thickness
    comp_main_blades: int = 6         # [PUBLISHED] 6+6 split blade
    comp_splitter_blades: int = 6     # [PUBLISHED] 6+6 split blade
    comp_tip_clearance: float = 0.35  # mm, shroud clearance

    # =========================================================================
    # 3. PURCHASED ANCHOR: HYBRID CERAMIC BEARINGS (x2)
    # Source: Principle Engineering UK - Genuine GRW D608/602839, GBP 77.00 ea
    # URL: https://principleeng.co.uk/product/model-jet-gas-turbine-bearing-d608-602839/
    # US Alt: Boca Bearings #JT-708/608D (8x22x7 mm, $584.76/pair)
    # =========================================================================
    brg_id: float = 8.0               # [PUBLISHED] mm (locks main shaft bearing journal OD)
    brg_od: float = 22.0              # [PUBLISHED] mm (locks shaft tunnel bearing seat ID)
    brg_w: float = 7.0                # [PUBLISHED] mm

    # =========================================================================
    # 4. PURCHASED HARDWARE: GLOW PLUG, FITTINGS, FASTENERS, SEALS
    # =========================================================================
    glow_plug_thread_d: float = 6.35  # [PUBLISHED] 1/4"-32 UNEF (O.S. #8, OSMG2691, $9.99)
    fuel_fitting_thread_d: float = 5.0  # [PUBLISHED] M5 (Festo M5-4mm push-in, Dreamworks RC, $4.99)
    bolt_d: float = 3.0               # M3 fasteners (A2 SS cold side, A286 hot side)
    oring_cs: float = 1.5             # mm, Viton O-ring cross-section (cold side)
    preload_spring_len: float = 4.0   # mm, compressed wave spring axial space (22 mm OD)

    # =========================================================================
    # 5. DERIVED CUSTOM PART DIMENSIONS (KEYED TO PURCHASED PARTS)
    # =========================================================================
    # Outer casing: standard 3.0" (76.2 mm) OD x 1.1 mm wall 321 SS tube
    casing_od: float = 76.2
    casing_wall: float = 1.1

    # Intake bellmouth (Al 6061-T6)
    bellmouth_len: float = 18.0
    bellmouth_lip_od: float = 64.0
    bellmouth_wall: float = 2.5

    # Diffuser vane ring (Al 7075-T6)
    diff_radial_gap: float = 0.6      # radial clearance around comp exducer
    diff_len: float = 22.0
    diff_vane_count: int = 13

    # Shaft tunnel / bearing housing (4140 steel)
    tunnel_wall: float = 3.0          # OD = brg_od + 2*3.0 = 28.0 mm
    tunnel_inner_step_id: float = 19.0
    brg_span_c2c: float = 65.5        # center-to-center bearing spacing

    # Annular combustor (Inconel 625, 0.8 mm sheet)
    comb_wall: float = 0.8
    comb_outer_d: float = 66.0        # 4.0 mm cooling annulus inside 74.0 mm casing ID
    comb_inner_d: float = 36.0        # 4.0 mm cooling annulus outside 28.0 mm tunnel OD
    comb_len: float = 56.0
    vaporizer_count: int = 6
    vaporizer_od: float = 4.0         # 4 mm OD x 0.5 mm wall Inconel 625 tube
    manifold_tube_od: float = 4.0     # 316 SS fuel manifold ring

    # Exhaust nozzle & inner tailcone (Inconel 625, 0.8 mm sheet)
    exhaust_wall: float = 0.8
    exhaust_len: float = 58.0         # measured from NGV rear face
    exhaust_exit_d: float = 46.0      # converging exit nozzle diameter
    tailcone_tip_d: float = 10.0

    # --- Computed properties (axial station stackup, Z=0 at compressor inducer face) ---
    @property
    def casing_id(self) -> float:
        return round(self.casing_od - 2.0 * self.casing_wall, 3)

    @property
    def tunnel_od(self) -> float:
        return round(self.brg_od + 2.0 * self.tunnel_wall, 3)

    @property
    def diff_id(self) -> float:
        return round(self.comp_exducer_d + 2.0 * self.diff_radial_gap, 3)

    @property
    def diff_od(self) -> float:
        return self.casing_id

    # Axial stations (mm)
    @property
    def z_bellmouth_start(self) -> float:
        return -self.bellmouth_len

    @property
    def z_comp_start(self) -> float:
        return 0.0

    @property
    def z_comp_end(self) -> float:
        return self.comp_total_h

    @property
    def z_diff_start(self) -> float:
        return self.z_comp_end - self.comp_tip_h - self.comp_backplate_t

    @property
    def z_diff_end(self) -> float:
        return self.z_diff_start + self.diff_len

    @property
    def z_comb_start(self) -> float:
        return self.z_diff_end

    @property
    def z_comb_end(self) -> float:
        return self.z_comb_start + self.comb_len

    @property
    def z_ngv_start(self) -> float:
        return self.z_comb_end

    @property
    def z_ngv_end(self) -> float:
        return self.z_ngv_start + self.ngv_axial_len

    @property
    def z_turb_start(self) -> float:
        return self.z_ngv_end + self.ngv_rotor_gap

    @property
    def z_turb_end(self) -> float:
        return self.z_turb_start + self.turb_axial_len

    @property
    def z_exhaust_start(self) -> float:
        return self.z_ngv_end

    @property
    def z_exhaust_end(self) -> float:
        return self.z_exhaust_start + self.exhaust_len

    @property
    def z_front_brg_center(self) -> float:
        return self.z_comp_end + 8.0

    @property
    def z_rear_brg_center(self) -> float:
        return self.z_front_brg_center + self.brg_span_c2c

    @property
    def total_length(self) -> float:
        return round(self.z_exhaust_end - self.z_bellmouth_start, 3)

    def summary_dict(self) -> dict:
        return {
            "overall_od_mm": self.casing_od,
            "overall_length_mm": self.total_length,
            "turbine_tip_d_mm": self.turb_tip_d,
            "compressor_inducer_d_mm": self.comp_inducer_d,
            "compressor_exducer_d_mm": self.comp_exducer_d,
            "bearing_spec": f"GRW D608/602839 ({self.brg_id}x{self.brg_od}x{self.brg_w} mm)",
            "shaft_bearing_journal_d_mm": self.brg_id,
            "shaft_comp_journal_d_mm": self.comp_bore_d,
            "shaft_turb_journal_d_mm": self.turb_bore_d,
            "stations_z_mm": {
                "bellmouth": [self.z_bellmouth_start, self.z_comp_start],
                "compressor_wheel": [self.z_comp_start, self.z_comp_end],
                "diffuser": [self.z_diff_start, self.z_diff_end],
                "front_bearing_center": self.z_front_brg_center,
                "rear_bearing_center": self.z_rear_brg_center,
                "combustor": [self.z_comb_start, self.z_comb_end],
                "ngv": [self.z_ngv_start, self.z_ngv_end],
                "turbine_wheel": [self.z_turb_start, self.z_turb_end],
                "exhaust_nozzle": [self.z_exhaust_start, self.z_exhaust_end],
            },
        }


PARAMS = Beethoven5Params()

if __name__ == "__main__":
    print(json.dumps(PARAMS.summary_dict(), indent=2))
