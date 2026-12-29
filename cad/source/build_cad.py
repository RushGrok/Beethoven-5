"""
Beethoven 5 Single-Stage Micro Gas Turbine (~40 N class)
Parametric CadQuery Assembly & Part Generator

All dimensions come strictly from params.py (PARAMS).
Exports:
  - /workspace/beethoven5/step/beethoven5_assembly.step
  - /workspace/beethoven5/step/<part>.step (every custom part)
  - /workspace/beethoven5/stl/<part>.stl  (every part, custom + purchased)
  - /workspace/beethoven5/stl/beethoven5_assembly.stl
  - /workspace/beethoven5/parts_manifest.json
"""

import json
import math
import os
import cadquery as cq
from params import PARAMS as P

BASE_DIR = "/workspace/beethoven5"
STEP_DIR = os.path.join(BASE_DIR, "step")
STL_DIR = os.path.join(BASE_DIR, "stl")
os.makedirs(STEP_DIR, exist_ok=True)
os.makedirs(STL_DIR, exist_ok=True)


def revolve_profile_xz(pts):
    """Revolve a closed 2D (r, z) profile around the Z axis (r >= 0)."""
    wp = cq.Workplane("XZ").moveTo(pts[0][0], pts[0][1])
    for r, z in pts[1:]:
        wp = wp.lineTo(r, z)
    wp = wp.close()
    return wp.revolve(360, (0, 0, 0), (0, 1, 0))


def make_intake_bellmouth():
    """01 - Intake bellmouth (Al 6061-T6), Z = z_bellmouth_start to z_comp_start."""
    z0 = P.z_bellmouth_start
    z1 = P.z_comp_start
    r_throat = P.comp_inducer_d / 2.0 + P.comp_tip_clearance
    r_lip = P.bellmouth_lip_od / 2.0
    t = P.bellmouth_wall
    # Smooth elliptical flare sampled into a clean polyline for robust STEP revolve
    n = 14
    inner_pts = []
    outer_pts = []
    for i in range(n + 1):
        ang = (math.pi / 2.0) * (i / n)  # 0 at lip (z0), pi/2 at throat (z1)
        r_in = r_throat + (r_lip - t - r_throat) * (1.0 - math.sin(ang))
        z = z0 + (z1 - z0) * (1.0 - math.cos(ang))
        inner_pts.append((r_in, z))
    # Flange at z1 mating to compressor housing
    r_flange = P.casing_od / 2.0
    pts = inner_pts + [
        (r_flange, z1),
        (r_flange, z1 - 3.5),
        (r_throat + t + 3.0, z1 - 3.5),
        (r_lip, z0 + t),
        (r_lip, z0),
        (r_lip - t, z0),
    ]
    solid = revolve_profile_xz(pts)
    # 4x M3 mounting bolt holes on flange
    r_bc = (r_throat + r_flange) / 2.0 + 3.0
    for k in range(4):
        a = math.radians(45 + 90 * k)
        hole = (
            cq.Workplane("XY")
            .workplane(offset=z1 - 5.0)
            .center(r_bc * math.cos(a), r_bc * math.sin(a))
            .circle(P.bolt_d / 2.0 + 0.15)
            .extrude(7.0)
        )
        solid = solid.cut(hole)
    return solid


