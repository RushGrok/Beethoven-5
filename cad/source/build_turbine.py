#!/usr/bin/env python3
"""
Parametric CAD for a single-stage KJ66-class micro gas turbine sized for 40 N static thrust.

Design point (established earlier): ambient 96.4 kPa / 285.4 K, air 0.126 kg/s, PR 1.56,
~79,000 rpm, impeller tip speed ~273 m/s, fuel 2.9 g/s kerosene, TIT ~850 C,
impeller exit flow ~67 deg from radial, Mach ~0.6.

All dimensions in mm, degrees. Edit PARAMS to resize; rerun:
    /workspace/turbine_cad/venv/bin/python /workspace/turbine_cad/scripts/build_turbine.py

Assembly coordinates: Z = engine axis, +Z toward the nozzle. Z = 0 is the diffuser
backplate front face, which is flush with the impeller disk front face at the exit.
"""
import math, os, json
import numpy as np
import cadquery as cq
from cadquery import Vector, Edge, Wire
from OCP.ShapeAnalysis import ShapeAnalysis_FreeBounds
from OCP.TopExp import TopExp_Explorer
from OCP.TopAbs import TopAbs_WIRE
from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeFace, BRepBuilderAPI_Sewing
from OCP.TopoDS import TopoDS
from OCP.BRepFill import BRepFill_Filling
from OCP.GeomAbs import GeomAbs_Shape
from OCP.BRepPrimAPI import BRepPrimAPI_MakeTorus
from OCP.gp import gp_Ax2, gp_Pnt, gp_Dir

OUT = "/workspace/turbine_cad/out_parts"

# ----------------------------------------------------------------------------
# Parameters
# ----------------------------------------------------------------------------
IMP = dict(
    tip_d=66.0, ind_hub_d=12.5, ind_shr_d=45.0, b2=6.0,
    L_axial=24.0,          # back face of disk to inducer leading edge
    disk_back_t=3.0,       # back disk thickness at the rim
    bore_d=6.0,
    n_main=6, n_split=6, split_start=0.38,   # splitter LE at 38% of meridional length
    beta_le_hub=35.0, beta_le_shr=68.0,      # from axial, at inducer LE
    backsweep=30.0,                          # exit blade angle from radial
    t_root=1.5, t_tip=0.9,
    n_span=5, n_chord=21,
    back_clear=0.3,        # impeller back to pocket floor
)
DIF = dict(
    bore_d=66.4, vane_le_d=70.0, vane_te_d=96.0, n_vanes=15,
    alpha_deg=67.0, div_deg=9.0, vane_le_t=1.0, vane_h=6.0,
    plate_od=100.0, plate_t=4.5, pocket_d=66.4,
    tunnel_bore_d=26.3,        # clears 26 mm bearing-tunnel hub (was 16)
    n_lugs=4, lug_r=53.35, lug_w=10.0, lug_hole_d=3.4,   # lug corners stay inside casing ID 107.4
    casing_id=107.4,
    n_straight=18, straight_t=1.2, straight_len=12.0,
)
COMB = dict(
    outer_d=94.0, inner_d=48.0, length=78.0, wall=0.9, head_t=1.0,
    n_sticks=6, stick_od=6.0, stick_id=4.4, stick_len=26.0, stick_hole_d=6.4,
    primary_d=2.5, primary_n=18, primary_x=16.0,
    secondary_d=3.5, secondary_n=12, secondary_x=36.0,
    dilution_d=5.0, dilution_n=12, dilution_x=58.0,
    fuel_ring_r=35.5, fuel_ring_tube_d=4.0,
)
CAS = dict(
    id=107.4, wall=1.8, length=130.0,
    flange_od=124.0, flange_t=5.0, bc_d=117.5, n_bolts=8, bolt_d=3.4,
    z_front=-8.0,
)
INL = dict(
    clear=0.3, wall=2.5, bell_r=8.0, z_front_gap=6.0,
)
NOZ = dict(
    inlet_d=75.0, wall=0.9, length=45.0,
    cone_base_d=46.0, cone_len=34.0, n_struts=3, strut_t=1.2,   # cone tip ends at the nozzle exit plane
)
DESIGN = dict(m_air=0.126, f=0.022754, T04=1076.31, Vj=309.94, p_amb=96400.0, cp_g=1148.0, R=287.0)

DENS = dict(al7075=2.81e-3, al6061=2.70e-3, inconel718=8.19e-3, steel304=8.00e-3)  # g/mm^3


