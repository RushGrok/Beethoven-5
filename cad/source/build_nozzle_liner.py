#!/usr/bin/env python3
"""Separate ejector-fed perforated cooling liner for the exit nozzle.

The liner inner surface retains the original gas path, including the 40.4 mm exit.
Wall thickness and cooling gap are measured normal to the liner surface.
"""
import math, os, sys, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cadquery as cq
from cadquery import Vector
import build_turbine as bt

NL = dict(
    wall=0.8, gap=1.5, hole_d=1.5, target_open=0.065,
    n_rows=12, n_ribs=4, rib_angle=2.4, rib_start_angle=45.0,
    close_front=True, front_close_t=1.0,
    n_slots=12, slot_len=8.0, slot_w=3.0, slot_z_offset=9.0,
)

def geometry(z_start, exit_d):
    P = bt.NOZ
    z0 = z_start
    z1 = z_start + bt.CAS['flange_t']
    z2 = z_start + P['length']
    r0 = P['inlet_d'] / 2.0
    r2 = exit_d / 2.0
    slope = (r0 - r2) / (z2 - z1)
    norm = math.sqrt(1.0 + slope * slope)

    def radius(z, d=0.0):
        cylinder = r0 + d
        cone = r0 - slope * (z - z1) + d * norm
        return min(cylinder, cone)

    def transition(d=0.0):
        return z1 + d * (norm - 1.0) / slope

    def path(d=0.0, za=None, zb=None):
        """Polyline at normal offset d, from za to zb."""
        za = z0 if za is None else za
        zb = z2 if zb is None else zb
        pts = [(radius(za, d), za)]
        zt = transition(d)
        if za < zt < zb:
            pts.append((radius(zt, d), zt))
        pts.append((radius(zb, d), zb))
        return pts

    def band(da, db, za=None, zb=None):
        return path(db, za, zb) + list(reversed(path(da, za, zb)))

    return dict(z0=z0, z1=z1, z2=z2, r0=r0, r2=r2, slope=slope, norm=norm,
                radius=radius, path=path, band=band)


def rib_angles():
    return [(NL['rib_start_angle'] + 360.0 * k / NL['n_ribs']) % 360.0
            for k in range(NL['n_ribs'])]


def hole_layout(z_start, exit_d):
    g = geometry(z_start, exit_d)
    z0, z1, z2 = g['z0'], g['z1'], g['z2']
    t = NL['wall']
    d = NL['hole_d']
    cyl_len = z1 - z0
    cone_len = math.hypot(z2-z1, g['r0']-g['r2'])
    total = cyl_len + cone_len
    n = NL['n_rows']
    ds = total / n
    sectors = NL['n_ribs']
    sector = 360.0 / sectors
    ha = math.pi * d*d / 4

    stations = []
    for i in range(n):
        s = (i + 0.5) * ds
        z = z0 + s if s <= cyl_len else z1 + (s-cyl_len) / g['norm']
        stations.append(z)

    def generate(target):
        holes, rows = [], []
        for i, z in enumerate(stations):
            rm = g['radius'](z) + t*g['norm']/2
            usable_margin = NL['rib_angle']/2 + math.degrees((d/2 + 1.0) / rm)
            lo, hi = usable_margin, sector-usable_margin
            usable = hi-lo
            ideal = target * (2*math.pi*rm) * ds / ha / sectors
            # Alternate rows use a half-pitch shift within each sector.
            if i % 2 == 0:
                m = max(2, int(math.floor(ideal + 0.5)))
            else:
                m = max(2, int(math.floor(ideal + 0.5)))
            if i % 2 == 0:
                fracs = [(j + 0.25) / m for j in range(m)]
            else:
                fracs = [(j + 0.75) / m for j in range(m)]
            count = 0
            for k, ra in enumerate(rib_angles()):
                for f in fracs:
                    a = (ra + lo + usable*f) % 360.0
                    holes.append(dict(z=z, angle=a, row=i))
                    count += 1
            rows.append(dict(z=round(z, 3), inner_radius=round(g['radius'](z), 3), holes=count))
        return holes, rows

    # Choose the scale giving open area closest to the target.
    mid = g['path'](t/2)
    area = 0.0
    for (ra, za), (rb, zb) in zip(mid[:-1], mid[1:]):
        area += math.pi * (ra+rb) * math.hypot(rb-ra, zb-za)

    best = None
    for q in range(-20, 21):
        target = NL['target_open'] * (1 + q*0.005)
        holes, rows = generate(target)
        ratio = len(holes)*ha/area
        score = abs(ratio-NL['target_open'])
        if best is None or score < best[0]:
            best = (score, holes, rows, ratio)
    _, holes, rows, ratio = best
    return holes, dict(
        hole_count=len(holes), hole_diameter=d, rows=rows,
        row_spacing_meridional=round(ds, 3),
        midwall_area_mm2=round(area, 1),
        hole_area_mm2=round(len(holes)*ha, 1),
        open_area_percent=round(100*ratio, 2),
    )


def solid(shape):
    shape = bt.as_solid(shape)
    if not shape.isValid():
        shape = bt.as_solid(shape.fix())
    return shape


