#!/usr/bin/env python3
"""
NGV ring and turbine wheel for the 40 N KJ66-class micro gas turbine.
Reads nothing; design numbers come from turbine_design/final_design.py.

Coordinates: Z engine axis, +Z toward the nozzle. Parts are built in assembly position.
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

OUT = "/workspace/turbine_cad/out_parts"

# ---------------- design (mm, deg) ----------------
RH = 21.87          # hub radius
RT = 33.00          # tip radius
TIP_CLEAR = 0.30
NGV = dict(
    n=25, cx=7.5, z_le=103.0,
    inlet={RH: 0.0, RT: 0.0},
    exit={RH: 57.31, RT: 45.92},     # from axial
    tmax=1.3, te=0.4,
    band_t=1.5,
    z0=102.0, z1=111.5,
)
ROT = dict(
    n=27, cx=7.5, z_le=112.5,
    inlet={RH: 31.18, RT: -22.04},
    exit={RH: 43.62, RT: 55.18},
    tmax=1.6, te=0.45,
    z0=112.5, z1=120.5,
    bore_d=6.0,
)
CASING_ID = 107.4


def close_solid(s):
    fb = ShapeAnalysis_FreeBounds(s.wrapped, 1e-6, False, False)
    ws = []
    ex = TopExp_Explorer(fb.GetClosedWires(), TopAbs_WIRE)
    while ex.More():
        ws.append(cq.Wire(TopoDS.Wire_s(ex.Current())))
        ex.Next()
    if not ws:
        return s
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


def lerp_angle(table, r):
    rs = sorted(table)
    if r <= rs[0]:
        return table[rs[0]]
    if r >= rs[-1]:
        return table[rs[-1]]
    a, b = rs[0], rs[-1]
    t = (r - a) / (b - a)
    return table[a] + t * (table[b] - table[a])


def airfoil_section(r, z_le, cx, a_in, a_out, tmax, te, n=41, tangential_shift=0.0):
    """Closed section wire on cylinder radius r. Angles from axial, deg.
    Camber angle varies linearly with axial fraction (circular-arc-like)."""
    # camber integration
    xs = np.linspace(0, 1, 400)
    ang = np.radians(a_in + (a_out - a_in) * xs)
    # tangential coordinate
    yt = np.r_[0, np.cumsum(0.5 * (np.tan(ang[1:]) + np.tan(ang[:-1])) * np.diff(xs) * cx)]
    # thickness distribution (axial-turbine like): rounded LE, thin TE
    def thick(x):
        # modified NACA-like
        t = tmax * (2.969 * np.sqrt(np.clip(x, 0, 1)) - 1.260 * x - 3.516 * x**2 + 2.843 * x**3 - 1.015 * x**4)
        # ensure TE thickness
        t = t + te * x**3
        return t
    # sample cosine
    s = np.linspace(0, 1, n)
    xc = 0.5 * (1 - np.cos(np.pi * s))
    yc = np.interp(xc, xs, yt)
    # camber slope
    dy = np.gradient(yc, xc * cx + 1e-9)
    phi = np.arctan(dy)
    t = thick(xc)
    # offset normal to camber
    nx = -np.sin(phi); ny = np.cos(phi)
    up_x = xc * cx + nx * t / 2; up_y = yc + ny * t / 2
    lo_x = xc * cx - nx * t / 2; lo_y = yc - ny * t / 2
    # outline: upper LE->TE, lower TE->LE
    px = np.r_[up_x, lo_x[-2:0:-1]]
    py = np.r_[up_y, lo_y[-2:0:-1]]
    # centre tangential so section is centred
    py = py - 0.5 * (py.max() + py.min()) + tangential_shift
    pts = []
    for x, y in zip(px, py):
        th = y / r
        pts.append(Vector(r * math.cos(th), r * math.sin(th), z_le + x))
    vs = pts
    edges = [Edge.makeLine(vs[i], vs[(i + 1) % len(vs)]) for i in range(len(vs))]
    return Wire.assembleEdges(edges)


def loft_blade(radii, z_le, cx, inlet, exit_, tmax, te, extend=0.6):
    wires = []
    for i, r in enumerate(radii):
        rr = r
        wires.append(airfoil_section(rr, z_le, cx, lerp_angle(inlet, r), lerp_angle(exit_, r), tmax, te))
    s = cq.Solid.makeLoft(wires, ruled=False)
    s = close_solid(s)
    return s


def cyl(r, h, z0=0.0):
    return cq.Solid.makeCylinder(r, h, Vector(0, 0, z0), Vector(0, 0, 1))


def tube(ro, ri, h, z0=0.0):
    return cyl(ro, h, z0).cut(cyl(ri, h + 2, z0 - 1))


def one(shape):
    ss = shape.Solids()
    return ss[0] if len(ss) == 1 else shape


def build_ngv():
    P = NGV
    z0, z1 = P['z0'], P['z1']
    inner = tube(RH, 13.1, z1 - z0, z0)   # inner hub bore 26.2 mm, fits the 26 mm tunnel rear
    outer = tube(RT + P['band_t'] + 1.0, RT, z1 - z0, z0)
    body = inner.fuse(outer)
    radii = [RH - 0.5, (RH + RT) / 2, RT + 0.5]
    vane = loft_blade(radii, P['z_le'], P['cx'], P['inlet'], P['exit'], P['tmax'], P['te'])
    for k in range(P['n']):
        body = body.fuse(vane.rotate((0, 0, 0), (0, 0, 1), 360.0 * k / P['n']))
    # mounting: outer flange ring toward casing, with 4 lugs and radial holes, plus axial gap for flow? 
    # The NGV sits downstream of combustor. Mount outer band to casing via 4 radial lugs.
    flange_z = z0
    flange_t = 2.0
    # support ring outside outer band, connected by lugs to casing
    ring = tube(RT + P['band_t'] + 3.0, RT + P['band_t'] + 0.5, z1 - z0, z0)
    body = body.fuse(ring)
    lug_r_out = CASING_ID / 2 - 0.2
    r_start = RT + P['band_t'] + 2.5
    for k in range(4):
        lug = cq.Solid.makeBox(lug_r_out - r_start, 6.0, 3.0, Vector(r_start, -3.0, z0))
        hole = cq.Solid.makeCylinder(1.7, 6.0, Vector(lug_r_out - 5.0, 0, z0 + 1.5), Vector(1, 0, 0))
        lug = lug.cut(hole).rotate((0, 0, 0), (0, 0, 1), 45 + 90 * k)
        body = body.fuse(lug)
    return one(body.clean()), vane


def build_rotor():
    P = ROT
    z0, z1 = P['z0'], P['z1']
    bore = P['bore_d'] / 2
    # disk: hub up to blade root, with a thicker hub boss
    disk = tube(RH, bore, z1 - z0, z0)
    # hub boss forward and aft small
    body = disk
    radii = [RH - 0.6, (RH + RT) / 2, RT]
    blade = loft_blade(radii, P['z_le'] + 0.0, P['cx'], P['inlet'], P['exit'], P['tmax'], P['te'])
    for k in range(P['n']):
        body = body.fuse(blade.rotate((0, 0, 0), (0, 0, 1), 360.0 * k / P['n']))
    body = body.clean()
    # trim tip to exactly RT
    return one(body), blade


if __name__ == "__main__":
    import sys
    ngv, vane = build_ngv()
    print('ngv', ngv.isValid(), len(ngv.Solids()), ngv.Volume())
    rot, blade = build_rotor()
    print('rotor', rot.isValid(), len(rot.Solids()), rot.Volume())
    cq.exporters.export(cq.Workplane().add(ngv), '/workspace/turbine_cad/renders/ngv_try.stl', tolerance=0.05)
    cq.exporters.export(cq.Workplane().add(rot), '/workspace/turbine_cad/renders/rot_try.stl', tolerance=0.05)
    cq.exporters.export(cq.Workplane().add(vane), '/workspace/turbine_cad/renders/vane_try.stl', tolerance=0.03)
    cq.exporters.export(cq.Workplane().add(blade), '/workspace/turbine_cad/renders/blade_try.stl', tolerance=0.03)