def nozzle_exit():
    m_g = DESIGN['m_air'] * (1 + DESIGN['f'])
    Ts = DESIGN['T04'] - DESIGN['Vj']**2 / (2 * DESIGN['cp_g'])
    rho = DESIGN['p_amb'] / (DESIGN['R'] * Ts)
    A = m_g / (rho * DESIGN['Vj'])
    D = math.sqrt(4 * A / math.pi)
    return dict(m_gas=m_g, T_static=Ts, rho=rho, area_mm2=A * 1e6, exit_d=D * 1e3)


# ----------------------------------------------------------------------------
# helpers
# ----------------------------------------------------------------------------
def dedupe(pts, tol=1e-6):
    out = [pts[0]]
    for p in pts[1:]:
        if math.hypot(p[0] - out[-1][0], p[1] - out[-1][1]) > tol:
            out.append(p)
    return out


def revolve_profile(pts):
    """pts: list of (r, z). Revolved about Z."""
    pts = dedupe(pts)
    return cq.Workplane("XZ").polyline(pts).close().revolve(360, (0, 0), (0, 1)).val()


def close_solid(s):
    """Cap the open ends of a lofted shell (ThruSections leaves ruled loft ends open here)."""
    fb = ShapeAnalysis_FreeBounds(s.wrapped, 1e-6, False, False)
    ws = []
    ex = TopExp_Explorer(fb.GetClosedWires(), TopAbs_WIRE)
    while ex.More():
        ws.append(cq.Wire(TopoDS.Wire_s(ex.Current())))
        ex.Next()
    sew = BRepBuilderAPI_Sewing(1e-6)
    for f in s.Faces():
        sew.Add(f.wrapped)
    for ww in ws:
        mf = BRepBuilderAPI_MakeFace(ww.wrapped, True)
        if mf.IsDone():
            sew.Add(mf.Face())
        else:
            fill = BRepFill_Filling()
            for e in ww.Edges():
                fill.Add(e.wrapped, GeomAbs_Shape.GeomAbs_C0)
            fill.Build()
            sew.Add(fill.Face())
    sew.Perform()
    sewn = cq.Shape.cast(sew.SewedShape())
    return cq.Solid.makeSolid(sewn.Shells()[0])


def cyl(r, h, z0=0.0, x=0.0, y=0.0):
    return cq.Solid.makeCylinder(r, h, Vector(x, y, z0), Vector(0, 0, 1))


def tube(r_out, r_in, h, z0=0.0):
    return cyl(r_out, h, z0).cut(cyl(r_in, h + 2, z0 - 1))


def as_solid(shape):
    sols = shape.Solids()
    if len(sols) == 1:
        return sols[0]
    return shape


# ----------------------------------------------------------------------------
# 1. Compressor impeller
# ----------------------------------------------------------------------------
def bez(p, t):
    p = np.asarray(p, float); t = np.asarray(t, float)[:, None]
    return (1 - t)**3 * p[0] + 3 * (1 - t)**2 * t * p[1] + 3 * (1 - t) * t**2 * p[2] + t**3 * p[3]


