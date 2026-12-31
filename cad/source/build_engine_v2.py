#!/usr/bin/env python3
"""
Full 40 N microturbine assembly, v2:
 - real NGV ring and turbine wheel (replacing placeholders)
 - diffuser family: common backplate + ring A + seat spacer A, shifted +4 mm so the
   impeller stays in its original position and the ring-A vane roots line up with the impeller exit
 - bearing tunnel (26 mm OD, two 608 seats), shaft, two 608 bearings, bearing spacer
 - separate glow-plug boss, fuel fitting, EGT boss, starter mount
Every component is exported as its own STEP and STL.

Coordinates: Z engine axis, +Z toward nozzle. Impeller back face at Z = 3.0.
"""
import math, os, json, shutil
import cadquery as cq
from cadquery import Vector

import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_turbine_stage as st

OUT = "/workspace/turbine_cad/out_parts"
FAM = os.path.join(OUT, "diffuser_family")
OLD = os.path.join(OUT, "old_placeholders")
DIFF_SHIFT = 4.0

def load(path):
    return cq.importers.importStep(path).val()

def cyl(r, h, z0=0.0, x=0.0, y=0.0, d=(0, 0, 1)):
    return cq.Solid.makeCylinder(r, h, Vector(x, y, z0), Vector(*d))

def tube(ro, ri, h, z0=0.0):
    return cyl(ro, h, z0).cut(cyl(ri, h + 2, z0 - 1))

def radial_cyl(r, length, r0, z, ang_deg):
    c = cq.Solid.makeCylinder(r, length, Vector(r0, 0, z), Vector(1, 0, 0))
    return c.rotate((0, 0, 0), (0, 0, 1), ang_deg)

def one(s):
    ss = s.Solids()
    return ss[0] if len(ss) == 1 else s

# ------------------------------------------------------------------ new parts
TUN = dict(od=26.0, seat_d=22.05, z0=4.5, z1=104.0, seat_len=7.2,
           front_seat_z=8.0, rear_seat_end=100.0)

def build_tunnel():
    T = TUN
    body = tube(T['od'] / 2, 9.0, T['z1'] - T['z0'], T['z0'])
    # bearing seats 22.05 dia from each end
    body = body.cut(cyl(T['seat_d'] / 2, T['front_seat_z'] + 7.0 - T['z0'] + 0.2, T['z0'] - 0.01))  # seat covers front bearing 8..15
    body = body.cut(cyl(T['seat_d'] / 2, T['seat_len'], T['rear_seat_end'] - T['seat_len'] + 0.01))
    return one(body.clean())

def build_bearing(z0):
    # GRW D608: 8 x 22 x 7, modelled as a plain ring
    return tube(22.0 / 2, 8.0 / 2, 7.0, z0)

def build_bearing_spacer():
    z0 = TUN['front_seat_z'] + 7.0
    z1 = TUN['rear_seat_end'] - 7.0
    return tube(12.0 / 2, 8.2 / 2, z1 - z0, z0)

def build_shaft():
    # 6 mm front end through impeller, 8 mm journals through bearings, 6 mm rear end through turbine
    z_front = -24.0
    z_step1 = 6.0
    z_step2 = 104.0
    z_rear = 121.0
    s = cyl(5.98 / 2, z_step1 - z_front, z_front)
    s = s.fuse(cyl(7.98 / 2, z_step2 - z_step1, z_step1))
    s = s.fuse(cyl(5.98 / 2, z_rear - z_step2, z_step2))
    return one(s.clean())

CASING_OR = 107.4 / 2 + 1.8   # 55.5

def build_glow_boss():
    # 1/4-32 glow plug boss, radial, into combustor primary zone (primary holes at z = 38.5)
    z = 38.5
    boss = radial_cyl(5.0, 9.0, CASING_OR, z, 90.0)
    boss = boss.cut(radial_cyl(6.35 / 2, 12.0, CASING_OR - 2.0, z, 90.0))
    return one(boss)

def build_fuel_fitting():
    # fuel inlet fitting, bore 4.2 for 4 mm tube (3 mm tube alternative: bore 3.2), near fuel manifold ring z ~ 14
    z = 14.0
    f = radial_cyl(4.0, 10.0, CASING_OR, z, 270.0)
    f = f.cut(radial_cyl(4.2 / 2, 13.0, CASING_OR - 2.5, z, 270.0))
    return one(f)

def build_egt_boss():
    # thermocouple / EGT port near the nozzle, just downstream of the turbine
    z = 113.0
    b = radial_cyl(3.5, 8.0, CASING_OR, z, 0.0)
    b = b.cut(radial_cyl(3.2 / 2, 11.0, CASING_OR - 2.5, z, 0.0))
    return one(b)

def build_starter_mount():
    # simple starter mount ring on the inlet cover nose (nose outer radius ~33.3 at z=-29)
    z0 = -29.0
    ring = tube(44.0, 35.2, 4.0, z0)  # clears nose outer radius up to 34.9 at z=-25
    for k in range(3):
        a = math.radians(90 + 120 * k)
        ring = ring.cut(cyl(1.7, 6.0, z0 - 1, 39.6 * math.cos(a), 39.6 * math.sin(a)))
    return one(ring)