def make_compressor_housing():
    """02 - Compressor shroud & front cover (Al 7075-T6)."""
    z0 = P.z_comp_start
    z_ex_start = P.z_comp_end - P.comp_tip_h - P.comp_backplate_t
    r_in = P.comp_inducer_d / 2.0 + P.comp_tip_clearance
    r_ex = P.comp_exducer_d / 2.0 + P.comp_tip_clearance
    r_od = P.casing_od / 2.0
    r_id_case = P.casing_id / 2.0
    # Shroud contour matches 40 mm inducer -> 52 mm exducer
    n = 12
    shroud_pts = []
    for i in range(n + 1):
        u = i / n
        r = r_in + (r_ex - r_in) * (u ** 1.6)
        z = z0 + (z_ex_start - z0) * u
        shroud_pts.append((r, z))
    pts = shroud_pts + [
        (r_id_case, z_ex_start),
        (r_id_case, z_ex_start + 3.0),
        (r_od, z_ex_start + 3.0),
        (r_od, z0),
    ]
    solid = revolve_profile_xz(pts)
    # 4x M3 clearance holes from front
    r_bc = (r_in + r_od) / 2.0 + 3.0
    for k in range(4):
        a = math.radians(45 + 90 * k)
        hole = (
            cq.Workplane("XY")
            .workplane(offset=z0 - 1.0)
            .center(r_bc * math.cos(a), r_bc * math.sin(a))
            .circle(P.bolt_d / 2.0 + 0.1)
            .extrude(z_ex_start - z0 + 5.0)
        )
        solid = solid.cut(hole)
    return solid


def make_compressor_wheel():
    """03 - [PURCHASED] TurboSystems 40/52 mm billet compressor wheel (6+6 blades)."""
    z0 = P.z_comp_start
    z1 = P.z_comp_end
    r_bore = P.comp_bore_d / 2.0
    r_nose = P.comp_nose_d / 2.0
    r_ex = P.comp_exducer_d / 2.0
    r_in = P.comp_inducer_d / 2.0
    z_bp = z1 - P.comp_backplate_t
    # Hub body
    n = 10
    hub_pts = [(r_bore, z0), (r_nose, z0)]
    for i in range(1, n + 1):
        u = i / n
        r = r_nose + (r_ex - r_nose) * (u ** 1.8)
        z = z0 + (z_bp - z0) * u
        hub_pts.append((r, z))
    hub_pts += [(r_ex, z1), (r_bore, z1)]
    hub = revolve_profile_xz(hub_pts)

    # 6 main blades + 6 splitter blades (clean swept/lofted style approximation)
    blades = hub
    for i in range(P.comp_main_blades):
        ang = 360.0 * i / P.comp_main_blades
        # Main blade spans from inducer (z0+1) to exducer (z_bp)
        b = (
            cq.Workplane("XZ")
            .moveTo(r_nose + 0.5, z0 + 1.0)
            .lineTo(r_in, z0 + 1.0)
            .lineTo(r_ex, z_bp - P.comp_tip_h)
            .lineTo(r_ex, z_bp + 0.2)
            .lineTo(r_nose + 0.5, z_bp + 0.2)
            .close()
            .extrude(0.9, both=True)
            .rotate((0, 0, 0), (0, 0, 1), ang)
        )
        blades = blades.union(b)
    for i in range(P.comp_splitter_blades):
        ang = 360.0 * (i + 0.5) / P.comp_splitter_blades
        z_split = z0 + (z_bp - z0) * 0.35
        r_split_tip = r_in + (r_ex - r_in) * 0.35
        b = (
            cq.Workplane("XZ")
            .moveTo(r_nose + 4.0, z_split)
            .lineTo(r_split_tip, z_split)
            .lineTo(r_ex, z_bp - P.comp_tip_h)
            .lineTo(r_ex, z_bp + 0.2)
            .lineTo(r_nose + 4.0, z_bp + 0.2)
            .close()
            .extrude(0.8, both=True)
            .rotate((0, 0, 0), (0, 0, 1), ang)
        )
        blades = blades.union(b)
    return blades