class ImpellerGeom:
    """Local impeller coords: z=0 back face of disk, +z toward the inlet."""
    def __init__(self, P=IMP):
        self.P = P
        self.zf = P['disk_back_t']
        self.z_shr_exit = self.zf + P['b2']
        self.Zle = P['L_axial']
        rh = P['ind_hub_d'] / 2; rs = P['ind_shr_d'] / 2; r2 = P['tip_d'] / 2
        self.hub_ctrl = [(self.zf, r2), (self.zf, 15.0), (15.5, rh), (self.Zle, rh)]
        self.shr_ctrl = [(self.z_shr_exit, r2), (self.z_shr_exit, 27.0), (18.0, rs), (self.Zle, rs)]
        tt = np.linspace(0, 1, 600)
        self.hub = bez(self.hub_ctrl, tt)   # (z, r), t=0 exit -> t=1 LE
        self.shr = bez(self.shr_ctrl, tt)
        self.sh = self._arc(self.hub); self.ss = self._arc(self.shr)

    @staticmethod
    def _arc(c):
        d = np.sqrt(np.sum(np.diff(c, axis=0)**2, axis=1))
        return np.r_[0, np.cumsum(d)]

    def curve_at_span(self, u):
        f = np.linspace(0, 1, 600)
        fh, fs = self.sh / self.sh[-1], self.ss / self.ss[-1]
        h = np.c_[np.interp(f, fh, self.hub[:, 0]), np.interp(f, fh, self.hub[:, 1])]
        s = np.c_[np.interp(f, fs, self.shr[:, 0]), np.interp(f, fs, self.shr[:, 1])]
        return (1 - u) * h + u * s, f

    def beta(self, f, u, f_start):
        P = self.P
        bLE = P['beta_le_hub'] + (P['beta_le_shr'] - P['beta_le_hub']) * u
        x = np.clip((f - f_start) / (1 - f_start), 0, 1)
        return P['backsweep'] + (bLE - P['backsweep']) * x**1.6

    def camber(self, u, f_start=0.0):
        c, f = self.curve_at_span(u)
        m = f >= f_start - 1e-9
        c, f = c[m], f[m]
        z, r = c[:, 0], c[:, 1]
        dm = np.r_[0, np.cumsum(np.sqrt(np.diff(z)**2 + np.diff(r)**2))]
        b = np.radians(self.beta(f, u, f_start))
        dth = np.tan(b) / r
        th = np.r_[0, np.cumsum(0.5 * (dth[1:] + dth[:-1]) * np.diff(dm))]
        return dict(f=f, z=z, r=r, th=th)

    def blade_sections(self, f_start, root_sink=0.6):
        P = self.P
        n_span, n_sec = P['n_span'], P['n_chord']
        spans = np.linspace(0, 1, n_span)
        cams = [self.camber(u, 0.0) for u in spans]
        s = np.linspace(0, 1, n_sec)
        fvals = f_start + (1 - f_start) * (0.5 - 0.5 * np.cos(np.pi * s))
        wires = []
        for f in fvals:
            C, T = [], []
            df = 1e-3
            for cam in cams:
                def P3(ff, cam=cam):
                    z = np.interp(ff, cam['f'], cam['z']); r = np.interp(ff, cam['f'], cam['r'])
                    th = np.interp(ff, cam['f'], cam['th'])
                    return np.array([r * math.cos(th), r * math.sin(th), z])
                C.append(P3(f))
                f1, f2 = max(f - df, cam['f'][0]), min(f + df, cam['f'][-1])
                t = P3(f2) - P3(f1)
                T.append(t / np.linalg.norm(t))
            C, T = np.array(C), np.array(T)
            S = np.gradient(C, axis=0)
            S /= np.linalg.norm(S, axis=1)[:, None]
            N = np.cross(T, S)
            N /= np.linalg.norm(N, axis=1)[:, None]
            tn = P['t_root'] + (P['t_tip'] - P['t_root']) * spans
            x = (f - f_start) / (1 - f_start)
            e = 0.06
            a = np.clip(x / e, 0, 1); b = np.clip((1 - x) / e, 0, 1)
            fac = math.sqrt(max(1 - (1 - a)**2, 0.02)) * math.sqrt(max(1 - (1 - b)**2, 0.02))
            C2 = C.copy()
            C2[0] = C[0] - S[0] * root_sink
            left = [C2[k] + N[k] * tn[k] * fac / 2 for k in range(n_span)]
            right = [C2[k] - N[k] * tn[k] * fac / 2 for k in range(n_span)]
            vs = [Vector(*p) for p in left + right[::-1]]
            edges = [Edge.makeLine(vs[i], vs[(i + 1) % len(vs)]) for i in range(len(vs))]
            wires.append(Wire.assembleEdges(edges))
        return wires

    def blade(self, f_start):
        w = self.blade_sections(f_start)
        return close_solid(cq.Solid.makeLoft(w, ruled=True))

    def hub_solid(self):
        P = self.P
        ts = np.linspace(0, 1, 80)
        hc = bez(self.hub_ctrl, ts)  # z, r from exit to LE
        rb = P['bore_d'] / 2; r2 = P['tip_d'] / 2
        pts = [(rb, 0.0), (r2 - 0.5, 0.0), (r2, 0.5), (r2, self.zf)]
        pts += [(float(r), float(z)) for z, r in hc]
        pts += [(rb + 0.8, self.Zle), (rb, self.Zle - 0.8)]
        return revolve_profile(pts)

    def build(self):
        P = self.P
        body = self.hub_solid()
        main = self.blade(0.0)
        spl = self.blade(P['split_start'])
        pitch = 360.0 / P['n_main']
        for k in range(P['n_main']):
            body = body.fuse(main.rotate((0, 0, 0), (0, 0, 1), k * pitch))
            body = body.fuse(spl.rotate((0, 0, 0), (0, 0, 1), k * pitch + pitch / 2))
        body = body.clean()
        # assembly placement: disk front face (local z = disk_back_t) at Z = 0, inlet toward -Z
        zf = self.zf
        placed = body.rotate((0, 0, 0), (1, 0, 0), 180).translate((0, 0, zf))
        # trim blade-thickness overhang so the tip diameter is exactly 66 mm
        placed = placed.intersect(cyl(self.P['tip_d'] / 2, 200.0, -100.0))
        return placed