def cut_casing_ports(cas):
    cas = cas.cut(radial_cyl(6.35 / 2, 6.0, 50.0, 38.5, 90.0))
    cas = cas.cut(radial_cyl(4.2 / 2, 6.0, 50.0, 14.0, 270.0))
    cas = cas.cut(radial_cyl(3.2 / 2, 6.0, 50.0, 113.0, 0.0))
    return one(cas.clean())

# ------------------------------------------------------------------ export
results = {}

def export(shape, name, folder=OUT):
    step = os.path.join(folder, name + ".step")
    stl = os.path.join(folder, name + ".stl")
    cq.exporters.export(cq.Workplane().add(shape), step)
    cq.exporters.export(cq.Workplane().add(shape), stl, tolerance=0.04, angularTolerance=0.15)
    sols = shape.Solids()
    valid = bool(shape.isValid() and all(s.isValid() for s in sols))
    vol = sum(s.Volume() for s in sols)
    bb = shape.BoundingBox()
    results[name] = dict(valid=valid, solids=len(sols), volume_mm3=round(vol, 1),
                         z=[round(bb.zmin, 2), round(bb.zmax, 2)], step=step, stl=stl)
    print(f"{name}: valid={valid} solids={len(sols)} vol={vol:.1f} z=[{bb.zmin:.2f},{bb.zmax:.2f}]", flush=True)
    return step