def make_diffuser_vane_ring():
    """04 - Diffuser vane ring (Al 7075-T6), radial wedge + axial deswirl."""
    z0 = P.z_diff_start
    z_back = P.z_comp_end + 1.0
    z1 = P.z_diff_end
    r_inner_bore = P.tunnel_od / 2.0
    r_comp_clear = P.comp_exducer_d / 2.0 + P.diff_radial_gap
    r_od = P.diff_od / 2.0
    r_ann_in = r_od - 6.0  # axial diffuser exit annulus inner radius

    # Backplate + inner hub + outer deswirl shroud
    hub_pts = [
        (r_inner_bore, z_back),
        (r_comp_clear, z_back),
        (r_ann_in, z_back + 4.0),
        (r_ann_in, z1),
        (r_inner_bore, z1),
    ]
    body = revolve_profile_xz(hub_pts)

    # Outer ring that pilots inside the 74.0 mm casing ID
    ring_pts = [
        (r_od - 1.8, z0),
        (r_od, z0),
        (r_od, z1),
        (r_od - 1.8, z1),
    ]
    body = body.union(revolve_profile_xz(ring_pts))

    # 13 radial-to-axial wedge vanes
    for i in range(P.diff_vane_count):
        ang = 360.0 * i / P.diff_vane_count
        v = (
            cq.Workplane("XZ")
            .moveTo(r_comp_clear, z0 + 0.3)
            .lineTo(r_od - 1.6, z0 + 0.3)
            .lineTo(r_od - 1.6, z1 - 0.5)
            .lineTo(r_ann_in - 0.5, z1 - 0.5)
            .lineTo(r_comp_clear, z_back + 0.5)
            .close()
            .extrude(1.1, both=True)
            .rotate((0, 0, 0), (0, 0, 1), ang)
        )
        body = body.union(v)
    return body


def make_compressor_nut():
    """05 - Compressor spinner nut (Alloy steel, M4)."""
    z0 = P.z_comp_start - 9.0
    z1 = P.z_comp_start
    r_bore = P.comp_bore_d / 2.0
    pts = [
        (r_bore, z0 + 2.0),
        (2.0, z0),
        (P.comp_nose_d / 2.0, z1 - 2.0),
        (P.comp_nose_d / 2.0, z1),
        (r_bore, z1),
    ]
    return revolve_profile_xz(pts)


def make_main_shaft():
    """06 - Main shaft (4340 steel), stepped for 4mm comp, 8mm bearings, 6mm turbine."""
    z_front = P.z_comp_start - 7.0
    z_comp_step = P.z_comp_end
    z_turb_step = P.z_turb_start
    z_rear = P.z_turb_end + 8.0
    pts = [
        (0.0, z_front),
        (P.comp_bore_d / 2.0, z_front),
        (P.comp_bore_d / 2.0, z_comp_step),
        (P.brg_id / 2.0, z_comp_step),
        (P.brg_id / 2.0, z_turb_step),
        (P.turb_bore_d / 2.0, z_turb_step),
        (P.turb_bore_d / 2.0, z_rear),
        (0.0, z_rear),
    ]
    return revolve_profile_xz(pts)


def make_shaft_tunnel():
    """07 - Shaft tunnel / bearing housing (4140 steel)."""
    z_fb0 = P.z_front_brg_center - P.brg_w / 2.0
    z_fb1 = P.z_front_brg_center + P.brg_w / 2.0
    z_rb0 = P.z_rear_brg_center - P.brg_w / 2.0
    z_rb1 = P.z_rear_brg_center + P.brg_w / 2.0

    z_start = z_fb0 - P.preload_spring_len - 1.5
    z_end = z_rb1 + 3.0
    r_brg = P.brg_od / 2.0
    r_step = P.tunnel_inner_step_id / 2.0
    r_od = P.tunnel_od / 2.0
    r_flange = r_od + 5.0

    pts = [
        (r_step, z_start),
        (r_flange, z_start),
        (r_flange, z_start + 4.0),
        (r_od, z_start + 4.0),
        (r_od, z_end),
        (r_step, z_end),
        (r_step, z_rb1),
        (r_brg, z_rb1),
        (r_brg, z_rb0),
        (r_step, z_rb0),
        (r_step, z_fb1),
        (r_brg, z_fb1),
        (r_brg, z_fb0 - P.preload_spring_len),
        (r_step, z_fb0 - P.preload_spring_len),
    ]
    return revolve_profile_xz(pts)