def impeller_to_assembly_z(local_z):
    return IMP['disk_back_t'] - local_z


# ----------------------------------------------------------------------------
# 2. Diffuser
# ----------------------------------------------------------------------------
def line_circle(p, d, r):
    a = d @ d; b = 2 * p @ d; c = p @ p - r * r
    disc = b * b - 4 * a * c
    if disc < 0:
        return []
    sq = math.sqrt(disc)
    return [p + t * d for t in ((-b - sq) / (2 * a), (-b + sq) / (2 * a))]


def rot2(v, a):
    return np.array([v[0] * math.cos(a) - v[1] * math.sin(a), v[0] * math.sin(a) + v[1] * math.cos(a)])


def diffuser_vane_polys(P=DIF):
    N = P['n_vanes']
    r_le, r_te = P['vane_le_d'] / 2, P['vane_te_d'] / 2
    alpha = math.radians(P['alpha_deg']); div = math.radians(P['div_deg'] / 2)
    pitch = 2 * math.pi * r_le / N
    throat = pitch * math.cos(alpha) - P['vane_le_t']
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
        p1, d1 = walls[i][0]            # left wall of channel i
        p2, d2 = walls[(i + 1) % N][1]  # right wall of channel i+1
        pick_in = lambda p, d: min(line_circle(p, d, r_le), key=lambda q: np.linalg.norm(q - p))
        pick_out = lambda p, d: max(line_circle(p, d, r_te), key=lambda q: (q - p) @ d)
        polys.append([pick_in(p1, d1), pick_out(p1, d1), pick_out(p2, d2), pick_in(p2, d2)])
    return polys, throat


def build_diffuser():
    P = DIF
    plate_r = P['plate_od'] / 2
    pocket_r = P['pocket_d'] / 2
    pocket_depth = IMP['disk_back_t'] + IMP['back_clear']
    tb = P['tunnel_bore_d'] / 2
    # backplate: front face z=0 outside the pocket, back face z = plate_t
    plate = tube(plate_r, tb, P['plate_t'], 0.0)
    plate = plate.cut(cyl(pocket_r, pocket_depth, -0.01))
    body = plate
    # wedge vanes standing on the front face, height vane_h toward -Z
    polys, throat = diffuser_vane_polys(P)
    for poly in polys:
        vs = [Vector(float(q[0]), float(q[1]), 0.0) for q in poly]
        wire = Wire.makePolygon(vs + [vs[0]])
        vane = cq.Solid.extrudeLinear(wire, [], Vector(0, 0, -P['vane_h']))
        body = body.fuse(vane)
    # mounting lugs out to the casing ID, with radial M3 tap-drill holes
    lug_len = P['lug_r'] - plate_r + 2
    for k in range(P['n_lugs']):
        ang = 360.0 * k / P['n_lugs'] + 45.0
        lug = cq.Solid.makeBox(lug_len, P['lug_w'], P['plate_t'],
                               Vector(plate_r - 2, -P['lug_w'] / 2, 0.0))
        hole = cq.Solid.makeCylinder(P['lug_hole_d'] / 2, 8.0, Vector(P['lug_r'] - 7.0, 0, P['plate_t'] / 2),
                                     Vector(1, 0, 0))
        lug = lug.cut(hole).rotate((0, 0, 0), (0, 0, 1), ang)
        body = body.fuse(lug)
    # axial straightener vanes in the radial-to-axial turn, just behind the backplate
    r_in = plate_r - 1.0
    r_out = P['casing_id'] / 2 - 0.3
    z0 = P['plate_t']
    for k in range(P['n_straight']):
        v = cq.Solid.makeBox(r_out - r_in, P['straight_t'], P['straight_len'],
                             Vector(r_in, -P['straight_t'] / 2, z0))
        v = v.rotate((0, 0, 0), (0, 0, 1), 360.0 * k / P['n_straight'])
        body = body.fuse(v)
    body = body.clean()
    return as_solid(body), throat


