#!/usr/bin/env python3
"""
Modular diffuser family for the 40 N KJ66-class micro gas turbine.

One common backplate (fixed pilot, bolt pattern, casing seat, straighteners) and
interchangeable diffuser rings, each 10 mm overall axial thickness, for:
  A  66 mm KJ66 wheel        B  52 mm wheel
  C  40 mm wheel             D  71 mm upgrade wheel (Ling et al.)

Coordinates: Z = engine axis, +Z toward the nozzle (same as build_turbine.py).
The common backplate front face (ring seating face) is Z = 0. Rings sit on the
front side (negative Z). Straighteners are on the back side (positive Z).

Run:  /workspace/turbine_cad/venv/bin/python /workspace/turbine_cad/scripts/build_diffuser_family.py
"""
import math, os, json
import numpy as np
import cadquery as cq
from cadquery import Vector, Wire, Edge
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from vane_profiles import airfoil, ring_camber

OUT = "/workspace/turbine_cad/out_parts/diffuser_family"

# ---------------------------------------------------------------- design point
M_REF, D_REF = 0.126, 66.0      # baseline mass flow and wheel diameter
U2 = 273.0                     # tip speed for PR ~1.56 with work coefficient 0.72
MU = 0.72
RHO2 = 1.30                    # impeller-exit density, baseline triangle (kg/m3)
BLOCK = 0.92                   # exit blockage factor used in the baseline triangle
ALPHA_BASELINE = 67.0          # established baseline diffuser channel angle
# cambered airfoil vanes (v2): LE metal angle = baseline flow angle + 1 deg incidence, TE turned toward radial
VANE = dict(incidence=1.0, te_angle=40.0, le_radius=0.40, te_radius=0.25, t_max=2.4)
# axial straighteners (v2): cambered, LE aligned with remaining swirl (~25 deg from axial), TE axial
STRAIGHT = dict(le_angle=25.0, te_angle=0.0, le_radius=0.30, te_radius=0.20, t_max=1.4)

# ---------------------------------------------------------------- interface
IF = dict(
    ring_od=102.0,          # ring and backplate body OD; flow turns axial outside this
    ring_axial=10.0,        # overall axial thickness of every ring
    pilot_d=90.0,           # common pilot diameter (annular boss on backplate, recess in ring)
    pilot_boss_id=87.0,     # annular boss, outside the largest ring bore (71.4)
    pilot_h=1.5,            # boss height
    pilot_clear=0.1,        # radial clearance on the recess
    recess_depth=1.7,
    bc_d=98.0,              # ring-to-backplate bolt circle
    n_bolts=6,
    bolt_clear_d=2.9,       # M2.5 clearance in the ring
    tap_drill_d=2.05,       # M2.5 tap drill in the backplate
    cbore_d=4.6,            # counterbore for M2.5 socket head
    cbore_depth=2.6,
    vane_te_d=94.0,         # common vane trailing-edge diameter (inside the bolt circle)
    plate_t=6.0,
    plate_od=102.0,
    tunnel_bore_d=26.3,        # clears 26 mm bearing-tunnel hub (was 16)
    casing_id=107.4,
    n_lugs=4, lug_r=53.35, lug_w=10.0, lug_hole_d=3.4,
    n_straight=18, straight_t=1.2, straight_len=12.0,
    div_deg=9.0,
    vane_le_t=1.0,
    disk_back_t=3.0,        # assumed impeller back-disk thickness, all wheels
    back_clear=0.3,
    spacer_od=36.0,         # impeller seat spacer, fits inside smallest ring bore
)

RINGS = [
    # key, label, wheel tip dia, exit blade height, vane count, angle override
    dict(key="A", label="66mm_KJ66", tip_d=66.0, b2=6.0, n_vanes=15, alpha=ALPHA_BASELINE, bore_shaft=6.0),
    dict(key="B", label="52mm", tip_d=52.0, b2=4.5, n_vanes=13, alpha=None, bore_shaft=4.0),
    dict(key="C", label="40mm", tip_d=40.0, b2=3.5, n_vanes=11, alpha=None, bore_shaft=4.0),
    dict(key="D", label="71mm_upgrade", tip_d=71.0, b2=6.2, n_vanes=17, alpha=None, bore_shaft=6.0),
]


