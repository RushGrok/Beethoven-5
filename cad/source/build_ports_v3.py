#!/usr/bin/env python3
"""v3: finished fuel fittings and casing ports with threads on both sides.
Loads the v2 STEP parts (backup) and replaces the crude port cylinders.
Threads are cosmetic: external threads modelled at major dia with helical grooves,
internal threads modelled at the tap-drill (minor) dia with a thread callout.
Coordinates: Z engine axis, +Z toward nozzle."""
import math, os, json, sys, itertools, shutil
import cadquery as cq
from cadquery import Vector

SRC = sys.argv[1] if len(sys.argv) > 1 else "/workspace/fuel_ports/backup_out_parts"
OUT = "/workspace/turbine_cad/out_parts"
STL_TOL = float(os.environ.get("STL_TOL", "0.04"))
STL_ANG = float(os.environ.get("STL_ANG", "0.15"))

RO_C, RI_C = 55.5, 53.7

def load(n):
    return cq.importers.importStep(os.path.join(SRC, n + ".step")).val()

def one(s):
    ss = s.Solids()
    return ss[0] if len(ss) == 1 else s

def place(shape, ang, z):
    """local frame: +X outward radial, origin on engine axis at height z; rotate about Z by ang."""
    return shape.rotate((0, 0, 0), (0, 0, 1), ang).translate((0, 0, z))

def lcyl(r, x0, x1, y=0.0, z=0.0):
    return cq.Solid.makeCylinder(r, x1 - x0, Vector(x0, y, z), Vector(1, 0, 0))

def lcone(r0, r1, x0, x1):
    return cq.Solid.makeCone(r0, r1, x1 - x0, Vector(x0, 0, 0), Vector(1, 0, 0))

def hexp(af, x0, x1, chamfer=0.4):
    R = af / math.sqrt(3)
    h = cq.Workplane("YZ", origin=(x0, 0, 0)).polygon(6, 2 * R).extrude(x1 - x0).val()
    if chamfer:
        # chamfer both end rims with cones
        c1 = lcone(R + 0.01 - chamfer, R + 0.01, x0, x0 + chamfer)
        outer1 = lcyl(R + 1, x0 - 0.01, x0 + chamfer).cut(c1)
        c2 = lcone(R + 0.01, R + 0.01 - chamfer, x1 - chamfer, x1)
        outer2 = lcyl(R + 1, x1 - chamfer, x1 + 0.01).cut(c2)
        h = h.cut(outer1).cut(outer2)
    return one(h.clean())

def helix_grooves(body, r_major, x0, x1, pitch, depth):
    """cosmetic external thread: helical triangular groove."""
    try:
        L = x1 - x0
        path = cq.Wire.makeHelix(pitch, L + pitch, r_major - depth * 0.35)
        prof = (cq.Workplane("XZ").polyline([(r_major - depth, -pitch * 0.42), (r_major + 0.3, -pitch * 0.05),
                                            (r_major + 0.3, pitch * 0.05), (r_major - depth, pitch * 0.42)])
                .close().val())
        # profile plane: build in XZ at helix start
        start = path.Edges()[0] if hasattr(path, 'Edges') else path
        groove = cq.Solid.sweep(prof, [], path, makeSolid=True, isFrenet=True)
        groove = groove.translate((0, 0, x0 - pitch / 2))
        groove = groove.rotate((0, 0, 0), (0, 1, 0), 90)  # +Z -> +X
        cut = body.cut(groove)
        cut = one(cut.clean())
        if cut.isValid() and len(cut.Solids()) == 1:
            return cut, True
    except Exception as e:
        print("helix failed", e, flush=True)
    return body, False

def thread_rings(body, r_major, x0, x1, pitch, depth):
    """fallback cosmetic thread: annular grooves."""
    x = x0 + pitch * 0.5
    while x < x1 - pitch * 0.3:
        g = lcone(r_major + 0.2, r_major - depth, x - pitch * 0.3, x).fuse(lcone(r_major - depth, r_major + 0.2, x, x + pitch * 0.3))
        body = body.cut(g)
        x += pitch
    return one(body.clean())