def make_bearing(z_center):
    """08/09 - [PURCHASED] GRW D608/602839 hybrid ceramic bearing (8x22x7 mm)."""
    z0 = z_center - P.brg_w / 2.0
    z1 = z_center + P.brg_w / 2.0
    r_in = P.brg_id / 2.0
    r_out = P.brg_od / 2.0
    r_mid = (r_in + r_out) / 2.0
    inner = revolve_profile_xz([(r_in, z0), (r_in + 2.2, z0), (r_in + 2.2, z1), (r_in, z1)])
    outer = revolve_profile_xz([(r_out - 2.2, z0), (r_out, z0), (r_out, z1), (r_out - 2.2, z1)])
    brg = inner.union(outer)
    # 9 Si3N4 ceramic balls (visual fidelity)
    r_ball = 1.9
    for i in range(9):
        a = 2.0 * math.pi * i / 9.0
        ball = (
            cq.Workplane("XY")
            .workplane(offset=z_center)
            .center(r_mid * math.cos(a), r_mid * math.sin(a))
            .sphere(r_ball)
        )
        brg = brg.union(ball)
    return brg


def make_preload_spring():
    """10 - [PURCHASED] 22 mm OD wave preload spring on front bearing outer race."""
    z1 = P.z_front_brg_center - P.brg_w / 2.0
    z0 = z1 - P.preload_spring_len
    r_out = P.brg_od / 2.0 - 0.1
    r_in = r_out - 2.2
    return revolve_profile_xz([(r_in, z0), (r_out, z0), (r_out, z1), (r_in, z1)])


def make_bearing_spacer_sleeve():
    """11 - Alloy steel inner-race spacer sleeve between front & rear bearings."""
    z0 = P.z_front_brg_center + P.brg_w / 2.0
    z1 = P.z_rear_brg_center - P.brg_w / 2.0
    r_in = P.brg_id / 2.0 + 0.05
    r_out = r_in + 2.4
    return revolve_profile_xz([(r_in, z0), (r_out, z0), (r_out, z1), (r_in, z1)])


def make_combustor_outer_liner():
    """12 - Outer combustor liner (Inconel 625, 0.8 mm sheet) with dilution holes."""
    z0 = P.z_comb_start + 3.0
    z1 = P.z_comb_end - 1.0
    r_out = P.comb_outer_d / 2.0
    r_in = r_out - P.comb_wall
    liner = revolve_profile_xz([(r_in, z0), (r_out, z0), (r_out, z1), (r_in, z1)])
    # Primary, secondary, dilution hole rows
    rows = [
        (z0 + 12.0, 12, 2.2),
        (z0 + 28.0, 12, 3.0),
        (z0 + 42.0, 12, 4.2),
    ]
    for z_row, n_holes, d_hole in rows:
        for i in range(n_holes):
            ang = 360.0 * i / n_holes + (15.0 if n_holes == 12 else 0.0)
            hole = (
                cq.Workplane("YZ")
                .workplane(offset=0.0)
                .center(0.0, z_row)
                .circle(d_hole / 2.0)
                .extrude(r_out + 5.0)
                .rotate((0, 0, 0), (0, 0, 1), ang)
            )
            liner = liner.cut(hole)
    return liner


def make_combustor_inner_liner():
    """13 - Inner combustor liner (Inconel 625, 0.8 mm sheet) with dilution holes."""
    z0 = P.z_comb_start + 3.0
    z1 = P.z_comb_end - 1.0
    r_in = P.comb_inner_d / 2.0
    r_out = r_in + P.comb_wall
    liner = revolve_profile_xz([(r_in, z0), (r_out, z0), (r_out, z1), (r_in, z1)])
    for z_row, n_holes, d_hole in [(z0 + 15.0, 8, 2.2), (z0 + 38.0, 8, 3.6)]:
        for i in range(n_holes):
            ang = 360.0 * i / n_holes
            hole = (
                cq.Workplane("YZ")
                .workplane(offset=0.0)
                .center(0.0, z_row)
                .circle(d_hole / 2.0)
                .extrude(r_out + 5.0)
                .rotate((0, 0, 0), (0, 0, 1), ang)
            )
            liner = liner.cut(hole)
    return liner