def triangle(tip_d, b2):
    m = M_REF * (tip_d / D_REF) ** 2
    Cr = m / (RHO2 * math.pi * tip_d / 1000 * b2 / 1000 * BLOCK)
    Ct = MU * U2
    alpha = math.degrees(math.atan2(Ct, Cr))
    rpm = U2 / (math.pi * tip_d / 1000) * 60
    return dict(mass_flow=m, Cr=Cr, Ct=Ct, alpha=alpha, rpm=rpm)


# ---------------------------------------------------------------- helpers
def cyl(r, h, z0=0.0, x=0.0, y=0.0):
    return cq.Solid.makeCylinder(r, h, Vector(x, y, z0), Vector(0, 0, 1))


def tube(r_out, r_in, h, z0=0.0):
    return cyl(r_out, h, z0).cut(cyl(r_in, h + 2, z0 - 1))


def one(shape):
    s = shape.Solids()
    return s[0] if len(s) == 1 else shape


def line_circle(p, d, r):
    a = d @ d; b = 2 * p @ d; c = p @ p - r * r
    disc = b * b - 4 * a * c
    if disc < 0:
        return []
    sq = math.sqrt(disc)
    return [p + t * d for t in ((-b - sq) / (2 * a), (-b + sq) / (2 * a))]


def rot2(v, a):
    return np.array([v[0] * math.cos(a) - v[1] * math.sin(a), v[0] * math.sin(a) + v[1] * math.cos(a)])


def vane_polys(N, r_le, r_te, alpha_deg, div_deg, vane_le_t):
    alpha = math.radians(alpha_deg); div = math.radians(div_deg / 2)
    pitch = 2 * math.pi * r_le / N
    throat = pitch * math.cos(alpha) - vane_le_t
    half = throat / 2
    walls = []
    for i in range(N):
        phi = 2 * math.pi * i / N
        rad = np.array([math.cos(phi), math.sin(phi)]); tan = np.array([-math.sin(phi), math.cos(phi)])
        d = math.cos(alpha) * rad + math.sin(alpha) * tan
        n = np.array([-d[1], d[0]])
        C = r_le * rad
        walls.append(((C + n * half, rot2(d, div)), (C - n * half, rot2(d, -div))))
    polys = []
    for i in range(N):
        p1, d1 = walls[i][0]
        p2, d2 = walls[(i + 1) % N][1]
        pick_in = lambda p, d: min(line_circle(p, d, r_le), key=lambda q: np.linalg.norm(q - p))
        pick_out = lambda p, d: max(line_circle(p, d, r_te), key=lambda q: (q - p) @ d)
        polys.append([pick_in(p1, d1), pick_out(p1, d1), pick_out(p2, d2), pick_in(p2, d2)])
    return polys, throat


def bolt_angles():
    return [360.0 * k / IF['n_bolts'] + 180.0 / IF['n_bolts'] for k in range(IF['n_bolts'])]



def _dedupe(P, tol=1e-4):
    out = [P[0]]
    for q in P[1:]:
        if np.linalg.norm(q - out[-1]) > tol:
            out.append(q)
    if np.linalg.norm(out[0] - out[-1]) < tol:
        out = out[:-1]
    return np.array(out)


def _rot(P, a):
    c, s_ = math.cos(a), math.sin(a)
    return np.c_[P[:, 0] * c - P[:, 1] * s_, P[:, 0] * s_ + P[:, 1] * c]


def _densify(P, step=0.02):
    Q = np.vstack([P, P[0]])
    out = []
    for i in range(len(Q) - 1):
        dd = np.linalg.norm(Q[i + 1] - Q[i])
        n = max(1, int(dd / step))
        for k in range(n):
            out.append(Q[i] + (Q[i + 1] - Q[i]) * k / n)
    return np.array(out)


def min_gap(P, N):
    """Minimum distance between neighbouring vanes (throat width)."""
    from scipy.spatial import cKDTree
    A = _densify(P)
    B = _rot(A, 2 * math.pi / N)
    dist, idx = cKDTree(B).query(A)
    i = int(dist.argmin())
    return float(dist[i]), A[i], B[idx[i]]