def build(z_start=None, exit_d=None):
    if z_start is None:
        z_start = bt.CAS['z_front'] + bt.CAS['length']
    if exit_d is None:
        exit_d = round(bt.nozzle_exit()['exit_d'], 1)

    g = geometry(z_start, exit_d)
    z0, z1, z2 = g['z0'], g['z1'], g['z2']
    R = g['radius']
    t, gap = NL['wall'], NL['gap']
    off = t + gap
    w = bt.NOZ['wall']
    rf = bt.CAS['flange_od']/2

    # Preserve flange OD and bolt pattern. Outer conical surface retains the
    # original wall thickness relative to the enlarged inner surface.
    inner = g['path'](off)
    outer = [
        (rf, z0), (rf, z1),
        (R(z1, off) + w + 1.5, z1),
        (R(z2, off) + w, z2),
    ]
    shell_pts = [(inner[0][0], z0)] + outer + list(reversed(inner))[:-1]
    shell = bt.revolve_profile(shell_pts)
    for hcut in bt.bolt_cuts(bt.CAS['bc_d'], bt.CAS['n_bolts'], bt.CAS['bolt_d'],
                             z_start-1, bt.CAS['flange_t']+2):
        shell = shell.cut(hcut)

    # Ambient-air slots, clocked between the four standoff ribs.
    zs = z_start + NL['slot_z_offset']
    sw, sl = NL['slot_w'], NL['slot_len']
    rr = sw/2
    half = (sl-sw)/2
    x0, lx = g['r0']-3.0, 20.0
    slot = cq.Solid.makeBox(lx, 2*half, sw, Vector(x0, -half, zs-rr))
    for yy in (-half, half):
        slot = slot.fuse(cq.Solid.makeCylinder(rr, lx, Vector(x0, yy, zs), Vector(1, 0, 0)))
    slots = [slot.rotate((0, 0, 0), (0, 0, 1), 360.0*k/NL['n_slots'])
             for k in range(NL['n_slots'])]
    shell = solid(shell.cut(*slots).clean())

    liner = bt.revolve_profile(g['band'](0.0, t))
    holes, info = hole_layout(z_start, exit_d)
    cutters = []
    for h in holes:
        z, a = h['z'], math.radians(h['angle'])
        r = R(z)
        if z <= z1:
            nr, nz = 1.0, 0.0
        else:
            nr, nz = 1.0/g['norm'], g['slope']/g['norm']
        direction = Vector(nr*math.cos(a), nr*math.sin(a), nz)
        p = Vector(r*math.cos(a), r*math.sin(a), z) - direction*3.0
        cutters.append(cq.Solid.makeCylinder(NL['hole_d']/2, 9.0, p, direction))
    print(f"cutting {len(cutters)} liner holes...", flush=True)
    liner = solid(liner.cut(*cutters))

    # Ribs are fused into the liner and terminate exactly on the shell bore.
    rib_z0 = z0 + (NL['front_close_t']/2 if NL['close_front'] else 0.5)
    rib_z2 = z2
    rib_pts = g['band'](t-0.3, off, rib_z0, rib_z2)
    base_rib = (cq.Workplane("XZ").polyline(rib_pts).close()
                .revolve(NL['rib_angle'], (0, 0), (0, 1)).val())
    c = base_rib.Center()
    base_rib = base_rib.rotate((0, 0, 0), (0, 0, 1), -math.degrees(math.atan2(c.y, c.x)))

    additions = [base_rib.rotate((0, 0, 0), (0, 0, 1), a) for a in rib_angles()]
    if NL['close_front']:
        fc = NL['front_close_t']
        additions.append(bt.revolve_profile([
            (R(z0, t-0.3), z0),
            (R(z0, off), z0),
            (R(z0, off), z0+fc),
            (R(z0, t-0.3), z0+fc),
        ]))
    liner = solid(liner.fuse(*additions).clean())

    # Hollow Inconel 625 tail cone; three struts terminate on the liner bore.
    from build_tail_cone import build_geometry
    tail = build_geometry(z_start, exit_d)

    slot_area = NL['n_slots']*((sl-sw)*sw + math.pi*rr*rr)
    exit_r0, exit_r1 = R(z2, t), R(z2, off)
    exit_area = math.pi*(exit_r1**2-exit_r0**2)
    rib_exit_area = NL['n_ribs'] * NL['rib_angle']/360.0 * exit_area
    info.update(dict(
        z=[z0, z2], axial_length=z2-z0,
        liner_inlet_inner_d=round(2*R(z0), 3),
        liner_exit_inner_d=round(2*R(z2), 3),
        liner_exit_outer_d=round(2*R(z2, t), 3),
        liner_wall_normal=t,
        cooling_gap_normal=gap,
        cooling_gap_radial_cone=round(gap*g['norm'], 3),
        shell_inlet_inner_d=round(2*R(z0, off), 3),
        shell_exit_inner_d=round(2*R(z2, off), 3),
        shell_exit_outer_d=round(2*(R(z2, off)+w), 3),
        flange_od=2*rf, flange_z=[z0, z1],
        ribs=dict(count=NL['n_ribs'], angles=rib_angles(),
                  angular_width_deg=NL['rib_angle'], height_normal=gap,
                  width_range_mm=[
                      round(math.radians(NL['rib_angle'])*R(z2, t), 2),
                      round(math.radians(NL['rib_angle'])*R(z0, off), 2)],
                  z=[rib_z0, rib_z2]),
        front_closure=dict(enabled=NL['close_front'], axial_thickness=NL['front_close_t']),
        slots=dict(count=NL['n_slots'], length=sl, width=sw, center_z=zs,
                   projected_area_mm2=round(slot_area, 1)),
        exit_cooling_area_mm2=round(exit_area-rib_exit_area, 1),
    ))
    return shell, liner, tail, info


if __name__ == "__main__":
    shell, liner, tail, info = build()
    for name, s in [('shell', shell), ('liner', liner), ('tail', tail)]:
        print(name, s.isValid(), len(s.Solids()), round(s.Volume(), 2), flush=True)
    print(json.dumps(info, indent=2))