def make_combustor_dome():
    """14 - Combustor front dome (end plate, Inconel 625)."""
    z0 = P.z_comb_start + 2.2
    z1 = P.z_comb_start + 3.0 + P.comb_wall
    r_in = P.comb_inner_d / 2.0
    r_out = P.comb_outer_d / 2.0
    return revolve_profile_xz([(r_in, z0), (r_out, z0), (r_out, z1), (r_in, z1)])


def make_fuel_manifold_ring():
    """15 - Rear fuel manifold ring (316 SS, 4 mm OD tube)."""
    z_ring = P.z_comb_end - 6.0
    r_ring = (P.comb_outer_d + P.casing_id) / 4.0  # sits in outer annulus
    torus = cq.Solid.makeTorus(r_ring, P.manifold_tube_od / 2.0).translate(cq.Vector(0, 0, z_ring))
    return cq.Workplane("XY").newObject([torus])


def make_vaporizer_injectors():
    """16 - 6x Inconel 625 J-shaped reverse-flow vaporizer tubes."""
    z_front = P.z_comb_start + 10.0
    z_rear = P.z_comb_end - 6.0
    r_mid = (P.comb_outer_d + P.comb_inner_d) / 4.0
    r_tube = P.vaporizer_od / 2.0
    all_tubes = None
    for i in range(P.vaporizer_count):
        ang = 360.0 * i / P.vaporizer_count
        # Straight axial leg + 180-deg J-turn at front dome
        leg = (
            cq.Workplane("XY")
            .workplane(offset=z_front)
            .center(r_mid, 0.0)
            .circle(r_tube)
            .extrude(z_rear - z_front)
        )
        hook = (
            cq.Workplane("XY")
            .workplane(offset=z_front)
            .center(r_mid - 3.5, 0.0)
            .circle(r_tube)
            .extrude(9.0)
        )
        bridge = (
            cq.Workplane("XY")
            .workplane(offset=z_front - 1.5)
            .center(r_mid - 1.75, 0.0)
            .box(7.5, P.vaporizer_od, 3.0)
        )
        tube = leg.union(hook).union(bridge).rotate((0, 0, 0), (0, 0, 1), ang)
        all_tubes = tube if all_tubes is None else all_tubes.union(tube)
    return all_tubes


def make_glow_plug():
    """17 - [PURCHASED] O.S. #8 Glow Plug (1/4"-32 UNEF) mounted radially into combustor."""
    z_gp = P.z_comb_start + 18.0
    r_outer = P.casing_od / 2.0
    gp = (
        cq.Workplane("YZ")
        .workplane(offset=r_outer - 8.0)
        .center(0.0, z_gp)
        .circle(P.glow_plug_thread_d / 2.0)
        .extrude(10.0)
        .faces(">X")
        .workplane()
        .polygon(6, 9.2)
        .extrude(5.5)
        .faces(">X")
        .workplane()
        .circle(2.2)
        .extrude(4.0)
    )
    return gp


def make_fuel_fitting():
    """18 - [PURCHASED] Festo M5-4mm straight push-in fitting at rear casing."""
    z_fit = P.z_comb_end - 6.0
    r_outer = P.casing_od / 2.0
    fit = (
        cq.Workplane("YZ")
        .workplane(offset=r_outer - 4.0)
        .center(0.0, z_fit)
        .circle(P.fuel_fitting_thread_d / 2.0)
        .extrude(6.0)
        .faces(">X")
        .workplane()
        .polygon(6, 9.0)
        .extrude(5.0)
        .faces(">X")
        .workplane()
        .circle(4.2)
        .extrude(6.0)
        .rotate((0, 0, 0), (0, 0, 1), 180.0)
    )
    return fit


def make_lube_line():
    """19 - 316 SS bearing lubrication line feeding shaft tunnel."""
    z_port = P.z_front_brg_center + 8.0
    r_start = P.tunnel_od / 2.0 - 1.0
    r_end = P.casing_od / 2.0 + 4.0
    return (
        cq.Workplane("YZ")
        .workplane(offset=r_start)
        .center(0.0, z_port)
        .circle(1.5)
        .extrude(r_end - r_start)
        .rotate((0, 0, 0), (0, 0, 1), 90.0)
    )