def airfoil_profiles(R, d):
    N = R['n_vanes']
    a_le = d['alpha'] + VANE['incidence']
    a_te = VANE['te_angle']
    X, Y = ring_camber(d['le'] / 2, d['te'] / 2, a_le, a_te)
    P, info = airfoil(X, Y, VANE['t_max'], VANE['le_radius'], VANE['te_radius'])
    P = _dedupe(P)
    gap, p, q = min_gap(P, N)
    # camber metal angles measured from radial at the LE / TE circle centres
    info = dict(info, n=N, le_angle_from_radial=a_le, te_angle_from_radial=a_te,
                throat=gap, throat_at_r=[float(np.hypot(*p)), float(np.hypot(*q))],
                r_min=float(np.hypot(P[:, 0], P[:, 1]).min()), r_max=float(np.hypot(P[:, 0], P[:, 1]).max()))
    return [_rot(P, 2 * math.pi * i / N) for i in range(N)], info


def straightener_profile(length):
    S = STRAIGHT
    npts = 400
    fr = np.linspace(0, 1, npts)
    a = fr * length
    beta = np.radians(S['le_angle'] + (S['te_angle'] - S['le_angle']) * fr)
    u = np.concatenate([[0], np.cumsum(0.5 * (np.tan(beta[1:]) + np.tan(beta[:-1])) * np.diff(a))])
    P, info = airfoil(a, u, S['t_max'], S['le_radius'], S['te_radius'])
    P = _dedupe(P)
    gap, p, q = min_gap_axial(P, IF['n_straight'])
    info = dict(info, le_angle_from_axial=S['le_angle'], te_angle_from_axial=S['te_angle'],
                throat=gap, a_range=[float(P[:, 0].min()), float(P[:, 0].max())], u_range=[float(P[:, 1].min()), float(P[:, 1].max())])
    return P, info


def min_gap_axial(P, N, r_mid=51.7):
    """Throat between neighbouring straighteners, measured in the developed (a, u) plane at r_mid."""
    from scipy.spatial import cKDTree
    A = _densify(P)
    pitch = 2 * math.pi * r_mid / N
    B = A + np.array([0, pitch])
    dist, idx = cKDTree(B).query(A)
    return float(dist.min()), None, None


# ---------------------------------------------------------------- parts
def build_backplate():
    P = IF
    body = tube(P['plate_od'] / 2, P['tunnel_bore_d'] / 2, P['plate_t'], 0.0)
    # pilot boss on the front face (toward -Z)
    boss = tube(P['pilot_d'] / 2, P['pilot_boss_id'] / 2, P['pilot_h'], -P['pilot_h'])
    body = body.fuse(boss)
    # tapped holes for the ring bolts (M2.5), from the front face
    for a in bolt_angles():
        x = P['bc_d'] / 2 * math.cos(math.radians(a)); y = P['bc_d'] / 2 * math.sin(math.radians(a))
        body = body.cut(cyl(P['tap_drill_d'] / 2, 5.0, -0.01, x, y))
    # lugs to the casing with radial M3 holes
    plate_r = P['plate_od'] / 2
    lug_len = P['lug_r'] - plate_r + 2
    for k in range(P['n_lugs']):
        ang = 360.0 * k / P['n_lugs'] + 45.0
        lug = cq.Solid.makeBox(lug_len, P['lug_w'], P['plate_t'], Vector(plate_r - 2, -P['lug_w'] / 2, 0.0))
        hole = cq.Solid.makeCylinder(P['lug_hole_d'] / 2, 8.0, Vector(P['lug_r'] - 7.0, 0, P['plate_t'] / 2), Vector(1, 0, 0))
        lug = lug.cut(hole).rotate((0, 0, 0), (0, 0, 1), ang)
        body = body.fuse(lug)
    # straighteners on the back, in the radial-to-axial turn
    r_in = plate_r - 1.0
    r_out = P['casing_id'] / 2 - 0.3
    prof, sinfo = straightener_profile(P['straight_len'])
    STRAIGHT['_info'] = sinfo
    for k in range(P['n_straight']):
        # profile coords: a = axial distance from LE (z = plate_t), u = circumferential
        vs = [Vector(r_in, float(u), P['plate_t'] + float(a)) for a, u in prof]
        wire = Wire.assembleEdges([Edge.makeSpline(vs, periodic=True)])
        v = cq.Solid.extrudeLinear(wire, [], Vector(r_out - r_in, 0, 0))
        body = body.fuse(v.rotate((0, 0, 0), (0, 0, 1), 360.0 * k / P['n_straight']))
    return one(body.clean())