def ext_thread(body, r_major, x0, x1, pitch, depth=None):
    depth = depth or 0.6 * pitch
    b, ok = helix_grooves(body, r_major, x0, x1, pitch, depth)
    if not ok:
        b = thread_rings(body, r_major, x0, x1, pitch, depth)
    return b, ok

THREAD_LOG = {}

# ------------------------------------------------------------------ casing
PORTS = {
    # name: angle, z, tap drill dia (minor), boss OD, boss outer r, spotface dia
    'fuel': dict(ang=270.0, z=14.0, drill=5.0, boss_od=10.0, boss_r1=58.3, spot_d=9.0, old_hole=4.2),
    'glow': dict(ang=90.0, z=38.5, drill=7.0, boss_od=12.0, boss_r1=58.5, spot_d=11.0, old_hole=6.35),
    'egt':  dict(ang=0.0, z=113.0, drill=5.0, boss_od=9.0, boss_r1=58.0, spot_d=8.2, old_hole=3.2),
}

def weld_fillet(rb, r_start=RO_C - 0.2, leg=1.0):
    """concave weld bead around a radial boss: revolve a profile in the (r, axial) plane."""
    # profile in local X (radial) / local Z (axial offset)
    pts = [(r_start, rb), (r_start, rb + leg), (r_start + leg, rb)]
    wp = cq.Workplane("XZ").polyline(pts).close()
    # concave arc from (r_start, rb+leg) to (r_start+leg, rb)
    solid = cq.Solid.revolve(cq.Wire.assembleEdges([
        cq.Edge.makeLine(Vector(r_start, 0, rb), Vector(r_start, 0, rb + leg)),
        cq.Edge.makeThreePointArc(Vector(r_start, 0, rb + leg), Vector(r_start + 0.3 * leg, 0, rb + 0.3 * leg), Vector(r_start + leg, 0, rb)),
        cq.Edge.makeLine(Vector(r_start + leg, 0, rb), Vector(r_start, 0, rb)),
    ]), [], 360, Vector(0, 0, 0), Vector(1, 0, 0))
    return solid

def build_casing():
    cas = load('04_casing_body')
    for k, P in PORTS.items():
        rb = P['boss_od'] / 2
        boss = lcyl(rb, RO_C - 0.3, P['boss_r1'])
        boss = boss.cut(lcone(rb, rb - 0.4, P['boss_r1'] - 0.4, P['boss_r1']).fuse(lcyl(rb + 1, P['boss_r1'] - 0.4, P['boss_r1']).cut(lcone(rb, rb - 0.4, P['boss_r1'] - 0.4, P['boss_r1']))))
        fil = weld_fillet(rb)
        add = boss.fuse(fil)
        # spotface: shallow recess on boss face
        spot = lcyl(P['spot_d'] / 2, P['boss_r1'] - 0.3, P['boss_r1'] + 0.01)
        add = add.cut(spot)
        cas = cas.fuse(place(add, P['ang'], P['z']))
    for k, P in PORTS.items():
        hole = lcyl(P['drill'] / 2, RI_C - 3.0, P['boss_r1'] + 1.0)
        # thread lead-in chamfer at spotface
        lead = lcone(P['drill'] / 2, P['drill'] / 2 + 0.5, P['boss_r1'] - 0.8, P['boss_r1'] - 0.3 + 0.001)
        cas = cas.cut(place(hole.fuse(lead), P['ang'], P['z']))
    return one(cas.clean())