# ----------------------------------------------------------------------------
# 3. Combustor
# ----------------------------------------------------------------------------
def radial_hole(r_from, r_to, z, ang_deg, d):
    """Cylinder along radial direction at angle ang, from radius r_from to r_to."""
    c = cq.Solid.makeCylinder(d / 2, r_to - r_from, Vector(r_from, 0, z), Vector(1, 0, 0))
    return c.rotate((0, 0, 0), (0, 0, 1), ang_deg)


def build_combustor(z_head):
    P = COMB
    Ro = P['outer_d'] / 2; Ri = P['inner_d'] / 2
    w = P['wall']; L = P['length']; ht = P['head_t']
    z0 = z_head
    outer = tube(Ro, Ro - w, L, z0)
    inner = tube(Ri + w, Ri, L, z0)
    head = tube(Ro, Ri, ht, z0)
    body = outer.fuse(inner).fuse(head)
    # vaporizer stick holes in the head
    rs = (Ro - w + Ri + w) / 2
    stick_angles = [360.0 * k / P['n_sticks'] for k in range(P['n_sticks'])]
    for a in stick_angles:
        x, y = rs * math.cos(math.radians(a)), rs * math.sin(math.radians(a))
        body = body.cut(cyl(P['stick_hole_d'] / 2, ht + 2, z0 - 1, x, y))
    # air holes
    rows = [(P['primary_d'], P['primary_n'], P['primary_x'], 0.0),
            (P['secondary_d'], P['secondary_n'], P['secondary_x'], 0.5),
            (P['dilution_d'], P['dilution_n'], P['dilution_x'], 0.0)]
    for d, n, x, off in rows:
        for k in range(n):
            a = 360.0 * (k + off) / n
            body = body.cut(radial_hole(Ro - w - 1.5, Ro + 1.5, z0 + x, a, d))
            body = body.cut(radial_hole(Ri - 1.5, Ri + w + 1.5, z0 + x, a + 180.0 / n, d))
    body = body.clean()

    # vaporizer sticks (J-tubes) + fuel manifold ring, separate solids in a compound
    extras = []
    ro, ri = P['stick_od'] / 2, P['stick_id'] / 2
    Rb = 3.6                      # bend centreline radius (return leg clears inner liner wall)
    z_in = z0 - 6.0               # stick starts 6 mm ahead of the head
    z_bend = z0 + ht + P['stick_len'] - Rb   # bottom of straight leg
    for a in stick_angles:
        leg1 = tube(ro, ri, z_bend - z_in + 0.5, z_in).translate((rs, 0, 0))   # 0.5 overlap into bend
        # 180 deg bend in the radial plane, centre at (rs - Rb, z_bend)
        ax = gp_Ax2(gp_Pnt(rs - Rb, 0, z_bend), gp_Dir(0, 1, 0))
        bend_o = cq.Solid(BRepPrimAPI_MakeTorus(ax, Rb, ro, math.pi).Shape())
        bend_i = cq.Solid(BRepPrimAPI_MakeTorus(ax, Rb, ri, math.pi).Shape())
        bend = bend_o.cut(bend_i).rotate((rs - Rb, 0, z_bend), (rs - Rb, 1, z_bend), 270)
        leg2_len = 10.0
        leg2 = tube(ro, ri, leg2_len + 0.5, z_bend - leg2_len).translate((rs - 2 * Rb, 0, 0))
        stick = leg1.Solids()[0].fuse(bend.Solids()[0]).fuse(leg2.Solids()[0]).clean()
        extras.append(as_solid(stick).rotate((0, 0, 0), (0, 0, 1), a))
    # fuel manifold ring in front of the head, with a feed stub
    ring_r = P['fuel_ring_r']; rt = P['fuel_ring_tube_d'] / 2
    z_ring = z_in - rt - 0.5
    ring = cq.Solid.makeTorus(ring_r, rt, Vector(0, 0, z_ring), Vector(0, 0, 1))
    extras.append(ring)
    for a in stick_angles:
        # needle from ring to stick inlet
        needle = cq.Solid.makeCylinder(1.0, z_in - (z_ring + rt) + 0.5, Vector(rs, 0, z_ring + rt), Vector(0, 0, 1))  # starts at manifold outer surface
        extras.append(needle.rotate((0, 0, 0), (0, 0, 1), a))
    liner = as_solid(body)
    return liner, extras