def ring_dims(R):
    tip = R['tip_d']
    tri = triangle(tip, R['b2'])
    alpha = R['alpha'] if R['alpha'] is not None else round(tri['alpha'], 1)
    bore = round(tip * 1.006, 2)
    le = round(tip * 70.0 / 66.0, 2)
    base = IF['ring_axial'] - R['b2']
    return dict(tri=tri, alpha=alpha, bore=bore, le=le, te=IF['vane_te_d'], base=base, vane_h=R['b2'])


def build_ring(R):
    P = IF
    d = ring_dims(R)
    base = d['base']
    H = P['ring_axial']
    # ring occupies z = -H (front, vane tips) to z = 0 (rear seating face)
    body = tube(P['ring_od'] / 2, d['bore'] / 2, base, -base)
    polys, throat = vane_polys(R['n_vanes'], d['le'] / 2, d['te'] / 2, d['alpha'], P['div_deg'], P['vane_le_t'])
    profiles, vinfo = airfoil_profiles(R, d)
    for prof in profiles:
        vs = [Vector(float(q[0]), float(q[1]), -base) for q in prof]
        wire = Wire.assembleEdges([Edge.makeSpline(vs, periodic=True)])
        vane = cq.Solid.extrudeLinear(wire, [], Vector(0, 0, -(H - base)))
        body = body.fuse(vane)
    d['throat_wedge'] = throat
    throat = vinfo['throat']
    d['vane_info'] = vinfo
    # pilot recess in the rear face
    body = body.cut(cyl(P['pilot_d'] / 2 + P['pilot_clear'], P['recess_depth'] + 0.01, -P['recess_depth']))
    # bolt holes with counterbores from the front of the base
    for a in bolt_angles():
        x = P['bc_d'] / 2 * math.cos(math.radians(a)); y = P['bc_d'] / 2 * math.sin(math.radians(a))
        body = body.cut(cyl(P['bolt_clear_d'] / 2, base + 2, -base - 1, x, y))
        body = body.cut(cyl(P['cbore_d'] / 2, P['cbore_depth'] + 0.01, -base - 0.01, x, y))
    d['throat'] = throat
    return one(body.clean()), d


def build_spacer(R, d):
    """Seat spacer on the flat backplate face: fills base_t - disk_t - clearance so the
    impeller disk front lines up with the vane root. OD 36 fits inside the smallest ring bore."""
    h = d['base'] - IF['disk_back_t'] - IF['back_clear']
    if h <= 0.05:
        return None, h
    bore = R['bore_shaft'] + 0.5
    sp = tube(IF['spacer_od'] / 2, bore / 2, h, -h)
    return one(sp), h


def export(shape, name, results):
    step = os.path.join(OUT, name + ".step")
    stl = os.path.join(OUT, name + ".stl")
    cq.exporters.export(cq.Workplane().add(shape), step)
    cq.exporters.export(cq.Workplane().add(shape), stl, tolerance=0.04, angularTolerance=0.15)
    sols = shape.Solids()
    valid = shape.isValid() and all(s.isValid() for s in sols)
    vol = sum(s.Volume() for s in sols)
    bb = shape.BoundingBox()
    results[name] = dict(valid=bool(valid), solids=len(sols), volume_mm3=round(vol, 1),
                         bbox_xyz=[round(bb.xlen, 2), round(bb.ylen, 2), round(bb.zlen, 2)],
                         z=[round(bb.zmin, 2), round(bb.zmax, 2)], step=step, stl=stl)
    print(f"{name}: valid={valid} solids={len(sols)} vol={vol:.0f} z=[{bb.zmin:.2f},{bb.zmax:.2f}] zlen={bb.zlen:.2f}", flush=True)


def overlap(a, b):
    v = a.intersect(b)
    return sum(s.Volume() for s in v.Solids())