# ------------------------------------------------------------------ fuel
def build_fuel_fitting():
    # case-side male M6x1: tip inside casing at r=51.5, through wall and boss to r=57.9
    f = lcyl(2.45, 51.5, 58.0)
    f = f.fuse(lcyl(4.4, 58.0, 59.0))            # sealing washer seat collar
    f = f.fuse(hexp(8.0, 59.0, 63.0, 0.45))      # hex AF 8
    f = f.fuse(lcyl(2.95, 63.0, 67.5))           # outer M6x1 connection thread
    f = f.fuse(lcone(2.95, 2.0, 67.5, 68.3))     # lead chamfer
    f = f.fuse(lcyl(2.0, 68.3, 71.5))            # barb shank for 4 mm OD PU line (2.5 ID)
    f = f.fuse(lcone(2.35, 1.8, 69.2, 70.2)).fuse(lcone(2.35, 1.8, 70.6, 71.5))
    f = f.cut(lcyl(2.1, 51.0, 72.0))             # flow bore 4.2
    f = one(f.clean())
    ok1 = ok2 = 'cosmetic-plain'
    THREAD_LOG['fuel_fitting_helix'] = (ok1, ok2)
    return f

def build_fuel_washer():
    return lcyl(4.5, 58.05, 58.95).cut(lcyl(4.45, 57.9, 59.1))

def build_fuel_line_nut():
    n = hexp(8.0, 63.6, 67.6, 0.4)
    n = n.fuse(lcyl(3.6, 67.6, 69.0))
    n = n.cut(lcyl(3.0, 63.0, 69.5))   # M6 tap drill 5.0 + tube clearance
    return one(n.clean())

def build_manifold():
    Rm, ro, ri = 35.5, 1.5, 1.2
    ring = cq.Solid.makeTorus(Rm, ro, Vector(0, 0, 14.0), Vector(0, 0, 1))
    ring = ring.cut(cq.Solid.makeTorus(Rm, ri, Vector(0, 0, 14.0), Vector(0, 0, 1)))
    # inlet stub (tee) toward the fuel fitting at -Y, from ring to fitting tip
    stub_o = cq.Solid.makeCylinder(2.0, 51.45 - 35.5, Vector(0, -35.5, 14.0), Vector(0, -1, 0))
    ring = ring.fuse(stub_o)
    stub_i = cq.Solid.makeCylinder(1.2, 51.6 - 34.3, Vector(0, -34.3, 14.0), Vector(0, -1, 0))
    ring = ring.cut(stub_i)
    # needle feed holes through the outer wall, on the +Z side
    for k in range(6):
        a = math.radians(60 * k)
        c = (Rm * math.cos(a), Rm * math.sin(a), 14.0)
        d = (math.cos(a) * math.cos(math.radians(50)), math.sin(a) * math.cos(math.radians(50)), math.sin(math.radians(50)))
        h = cq.Solid.makeCylinder(0.42, 1.2, Vector(c[0] + d[0] * 0.6, c[1] + d[1] * 0.6, c[2] + d[2] * 0.6), Vector(*d))
        ring = ring.cut(h)
    ring = one(ring)
    return ring

def arc_pts(c, p_from, p_to, n=8):
    import numpy as np
    c = np.array(c); a = np.array(p_from) - c; b = np.array(p_to) - c
    ang = math.acos(max(-1, min(1, np.dot(a, b) / np.linalg.norm(a) / np.linalg.norm(b))))
    ax = np.array([0.0, 0.0, a[0]*b[1]-a[1]*b[0]])
    out = []
    for i in range(n + 1):
        t = ang * i / n
        if np.linalg.norm(ax) < 1e-9:
            v = a
        else:
            k = ax / np.linalg.norm(ax)
            v = a * math.cos(t) + np.array([-a[1], a[0]]) * math.sin(t) * (1 if ax[2] >= 0 else -1)
        out.append(tuple(c + v))
    return out