def make_ngv_ring():
    """20 - [PURCHASED] AliExpress 54 mm matching Nozzle Guide Vane (NGV) ring."""
    z0 = P.z_ngv_start
    z1 = P.z_ngv_end
    r_in_sh = P.ngv_inner_shroud_d / 2.0
    r_out_sh = P.ngv_outer_shroud_d / 2.0
    r_flange = P.ngv_flange_od / 2.0

    # Inner hub shroud + outer shroud + mounting flange piloting in casing
    inner = revolve_profile_xz([
        (r_in_sh - 2.2, z0),
        (r_in_sh, z0),
        (r_in_sh, z1),
        (r_in_sh - 2.2, z1),
    ])
    outer = revolve_profile_xz([
        (r_out_sh, z0),
        (r_out_sh + 2.5, z0),
        (r_flange, z0 + 3.0),
        (r_flange, z1),
        (r_out_sh, z1),
    ])
    ngv = inner.union(outer)

    # 15 angled stationary guide vanes
    for i in range(P.ngv_vane_count):
        ang = 360.0 * i / P.ngv_vane_count
        vane = (
            cq.Workplane("XY")
            .workplane(offset=z0 + 1.0)
            .center((r_in_sh + r_out_sh) / 2.0, 0.0)
            .box(r_out_sh - r_in_sh + 1.0, 1.3, P.ngv_axial_len - 2.0)
            .rotate((0, 0, 0), (0, 0, 1), ang)
        )
        ngv = ngv.union(vane)
    return ngv


def make_turbine_wheel():
    """21 - [PURCHASED] AliExpress 54 mm cast Inconel 713C axial turbine wheel."""
    z0 = P.z_turb_start
    z1 = P.z_turb_end
    r_bore = P.turb_bore_d / 2.0
    r_hub = P.turb_hub_d / 2.0
    r_tip = P.turb_tip_d / 2.0

    # Disc hub with lightening taper
    disc = revolve_profile_xz([
        (r_bore, z0),
        (r_hub, z0 + 1.0),
        (r_hub, z1 - 1.0),
        (r_bore, z1),
    ])
    wheel = disc
    for i in range(P.turb_blade_count):
        ang = 360.0 * i / P.turb_blade_count
        blade = (
            cq.Workplane("XY")
            .workplane(offset=z0 + 1.2)
            .center((r_hub + r_tip) / 2.0, 0.0)
            .box(r_tip - r_hub + 0.8, 1.4, P.turb_axial_len - 2.4)
            .rotate((0, 0, 0), (0, 0, 1), ang)
        )
        wheel = wheel.union(blade)
    return wheel


def make_turbine_nut():
    """22 - Turbine retention nut (Inconel 718, M6)."""
    z0 = P.z_turb_end
    z1 = P.z_turb_end + 8.0
    r_bore = P.turb_bore_d / 2.0
    pts = [
        (r_bore, z0),
        (6.0, z0),
        (6.0, z0 + 4.0),
        (3.5, z1),
        (r_bore, z1),
    ]
    return revolve_profile_xz(pts)


def make_outer_casing():
    """23 - Outer casing (321 SS, 76.2 mm OD x 1.1 mm wall tube)."""
    z0 = P.z_diff_start
    z1 = P.z_ngv_end
    r_in = P.casing_id / 2.0
    r_out = P.casing_od / 2.0
    case = revolve_profile_xz([(r_in, z0), (r_out, z0), (r_out, z1), (r_in, z1)])
    # Glow plug port cutout
    gp_cut = (
        cq.Workplane("YZ")
        .workplane(offset=r_in - 2.0)
        .center(0.0, P.z_comb_start + 18.0)
        .circle(P.glow_plug_thread_d / 2.0)
        .extrude(6.0)
    )
    # Fuel inlet fitting cutout
    fuel_cut = (
        cq.Workplane("YZ")
        .workplane(offset=r_in - 2.0)
        .center(0.0, P.z_comb_end - 6.0)
        .circle(P.fuel_fitting_thread_d / 2.0)
        .extrude(6.0)
        .rotate((0, 0, 0), (0, 0, 1), 180.0)
    )
    return case.cut(gp_cut).cut(fuel_cut)