def main():
    os.makedirs(OUT, exist_ok=True)
    results = {}
    bp = build_backplate()
    export(bp, "00_common_backplate", results)

    rings = {}
    spacers = {}
    dims = {}
    for R in RINGS:
        ring, d = build_ring(R)
        name = f"ring_{R['key']}_{R['label']}"
        export(ring, name, results)
        rings[R['key']] = ring
        sp, h = build_spacer(R, d)
        d['spacer_h'] = h
        if sp is not None:
            sname = f"spacer_{R['key']}_{R['label']}_h{h:.1f}"
            export(sp, sname, results)
            spacers[R['key']] = sp
        dims[R['key']] = dict(
            wheel_tip_d=R['tip_d'], exit_blade_height=R['b2'], bore=d['bore'], vane_le_d=d['le'], vane_te_d=d['te'],
            n_vanes=R['n_vanes'], alpha_deg=d['alpha'], throat=round(d['throat'], 2), vane_h=d['vane_h'],
            base_t=round(d['base'], 2), overall_axial=IF['ring_axial'],
            mass_flow=round(d['tri']['mass_flow'], 4), rpm=round(d['tri']['rpm']),
            Cr=round(d['tri']['Cr'], 1), Ct=round(d['tri']['Ct'], 1), alpha_calc=round(d['tri']['alpha'], 1),
            spacer_h=round(h, 2),
        )
        print(R['key'], dims[R['key']], flush=True)

    # fit checks: ring in assembled position vs backplate, and vs spacer
    checks = {}
    for k, ring in rings.items():
        ov = overlap(ring, bp)
        checks[k] = dict(ring_vs_backplate_overlap_mm3=round(ov, 3))
        if k in spacers:
            checks[k]['ring_vs_spacer_overlap_mm3'] = round(overlap(ring, spacers[k]), 3)
        print("fit", k, checks[k], flush=True)

    # assembly 1: interchange, backplate + ring A assembled, other rings side by side
    assy = cq.Assembly(name="diffuser_family_side_by_side")
    colors = dict(A=(0.55, 0.72, 0.58), B=(0.62, 0.70, 0.86), C=(0.86, 0.62, 0.40), D=(0.80, 0.62, 0.80))
    assy.add(bp, name="common_backplate", color=cq.Color(0.55, 0.57, 0.62))
    assy.add(rings['A'], name="ring_A_66mm_assembled", color=cq.Color(*colors['A']))
    if 'A' in spacers:
        assy.add(spacers['A'], name="spacer_A", color=cq.Color(0.8, 0.8, 0.5))
    x = 130.0
    for k in ('B', 'C', 'D'):
        assy.add(rings[k], name=f"ring_{k}_side_by_side", loc=cq.Location(Vector(x, 0, 0)), color=cq.Color(*colors[k]))
        if k in spacers:
            assy.add(spacers[k], name=f"spacer_{k}", loc=cq.Location(Vector(x, 0, 0)), color=cq.Color(0.8, 0.8, 0.5))
        x += 120.0
    p1 = os.path.join(OUT, "assembly_diffuser_family_side_by_side.step")
    assy.export(p1)

    # assembly 2: exploded, ring A lifted off the backplate along the axis
    ex = cq.Assembly(name="diffuser_A_exploded")
    ex.add(bp, name="common_backplate", color=cq.Color(0.55, 0.57, 0.62))
    ex.add(rings['A'], name="ring_A_66mm_exploded", loc=cq.Location(Vector(0, 0, -28)), color=cq.Color(*colors['A']))
    if 'A' in spacers:
        ex.add(spacers['A'], name="spacer_A_exploded", loc=cq.Location(Vector(0, 0, -14)), color=cq.Color(0.8, 0.8, 0.5))
    p2 = os.path.join(OUT, "assembly_diffuser_A_exploded.step")
    ex.export(p2)

    # assembly 3: each ring assembled on its own backplate, laid out side by side
    a3 = cq.Assembly(name="diffuser_family_each_assembled")
    x = 0.0
    for k in ('A', 'B', 'C', 'D'):
        a3.add(bp, name=f"backplate_with_{k}", loc=cq.Location(Vector(x, 0, 0)), color=cq.Color(0.55, 0.57, 0.62))
        a3.add(rings[k], name=f"ring_{k}_assembled", loc=cq.Location(Vector(x, 0, 0)), color=cq.Color(*colors[k]))
        if k in spacers:
            a3.add(spacers[k], name=f"spacer_{k}", loc=cq.Location(Vector(x, 0, 0)), color=cq.Color(0.8, 0.8, 0.5))
        x += 125.0
    p3 = os.path.join(OUT, "assembly_diffuser_family_each_assembled.step")
    a3.export(p3)

    results['_dims'] = dims
    results['_checks'] = checks
    results['_interface'] = IF
    results['_assemblies'] = [p1, p2, p3]
    with open(os.path.join(OUT, "family_report.json"), "w") as f:
        json.dump(results, f, indent=2, default=float)
    print("done", flush=True)


if __name__ == "__main__":
    main()