def build_needle(k):
    import numpy as np
    a = 60.0 * k
    # local 2D path in (radial, z), stick centreline at r=35.5, stick inlet z=16.5
    Rb = 1.0
    P0 = (36.65 + 0.45*math.cos(math.radians(50)), 15.25 + 0.45*math.sin(math.radians(50)))  # just off manifold wall
    # straight out along 50 deg
    u = (math.cos(math.radians(50)), math.sin(math.radians(50)))
    # corner 1: turn from direction u to +Z at radial 38.6
    # line from P0 along u; bend start where tangent meets
    # simpler: explicit points
    r_out = 38.6
    # intersection of line P0 + t u with r = r_out - Rb? compute bend geometry
    # direction u, bend of radius Rb turning to vertical.
    # centre of bend1
    # tangent point on straight: 
    t_tan = ((r_out - Rb) - P0[0]) / u[0]
    T1 = (P0[0] + u[0] * t_tan, P0[1] + u[1] * t_tan)
    C1 = (r_out - Rb, T1[1] + Rb * u[0] / max(u[1], 1e-9) * 0 + Rb * math.cos(math.radians(50)) / 1.0 * 0)
    # normal to u pointing toward +r/up side: rotate u by -90 => (u_z, -u_r)
    nrm = (u[1], -u[0])
    C1 = (T1[0] + Rb * nrm[0], T1[1] + Rb * nrm[1])
    T1b = (C1[0] + Rb, C1[1])
    z_top = 18.3
    T2a = (r_out, z_top - Rb)
    C2 = (r_out - Rb, z_top - Rb)
    T2b = (r_out - Rb, z_top)
    T3a = (35.5 + Rb, z_top)
    C3 = (35.5 + Rb, z_top - Rb)
    T3b = (35.5, z_top - Rb)
    P_end = (35.5, 17.6)
    pts = [P0, T1]
    pts += arc_pts(C1, T1, T1b)[1:]
    pts += [T2a]
    pts += arc_pts(C2, T2a, T2b)[1:]
    pts += [T3a]
    pts += arc_pts(C3, T3a, T3b)[1:]
    pts += [P_end]
    # dedupe
    clean = [pts[0]]
    for p in pts[1:]:
        if math.dist(p, clean[-1]) > 1e-4:
            clean.append(p)
    vpts = [Vector(p[0], 0, p[1]) for p in clean]
    path = cq.Wire.assembleEdges([cq.Edge.makeSpline(vpts)] if len(vpts) > 2 else [])
    # start tangent
    t0 = Vector(u[0], 0, u[1])
    outer = cq.Solid.sweep(cq.Wire.makeCircle(0.4, vpts[0], t0), [], path, makeSolid=True, isFrenet=False)
    inner = cq.Solid.sweep(cq.Wire.makeCircle(0.25, vpts[0] - t0 * 0.3, t0), [],
                           cq.Wire.assembleEdges([cq.Edge.makeLine(vpts[0] - t0 * 0.3, vpts[0]), cq.Edge.makeSpline(vpts)]),
                           makeSolid=True, isFrenet=False)
    needle = outer.cut(inner)
    # brazed ferrule where it joins the manifold
    s0 = 0.35
    f0 = Vector(P0[0] + u[0] * s0, 0, P0[1] + u[1] * s0)
    fer = cq.Solid.makeCone(0.75, 0.5, 1.3, f0, t0)
    fer = fer.cut(cq.Solid.makeCylinder(0.4, 1.5, f0 - t0 * 0.1, t0))
    needle = needle.fuse(fer)
    needle = max(needle.clean().Solids(), key=lambda s: s.Volume())
    return needle.rotate((0, 0, 0), (0, 0, 1), a)

# ------------------------------------------------------------------ glow
def build_glow_boss():
    # weld-on boss, male M8x1 into casing boss, outer hex, spotface seat
    b = lcyl(3.45, 51.0, 58.5)            # M8x1 male, tip inside casing
    b = b.fuse(lcyl(5.9, 58.5, 59.3))     # flange / washer seat
    b = b.fuse(hexp(10.0, 59.3, 63.3, 0.5))
    b = b.cut(lcyl(2.79, 50.5, 64.0))     # 1/4-32 tap drill 5.58
    b = one(b.clean())
    b, ok = ext_thread(b, 3.45, 51.5, 58.3, 1.0, 0.2)
    THREAD_LOG['glow_boss_helix'] = ok
    return b