# ----------------------------------------------------------------------------
# 4. Casing
# ----------------------------------------------------------------------------
def bolt_cuts(bc_d, n, d, z0, h):
    cuts = []
    for k in range(n):
        a = 2 * math.pi * k / n + math.pi / n
        cuts.append(cyl(d / 2, h, z0, bc_d / 2 * math.cos(a), bc_d / 2 * math.sin(a)))
    return cuts


def build_casing(diff_lug_z):
    P = CAS
    ri = P['id'] / 2; ro = ri + P['wall']
    zf = P['z_front']; L = P['length']; ft = P['flange_t']; rf = P['flange_od'] / 2
    body = tube(ro, ri, L, zf)
    ff = tube(rf, ri, ft, zf)
    rf_ = tube(rf, ri, ft, zf + L - ft)
    body = body.fuse(ff).fuse(rf_)
    for c in bolt_cuts(P['bc_d'], P['n_bolts'], P['bolt_d'], zf - 1, ft + 2):
        body = body.cut(c)
    for c in bolt_cuts(P['bc_d'], P['n_bolts'], P['bolt_d'], zf + L - ft - 1, ft + 2):
        body = body.cut(c)
    # radial M3 clearance holes for the diffuser lugs
    for k in range(DIF['n_lugs']):
        a = 360.0 * k / DIF['n_lugs'] + 45.0
        h = cq.Solid.makeCylinder(1.7, P['wall'] + 4, Vector(ri - 2, 0, diff_lug_z), Vector(1, 0, 0))
        body = body.cut(h.rotate((0, 0, 0), (0, 0, 1), a))
    return as_solid(body.clean())


# ----------------------------------------------------------------------------
# 5. Inlet / compressor cover
# ----------------------------------------------------------------------------
def build_inlet():
    P = INL
    g = ImpellerGeom()
    c = P['clear']
    # shroud curve offset outward (in the meridional plane) by tip clearance
    ts = np.linspace(0, 1, 120)
    sc = bez(g.shr_ctrl, ts)  # z, r local, exit -> LE
    dz = np.gradient(sc[:, 0]); dr = np.gradient(sc[:, 1])
    nn = np.c_[dr, -dz]  # normal candidate
    nn /= np.linalg.norm(nn, axis=1)[:, None]
    # choose normal pointing away from hub (increasing r near LE, decreasing z near exit)
    mid = len(ts) // 2
    if nn[mid, 1] < 0:
        nn = -nn
    off = sc + c * nn
    # convert to assembly z
    za = impeller_to_assembly_z(off[:, 0]); ra = off[:, 1]
    # order from exit (index 0) to LE (index -1)
    z_exit, r_exit = za[0], ra[0]
    z_le, r_le = za[-1], ra[-1]
    # front face of diffuser vanes is z=-6; extend the diffuser front wall outward at z = z_exit
    # bellmouth: quarter ellipse from (z_le, r_le) forward to lip
    z_front = z_le - P['z_front_gap'] - P['bell_r']
    inner = [(float(r), float(z)) for z, r in zip(za, ra)]  # exit -> LE
    bell = []
    for k in range(1, 25):
        t = k / 24 * math.pi / 2
        bell.append((r_le + P['bell_r'] * (1 - math.cos(t)) * 1.0, z_le - (P['z_front_gap'] + P['bell_r']) * math.sin(t) * 0 + 0))
    # simpler bellmouth: circular arc radius bell_r turning outward, then short cylinder
    bell = []
    Rb = P['bell_r']
    for k in range(1, 25):
        t = k / 24 * math.pi / 2
        bell.append((r_le + Rb * (1 - math.cos(t)), z_le - Rb * math.sin(t)))
    lip_r = r_le + Rb
    z_lip = z_le - Rb
    # outer profile
    ri_cas = CAS['id'] / 2
    rf = CAS['flange_od'] / 2
    ft = CAS['flange_t']
    z_fl_back = CAS['z_front']           # inlet flange back face mates casing front face
    z_fl_front = z_fl_back - ft
    # inner path: from diffuser outer radius at z_exit, going inward along... build closed profile
    # Start at flange back, inner: go outward? Define polygon:
    pts = []
    pts.append((ri_cas - 0.2, z_fl_back))
    # diffuser front wall (radial) from casing ID inward to shroud exit
    pts.append((r_exit, z_exit))
    pts += inner[1:]
    pts += bell
    pts.append((lip_r + P['wall'], z_lip))
    # outer contour back to flange: follow offset of inner by wall, approximated by a cone + cylinder
    pts.append((lip_r + P['wall'] + 1.0, z_lip + 3.0))
    pts.append((r_le + Rb + P['wall'] + 6.0, z_le + 4.0))
    pts.append((rf - 6.0, z_fl_front - 4.0))
    pts.append((rf, z_fl_front))
    pts.append((rf, z_fl_back))
    body = revolve_profile(pts)
    for hcut in bolt_cuts(CAS['bc_d'], CAS['n_bolts'], CAS['bolt_d'], z_fl_front - 1, ft + 2):
        body = body.cut(hcut)
    return as_solid(body.clean()), dict(z_exit=float(z_exit), r_exit=float(r_exit), z_lip=float(z_lip), lip_r=float(lip_r))