def main():
    os.makedirs(OLD, exist_ok=True)
    for n in ("07_ngv_ring_PLACEHOLDER", "08_turbine_wheel_PLACEHOLDER"):
        for ext in (".step", ".stl"):
            src = os.path.join(OUT, n + ext)
            if os.path.exists(src):
                shutil.move(src, os.path.join(OLD, n + ext))

    parts = {}   # name -> shape in assembled position

    # existing parts
    parts['01_compressor_impeller'] = load(os.path.join(OUT, '01_compressor_impeller.step'))
    parts['05_inlet_compressor_cover'] = load(os.path.join(OUT, '05_inlet_compressor_cover.step'))

    # diffuser family, shifted
    parts['02a_diffuser_common_backplate'] = load(os.path.join(FAM, '00_common_backplate.step')).translate((0, 0, DIFF_SHIFT))
    parts['02b_diffuser_ring_A_66mm'] = load(os.path.join(FAM, 'ring_A_66mm_KJ66.step')).translate((0, 0, DIFF_SHIFT))
    parts['02c_impeller_seat_spacer_A'] = load(os.path.join(FAM, 'spacer_A_66mm_KJ66_h0.7.step')).translate((0, 0, DIFF_SHIFT))

    # combustor split into separate components
    comb = load(os.path.join(OUT, '03_combustor_flame_tube.step'))
    sols = sorted(comb.Solids(), key=lambda s: -s.Volume())
    parts['03_combustor_liner'] = sols[0]
    sticks = [s for s in sols[1:] if 600 < s.Volume() < 800]
    ring = [s for s in sols[1:] if s.Volume() > 2000]
    needles = [s for s in sols[1:] if s.Volume() < 50]
    sticks = sorted(sticks, key=lambda s: -math.atan2(s.Center().y, s.Center().x))
    for i, s in enumerate(sticks, 1):
        parts[f'03s{i}_vaporizer_stick'] = s
    parts['03r_fuel_manifold_ring'] = ring[0]
    needles = sorted(needles, key=lambda s: -math.atan2(s.Center().y, s.Center().x))
    for i, s in enumerate(needles, 1):
        parts[f'03n{i}_fuel_needle'] = s

    # hollow manifold with inlet feed tube, and hollow fuel needles
    from build_fuel_rail import build_fuel_parts
    parts.update(build_fuel_parts())

    # enlarged nozzle shell, tail cone and separate perforated liner
    import build_nozzle_liner
    noz, nozzle_liner, tail, nozzle_info = build_nozzle_liner.build()
    parts['06_exit_nozzle'] = noz
    parts['06b_tail_cone'] = tail
    parts['06c_nozzle_perforated_liner'] = nozzle_liner

    # casing with port holes
    cas = load(os.path.join(OUT, '04_casing_body.step'))
    parts['04_casing_body'] = cut_casing_ports(cas)

    # stage
    print('building NGV...', flush=True)
    ngv, _ = st.build_ngv()
    parts['07_ngv_ring'] = ngv
    print('building turbine...', flush=True)
    rot, _ = st.build_rotor()
    parts['08_turbine_wheel'] = rot

    parts['09_bearing_tunnel'] = build_tunnel()
    parts['10_shaft'] = build_shaft()
    parts['11a_bearing_front_608'] = build_bearing(TUN['front_seat_z'])
    parts['11b_bearing_rear_608'] = build_bearing(TUN['rear_seat_end'] - 7.0)
    parts['12_bearing_spacer'] = build_bearing_spacer()
    parts['13_glow_plug_boss'] = build_glow_boss()
    parts['14_fuel_inlet_fitting'] = build_fuel_fitting()
    parts['15_egt_sensor_boss'] = build_egt_boss()
    parts['16_starter_mount'] = build_starter_mount()

    from build_fuel_rail import mount_vaporizers, add_feed_order
    mount_vaporizers(parts)
    from build_engine_ports import build_ports
    build_ports(parts)
    parts = add_feed_order(parts, parts['14b_fuel_feed_tube'])

    for name, shp in parts.items():
        export(shp, name)
        if name == '06b_tail_cone':
            from build_tail_cone import export as export_tail
            export_tail(shp)

    # assembly
    assy = cq.Assembly(name="microturbine_40N_v2")
    for name, shp in parts.items():
        assy.add(shp, name=name)
    astep = os.path.join(OUT, "00_assembly_microturbine_40N.step")
    assy.export(astep)
    comp = cq.Compound.makeCompound(list(parts.values()))
    astl = os.path.join(OUT, "00_assembly_microturbine_40N.stl")
    cq.exporters.export(cq.Workplane().add(comp), astl, tolerance=0.06, angularTolerance=0.2)
    print('assembly written', astep, astl, flush=True)

    # overlap check
    import itertools
    overlaps = []
    overlap_pairs_checked = 0
    names = list(parts)
    bbs = {n: parts[n].BoundingBox() for n in names}
    for a, b in itertools.combinations(names, 2):
        ba, bb = bbs[a], bbs[b]
        if ba.zmax < bb.zmin - 1e-6 or bb.zmax < ba.zmin - 1e-6:
            continue
        if ba.xmax < bb.xmin or bb.xmax < ba.xmin or ba.ymax < bb.ymin or bb.ymax < ba.ymin:
            continue
        try:
            overlap_pairs_checked += 1
            v = sum(s.Volume() for s in parts[a].intersect(parts[b]).Solids())
        except Exception as e:
            overlaps.append((a, b, 'error ' + str(e)))
            continue
        if v > 0.01:
            overlaps.append((a, b, round(v, 3)))
    print('OVERLAPS:', overlaps, flush=True)

    with open(os.path.join(OUT, 'validation.json'), 'w') as f:
        json.dump(dict(parts=results, overlaps=overlaps, diffuser_shift=DIFF_SHIFT,
                       assembly=[astep, astl], nozzle_liner=nozzle_info,
                       overlap_check=dict(total_pairs=len(names)*(len(names)-1)//2,
                                          boolean_pairs=overlap_pairs_checked,
                                          separated_by_bounding_boxes=len(names)*(len(names)-1)//2-overlap_pairs_checked,
                                          threshold_mm3=0.01)), f, indent=2, default=str)
    from build_fuel_rail import write_no_cover, metadata
    no_cover = write_no_cover(list(parts))
    with open(os.path.join(OUT, 'validation.json')) as fh:
        validation = json.load(fh)
    validation['fuel_system'] = metadata(parts, no_cover)
    from build_engine_ports import port_report
    validation['fuel_system']['ports'] = port_report(parts)
    with open(os.path.join(OUT, 'validation.json'), 'w') as fh:
        json.dump(validation, fh, indent=2, default=str)
    write_mass_report(results)
    print('done', flush=True)

def write_mass_report(parts):
    dens = {'al7075': 2.81, 'al6061': 2.70, 'inconel713C': 7.91,
            'steel': 7.85, 'bearing_steel_approx': 7.0}
    rep = {}
    total = 0.0
    for n, p in parts.items():
        if n.startswith(('01', '02', '05')):
            ms = ['al7075']
        elif n.startswith(('03', '06', '07', '08')):
            ms = ['inconel713C']
        elif n.startswith('04'):
            ms = ['al6061', 'steel']
        elif n.startswith('11'):
            ms = ['bearing_steel_approx']
        else:
            ms = ['steel']
        if n in ('06b_tail_cone', '06d_tail_cone_struts'):
            ms = ['inconel625']
            dens['inconel625'] = 8.44
        mass = {k: round(p['volume_mm3'] / 1000 * dens[k], 2) for k in ms}
        rep[n] = dict(valid=p['valid'], solids=p['solids'],
                      volume_cm3=round(p['volume_mm3'] / 1000, 3), mass_g=mass)
        total += p['volume_mm3'] / 1000 * dens[ms[0]]
    rep['_total_g_primary_material'] = round(total, 1)
    rep['_density_note'] = ('g/cm3: Al7075 2.81, Al6061 2.70, Inconel 713C 7.91, '
                            'Inconel 625 8.44, steel 7.85, bearing estimate 7.0 (rings only, no balls modelled separately)')
    with open(os.path.join(OUT, 'mass_report.json'), 'w') as f:
        json.dump(rep, f, indent=2)


if __name__ == "__main__":
    main()