def build_glow_plug():
    g = lcyl(2.74, 47.3, 59.5)            # 1/4-32 threaded body
    g = lcyl(2.74, 47.3, 63.35).fuse(lcyl(3.6, 63.35, 64.0))  # washer seat outside boss
    g = g.fuse(hexp(8.0, 64.0, 67.6, 0.4))
    g = g.fuse(lcyl(2.2, 67.6, 70.6))     # terminal insulator body
    g = g.fuse(lcyl(1.2, 70.6, 73.6))     # terminal stud
    g = g.cut(lcyl(1.3, 48.0, 66.0))
    # element tip: coil tube protruding into combustor annulus
    g = g.fuse(lcyl(1.25, 47.2, 49.0))
    g, ok = ext_thread(g, 2.74, 47.6, 63.2, 0.7938, 0.15)
    THREAD_LOG['glow_plug_helix'] = ok
    # helical coil suggestion on tip
    return one(g.clean())

def build_glow_washer():
    return lcyl(4.6, 63.35, 64.0).cut(lcyl(2.85, 63.2, 64.1))

# ------------------------------------------------------------------ egt
def build_egt_boss():
    b = lcyl(2.45, 52.0, 58.0)            # M6x1 male into casing boss
    b = b.fuse(lcyl(4.4, 58.0, 58.8))
    b = b.fuse(hexp(8.0, 58.8, 62.3, 0.45))
    b = b.fuse(lcyl(2.45, 62.3, 66.3))    # M5x0.8 compression thread
    b = b.fuse(lcone(2.45, 1.6, 66.3, 67.1))  # compression cone seat
    b = b.cut(lcyl(0.85, 51.5, 66.0))     # probe bore 1.7
    b = b.cut(lcone(0.85, 1.5, 66.0, 67.1))
    b = one(b.clean())
    b, ok1 = ext_thread(b, 2.45, 52.5, 57.8, 1.0, 0.2)
    b, ok2 = ext_thread(b, 2.45, 62.6, 66.1, 0.8, 0.3)
    THREAD_LOG['egt_boss_helix'] = (ok1, ok2)
    return b

def build_egt_nut():
    n = hexp(8.0, 62.9, 66.6, 0.4)
    n = n.fuse(lcone(4.0, 3.0, 66.6, 67.8))
    n = n.cut(lcyl(2.5, 62.5, 66.8))      # M5 tap drill 4.2
    n = n.cut(lcyl(0.95, 66.0, 68.2))
    return one(n.clean())

def build_egt_ferrule():
    f = lcone(1.2, 0.85, 66.45, 67.3)
    f = f.fuse(lcyl(1.2, 65.9, 66.45))
    f = f.cut(lcyl(0.8, 65.0, 67.8))
    return one(f.clean())

def build_egt_probe():
    p = lcyl(0.75, 44.0, 74.0)
    p = p.fuse(cq.Solid.makeSphere(0.75, Vector(44.0, 0, 0)))
    return one(p.clean())

def build_egt_washer():
    return lcyl(4.3, 58.05, 58.75).cut(lcyl(4.45, 57.9, 58.9))