# ----------------------------------------------------------------------------
# 6. Exit nozzle, NGV and turbine placeholders
# ----------------------------------------------------------------------------
def build_nozzle(z_start, exit_d):
    P = NOZ
    w = P['wall']
    r_in0 = P['inlet_d'] / 2; r_ex = exit_d / 2
    L = P['length']
    rf = CAS['flange_od'] / 2; ft = CAS['flange_t']
    ri_cas = CAS['id'] / 2
    # outer shell: flange, then convergent cone
    z1 = z_start + ft
    z2 = z_start + L
    pts = [
        (ri_cas - 0.2, z_start),
        (rf, z_start),
        (rf, z1),
        (r_in0 + w + 1.5, z1),
        (r_ex + w, z2),
        (r_ex, z2),
        (r_in0, z1),
        (r_in0, z_start),
    ]
    body = revolve_profile(pts)
    for hcut in bolt_cuts(CAS['bc_d'], CAS['n_bolts'], CAS['bolt_d'], z_start - 1, ft + 2):
        body = body.cut(hcut)
    # tail cone with 3 struts
    cb = P['cone_base_d'] / 2
    zc0 = z_start + 3.0   # cone base just aft of the turbine wheel
    cone_pts = [(0.0, zc0), (cb, zc0), (cb, zc0 + 8.0), (0.0, zc0 + 8.0 + P['cone_len'])]
    cone = revolve_profile(cone_pts)
    struts = []
    for k in range(P['n_struts']):
        s = cq.Solid.makeBox(r_in0 - cb + 0.95, P['strut_t'], 2.0, Vector(cb - 1.0, -P['strut_t'] / 2, zc0))  # ends 0.05 inside nozzle bore
        struts.append(s.rotate((0, 0, 0), (0, 0, 1), 360.0 * k / P['n_struts']))
    tail = cone
    for s in struts:
        tail = tail.fuse(s)
    return as_solid(body.clean()), as_solid(tail.clean())


def build_ngv_placeholder(z0, length=10.0):
    """PLACEHOLDER axial NGV ring: outer shroud, inner shroud, 19 flat vanes."""
    ro, ri = 37.5, 20.0
    body = tube(ro, ro - 1.5, length, z0).fuse(tube(ri + 1.5, ri, length, z0))
    for k in range(19):
        v = cq.Solid.makeBox(ro - ri, 1.0, length - 1.0, Vector(ri, -0.5, z0 + 0.5))
        v = v.rotate((0, 0, 1), (0, 0, 0), 0)  # no-op
        # tilt vane 60 deg about radial axis to look like a nozzle vane
        v = v.rotate((ri, 0, z0 + length / 2), (ro, 0, z0 + length / 2), 55.0)
        body = body.fuse(v.rotate((0, 0, 0), (0, 0, 1), 360.0 * k / 19))
    return as_solid(body.clean())


def build_turbine_placeholder(z0, length=8.0):
    """PLACEHOLDER axial turbine wheel: 66 mm tip diameter, 23 flat blades."""
    disk = tube(24.0, 3.0, length, z0)
    body = disk
    for k in range(23):
        b = cq.Solid.makeBox(33.0 - 23.5, 1.0, length, Vector(23.5, -0.5, z0))
        b = b.rotate((28.0, 0, z0 + length / 2), (28.0, 1, z0 + length / 2), 35.0)
        body = body.fuse(b.rotate((0, 0, 0), (0, 0, 1), 360.0 * k / 23))
    return as_solid(body.clean())