def make_exhaust_nozzle():
    """24 - Exhaust nozzle & inner tailcone (Inconel 625, 0.8 mm sheet)."""
    z0 = P.z_exhaust_start
    z_turb_end = P.z_turb_end
    z1 = P.z_exhaust_end
    r_case_out = P.casing_od / 2.0
    r_case_in = P.casing_id / 2.0
    r_shroud = P.turb_tip_d / 2.0 + P.turb_tip_clearance
    r_exit = P.exhaust_exit_d / 2.0
    t = P.exhaust_wall

    # Outer converging exhaust cone + turbine shroud ring
    outer_pts = [
        (r_case_in, z0),
        (r_case_out, z0),
        (r_case_out, z0 + 6.0),
        (r_shroud + t + 1.0, z_turb_end),
        (r_exit + t, z1),
        (r_exit, z1),
        (r_shroud, z_turb_end),
        (r_shroud, z0 + 1.5),
        (r_case_in, z0 + 1.5),
    ]
    nozzle = revolve_profile_xz(outer_pts)

    # Inner tailcone behind turbine hub
    z_tc0 = z_turb_end + 3.0
    z_tc1 = z1 - 4.0
    r_tc0 = P.turb_hub_d / 2.0 - 1.0
    r_tc1 = P.tailcone_tip_d / 2.0
    tailcone = revolve_profile_xz([
        (0.0, z_tc0),
        (r_tc0, z_tc0),
        (r_tc1, z_tc1),
        (0.0, z_tc1),
    ])
    # Hollow out tailcone slightly
    nozzle = nozzle.union(tailcone)

    # 3 radial struts supporting inner tailcone
    z_strut = z_tc0 + 10.0
    for i in range(3):
        ang = 120.0 * i + 30.0
        strut = (
            cq.Workplane("XY")
            .workplane(offset=z_strut)
            .center((r_tc0 + r_exit) / 2.0, 0.0)
            .box(r_shroud - r_tc0 + 6.0, 1.4, 8.0)
            .rotate((0, 0, 0), (0, 0, 1), ang)
        )
        nozzle = nozzle.union(strut)
    return nozzle