# ------------------------------------------------------------------ main
def main():
    parts = {}
    names = sorted(f[:-5] for f in os.listdir(SRC) if f.endswith('.step') and not f.startswith('00_'))
    skip = {'02_diffuser_ring', '03_combustor_flame_tube', '03a_combustor_liner_only'}
    for n in names:
        if n in skip:
            continue
        parts[n] = load(n)
    print('loaded', len(parts), flush=True)
    parts['04_casing_body'] = build_casing()
    parts['14_fuel_inlet_fitting'] = place(build_fuel_fitting(), 270.0, 14.0)
    parts['14b_fuel_sealing_washer'] = place(build_fuel_washer(), 270.0, 14.0)
    parts['14c_fuel_line_nut'] = place(build_fuel_line_nut(), 270.0, 14.0)
    parts['03r_fuel_manifold_ring'] = build_manifold()
    for k in range(6):
        parts[f'03n{k+1}_fuel_needle'] = build_needle(k)
    parts['13_glow_plug_boss'] = place(build_glow_boss(), 90.0, 38.5)
    parts['13b_glow_plug'] = place(build_glow_plug(), 90.0, 38.5)
    parts['13c_glow_plug_washer'] = place(build_glow_washer(), 90.0, 38.5)
    parts['15_egt_sensor_boss'] = place(build_egt_boss(), 0.0, 113.0)
    parts['15b_egt_compression_nut'] = place(build_egt_nut(), 0.0, 113.0)
    parts['15c_egt_ferrule'] = place(build_egt_ferrule(), 0.0, 113.0)
    parts['15d_egt_probe'] = place(build_egt_probe(), 0.0, 113.0)
    parts['15e_egt_sealing_washer'] = place(build_egt_washer(), 0.0, 113.0)
    print('built', THREAD_LOG, flush=True)

    results = {}
    for name in sorted(parts):
        shp = parts[name]
        cq.exporters.export(cq.Workplane().add(shp), os.path.join(OUT, name + '.step'))
        cq.exporters.export(cq.Workplane().add(shp), os.path.join(OUT, name + '.stl'), tolerance=STL_TOL, angularTolerance=STL_ANG)
        sols = shp.Solids()
        valid = bool(shp.isValid() and all(s.isValid() for s in sols))
        bb = shp.BoundingBox()
        results[name] = dict(valid=valid, solids=len(sols), volume_mm3=round(sum(s.Volume() for s in sols), 1),
                             z=[round(bb.zmin, 2), round(bb.zmax, 2)])
        print(f"{name}: valid={valid} solids={len(sols)} vol={results[name]['volume_mm3']}", flush=True)

    assy = cq.Assembly(name="microturbine_40N_v3")
    for name in sorted(parts):
        assy.add(parts[name], name=name)
    assy.export(os.path.join(OUT, "00_assembly_microturbine_40N.step"))
    comp = cq.Compound.makeCompound([parts[n] for n in sorted(parts)])
    cq.exporters.export(cq.Workplane().add(comp), os.path.join(OUT, "00_assembly_microturbine_40N.stl"), tolerance=max(STL_TOL, 0.02), angularTolerance=max(STL_ANG, 0.1))
    print('assembly written', flush=True)

    overlaps = []
    checked = 0
    ns = sorted(parts)
    bbs = {n: parts[n].BoundingBox() for n in ns}
    for a, b in itertools.combinations(ns, 2):
        ba, bb = bbs[a], bbs[b]
        if ba.zmax < bb.zmin - 1e-6 or bb.zmax < ba.zmin - 1e-6: continue
        if ba.xmax < bb.xmin or bb.xmax < ba.xmin or ba.ymax < bb.ymin or bb.ymax < ba.ymin: continue
        checked += 1
        try:
            v = sum(s.Volume() for s in parts[a].intersect(parts[b]).Solids())
        except Exception as e:
            overlaps.append((a, b, 'error ' + str(e))); continue
        if v > 0.01:
            overlaps.append((a, b, round(v, 3)))
    print('OVERLAPS:', overlaps, flush=True)
    old = json.load(open(os.path.join(SRC, 'validation.json')))
    old['parts'].update(results)
    old['overlaps'] = overlaps
    old['assembly_solids'] = len(parts)
    old['thread_model'] = THREAD_LOG
    json.dump(old, open(os.path.join(OUT, 'validation.json'), 'w'), indent=2, default=str)
    print('done', len(parts), flush=True)

if __name__ == '__main__':
    main()