# ----------------------------------------------------------------------------
# Export
# ----------------------------------------------------------------------------
def export_part(shape, name, results):
    step = os.path.join(OUT, name + ".step")
    stl = os.path.join(OUT, name + ".stl")
    cq.exporters.export(cq.Workplane().add(shape), step)
    cq.exporters.export(cq.Workplane().add(shape), stl, tolerance=0.04, angularTolerance=0.15)
    sols = shape.Solids()
    valid = all(s.isValid() for s in sols) and shape.isValid()
    vol = sum(s.Volume() for s in sols)
    bb = shape.BoundingBox()
    results[name] = dict(valid=bool(valid), n_solids=len(sols), volume_mm3=vol,
                         bbox=[round(bb.xlen, 2), round(bb.ylen, 2), round(bb.zlen, 2)],
                         step=step, stl=stl)
    print(f"{name}: valid={valid} solids={len(sols)} vol={vol:.1f} mm3 bbox={results[name]['bbox']}", flush=True)


def main():
    os.makedirs(OUT, exist_ok=True)
    results = {}
    nz = nozzle_exit()
    print("nozzle", nz, flush=True)

    print("impeller...", flush=True)
    imp = ImpellerGeom().build()
    export_part(imp, "01_compressor_impeller", results)

    print("diffuser...", flush=True)
    dif, throat = build_diffuser()
    print("diffuser throat width", throat, flush=True)
    export_part(dif, "02_diffuser_ring", results)

    # axial stations
    z_head = DIF['plate_t'] + DIF['straight_len'] + 6.0
    print("combustor...", flush=True)
    liner, extras = build_combustor(z_head)
    comb_compound = cq.Compound.makeCompound([liner] + extras)
    export_part(comb_compound, "03_combustor_flame_tube", results)
    export_part(liner, "03a_combustor_liner_only", results)

    print("casing...", flush=True)
    cas = build_casing(DIF['plate_t'] / 2)
    export_part(cas, "04_casing_body", results)

    print("inlet...", flush=True)
    inl, inl_info = build_inlet()
    print("inlet info", inl_info, flush=True)
    export_part(inl, "05_inlet_compressor_cover", results)

    z_comb_end = z_head + COMB['length']
    z_ngv = z_comb_end + 2.0
    print("ngv...", flush=True)
    ngv = build_ngv_placeholder(z_ngv)
    export_part(ngv, "07_ngv_ring_PLACEHOLDER", results)
    z_turb = z_ngv + 10.0 + 1.0
    turb = build_turbine_placeholder(z_turb)
    export_part(turb, "08_turbine_wheel_PLACEHOLDER", results)

    z_noz = CAS['z_front'] + CAS['length']
    print("nozzle...", flush=True)
    noz, tail = build_nozzle(z_noz, round(nz['exit_d'], 1))
    export_part(cq.Compound.makeCompound([noz, tail]), "06_exit_nozzle", results)

    print("assembly...", flush=True)
    assy = cq.Assembly(name="microturbine_40N")
    parts = [
        ("compressor_impeller", imp, cq.Color(0.75, 0.76, 0.80)),
        ("diffuser_ring", dif, cq.Color(0.55, 0.62, 0.72)),
        ("combustor_flame_tube", comb_compound, cq.Color(0.72, 0.55, 0.40)),
        ("casing_body", cas, cq.Color(0.60, 0.60, 0.62)),
        ("inlet_compressor_cover", inl, cq.Color(0.80, 0.82, 0.85)),
        ("ngv_ring_PLACEHOLDER", ngv, cq.Color(0.85, 0.65, 0.30)),
        ("turbine_wheel_PLACEHOLDER", turb, cq.Color(0.85, 0.50, 0.30)),
        ("exit_nozzle", noz, cq.Color(0.50, 0.50, 0.55)),
        ("tail_cone", tail, cq.Color(0.45, 0.45, 0.50)),
    ]
    for name, shp, col in parts:
        assy.add(shp, name=name, color=col)
    assy_path = os.path.join(OUT, "00_assembly_microturbine_40N.step")
    assy.export(assy_path)
    print("assembly written", assy_path, flush=True)

    results["_nozzle"] = nz
    results["_stations"] = dict(z_head=z_head, z_comb_end=z_comb_end, z_ngv=z_ngv, z_turb=z_turb, z_noz=z_noz,
                                diffuser_throat=throat, inlet=inl_info)
    with open(os.path.join(OUT, "validation.json"), "w") as f:
        json.dump(results, f, indent=2, default=float)


if __name__ == "__main__":
    main()