def main():
    parts_spec = [
        # (name, builder, is_purchased, material, color_rgb)
        ("01_intake_bellmouth", make_intake_bellmouth, False, "Al 6061-T6", (0.72, 0.78, 0.85)),
        ("02_compressor_housing", make_compressor_housing, False, "Al 7075-T6", (0.58, 0.68, 0.78)),
        ("03_purchased_compressor_wheel", make_compressor_wheel, True, "Billet Aluminum (TurboSystems 40/52mm)", (0.20, 0.55, 0.88)),
        ("04_diffuser_vane_ring", make_diffuser_vane_ring, False, "Al 7075-T6", (0.45, 0.60, 0.74)),
        ("05_compressor_nut", make_compressor_nut, False, "Alloy Steel", (0.35, 0.35, 0.40)),
        ("06_main_shaft", make_main_shaft, False, "4340 Steel", (0.30, 0.32, 0.36)),
        ("07_shaft_tunnel", make_shaft_tunnel, False, "4140 Steel", (0.48, 0.50, 0.54)),
        ("08_purchased_front_bearing", lambda: make_bearing(P.z_front_brg_center), True, "GRW D608/602839 Hybrid Ceramic", (0.95, 0.72, 0.15)),
        ("09_purchased_rear_bearing", lambda: make_bearing(P.z_rear_brg_center), True, "GRW D608/602839 Hybrid Ceramic", (0.95, 0.72, 0.15)),
        ("10_purchased_preload_spring", make_preload_spring, True, "Spring Steel (22mm Wave Spring)", (0.85, 0.55, 0.15)),
        ("11_bearing_spacer_sleeve", make_bearing_spacer_sleeve, False, "Alloy Steel", (0.42, 0.44, 0.48)),
        ("12_combustor_outer_liner", make_combustor_outer_liner, False, "Inconel 625 (0.8mm sheet)", (0.82, 0.42, 0.25)),
        ("13_combustor_inner_liner", make_combustor_inner_liner, False, "Inconel 625 (0.8mm sheet)", (0.85, 0.48, 0.30)),
        ("14_combustor_dome", make_combustor_dome, False, "Inconel 625 (0.8mm sheet)", (0.78, 0.38, 0.22)),
        ("15_fuel_manifold_ring", make_fuel_manifold_ring, False, "316 Stainless Steel", (0.70, 0.72, 0.74)),
        ("16_vaporizer_injectors", make_vaporizer_injectors, False, "Inconel 625 (6x 4mm tube)", (0.90, 0.52, 0.20)),
        ("17_purchased_glow_plug", make_glow_plug, True, "O.S. #8 Glow Plug (1/4-32)", (0.85, 0.70, 0.25)),
        ("18_purchased_fuel_fitting", make_fuel_fitting, True, "Festo M5-4mm Push-In", (0.15, 0.45, 0.85)),
        ("19_lube_line", make_lube_line, False, "316 Stainless Tube", (0.65, 0.68, 0.70)),
        ("20_purchased_ngv_ring", make_ngv_ring, True, "Cast Superalloy (AliExpress 54mm NGV)", (0.78, 0.26, 0.22)),
        ("21_purchased_turbine_wheel", make_turbine_wheel, True, "Cast 713C (AliExpress 54mm Rotor)", (0.92, 0.22, 0.18)),
        ("22_turbine_nut", make_turbine_nut, False, "Inconel 718", (0.55, 0.25, 0.25)),
        ("23_outer_casing", make_outer_casing, False, "321 Stainless Steel (3in OD tube)", (0.62, 0.65, 0.68)),
        ("24_exhaust_nozzle", make_exhaust_nozzle, False, "Inconel 625 (0.8mm sheet)", (0.72, 0.35, 0.28)),
    ]

    assy = cq.Assembly(name="Beethoven5_MicroGasTurbine")
    manifest = []
    all_shapes = []

    for name, fn, is_purch, mat, rgb in parts_spec:
        print(f"Building {name}...", flush=True)
        shape = fn()
        all_shapes.append(shape)
        assy.add(shape, name=name, color=cq.Color(*rgb, 1.0))

        stl_path = os.path.join(STL_DIR, f"{name}.stl")
        cq.exporters.export(shape, stl_path, tolerance=0.05, angularTolerance=0.15)

        step_path = None
        if not is_purch:
            step_path = os.path.join(STEP_DIR, f"{name}.step")
            cq.exporters.export(shape, step_path)

        bb = shape.val().BoundingBox()
        manifest.append({
            "name": name,
            "purchased": is_purch,
            "material": mat,
            "color_rgb": list(rgb),
            "step": step_path,
            "stl": stl_path,
            "bbox_mm": {
                "x": [round(bb.xmin, 2), round(bb.xmax, 2)],
                "y": [round(bb.ymin, 2), round(bb.ymax, 2)],
                "z": [round(bb.zmin, 2), round(bb.zmax, 2)],
            },
        })

    assy_step = os.path.join(STEP_DIR, "beethoven5_assembly.step")
    print(f"Exporting assembly STEP -> {assy_step}", flush=True)
    assy.save(assy_step)

    assy_stl = os.path.join(STL_DIR, "beethoven5_assembly.stl")
    print(f"Exporting assembly STL -> {assy_stl}", flush=True)
    compound = cq.Compound.makeCompound([s.val() for s in all_shapes])
    cq.exporters.export(compound, assy_stl, tolerance=0.08, angularTolerance=0.2)

    manifest_path = os.path.join(BASE_DIR, "parts_manifest.json")
    with open(manifest_path, "w") as f:
        json.dump({"params": P.summary_dict(), "parts": manifest}, f, indent=2)
    print(f"Done! {len(manifest)} parts built. Overall: {P.casing_od} mm OD x {P.total_length} mm L")


if __name__ == "__main__":
    main()
