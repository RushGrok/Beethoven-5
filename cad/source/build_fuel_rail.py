#!/usr/bin/env python3
"""Hollow fuel manifold, inlet feed tube and six fuel needles for the 40 N v2 engine.

Run this script to rebuild only the fuel parts, assemblies, validation and mass report
from the existing separate STEP files. build_engine_v2.py uses the same geometry.
Units: mm. Engine axis Z.
"""
import os, sys, math, json, struct, itertools, time
from multiprocessing import get_context
import cadquery as cq
from cadquery import Vector
from OCP.BRepClass3d import BRepClass3d_SolidClassifier
from OCP.TopAbs import TopAbs_IN, TopAbs_ON
from OCP.gp import gp_Pnt

ROOT = "/workspace/turbine_cad"
OUT = os.path.join(ROOT, "out_parts")
SHARE = os.path.join(ROOT, "share")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

RING_R = 35.5
RING_Z = 14.0
RING_OD = 4.0
WALL = 0.4
NEEDLE_OD = 2.0
NEEDLE_ID = 0.3
FEED_END_R = 53.5
ANGLES = [180.0, 120.0, 60.0, 0.0, 300.0, 240.0]


def single(shape):
    solids = shape.Solids()
    if len(solids) != 1:
        raise RuntimeError(f"Expected one solid, found {len(solids)}")
    if not solids[0].isValid():
        raise RuntimeError("Invalid fuel-system solid")
    return solids[0]


def polar(r, a, z):
    t = math.radians(a)
    return Vector(r * math.cos(t), r * math.sin(t), z)


def build_fuel_parts():
    ro = RING_OD / 2
    ri = ro - WALL
    outer = cq.Solid.makeTorus(RING_R, ro, Vector(0, 0, RING_Z), Vector(0, 0, 1))
    inner = cq.Solid.makeTorus(RING_R, ri, Vector(0, 0, RING_Z), Vector(0, 0, 1))
    feed_bore = cq.Solid.makeCylinder(ri, FEED_END_R + 1 - RING_R,
                                      polar(RING_R, 270, RING_Z), Vector(0, -1, 0))
    ring = outer.cut(inner).cut(feed_bore)

    # Separate straight feed tube: saddled onto the manifold and inserted
    # 2 mm into the internal socket of the fuel inlet fitting.
    feed = cq.Solid.makeCylinder(ro, FEED_END_R - RING_R, polar(RING_R, 270, RING_Z), Vector(0, -1, 0))
    feed = feed.cut(outer).cut(feed_bore)
    # Move the axisymmetric tube's seam away from the tangent saddle to avoid
    # non-manifold STL edges; the physical geometry is unchanged.
    feed = feed.rotate((0, 0, RING_Z), (0, -1, RING_Z), 30)

    parts = {"14b_fuel_feed_tube": single(feed)}
    for i, a in enumerate(ANGLES, 1):
        bore = cq.Solid.makeCylinder(NEEDLE_ID / 2, 4.0, polar(RING_R, a, RING_Z), Vector(0, 0, 1))
        ring = ring.cut(bore)
        # Fish-mouth the needle base so its entire rim meets the manifold wall.
        needle = cq.Solid.makeCylinder(NEEDLE_OD / 2, 17.0 - 15.5, polar(RING_R, a, 15.5), Vector(0, 0, 1))
        needle = needle.cut(outer).cut(bore)
        parts[f"03n{i}_fuel_needle"] = single(needle)
    # Do not call clean() on the ring: unifying its toroidal faces can corrupt it.
    ring = single(ring)
    feed = max(feed.cut(ring).Solids(), key=lambda q: q.Volume())
    parts["14b_fuel_feed_tube"] = single(feed)
    parts["03r_fuel_manifold_ring"] = ring
    return parts


def mount_vaporizers(parts):
    """Seat each vaporizer in the existing combustor head and add brazing collars."""
    liner = parts["03_combustor_liner"]
    for i, a in enumerate(ANGLES, 1):
        # Fill the original 0.2 mm radial clearance; the 6 mm tube then contacts
        # the 6 mm hole through the 1 mm head plate (z = 22.5 to 23.5).
        fill = cq.Solid.makeCylinder(3.2, 1.0, polar(RING_R, a, 22.5), Vector(0, 0, 1))
        liner = liner.fuse(fill)
        liner = liner.cut(cq.Solid.makeCylinder(3.0, 3.0, polar(RING_R, a, 21.5), Vector(0, 0, 1)))

        # Upstream boss integral with the head plate.
        boss = cq.Solid.makeCylinder(4.6, 1.2, polar(RING_R, a, 21.3), Vector(0, 0, 1))
        boss = boss.cut(cq.Solid.makeCylinder(3.0, 3.2, polar(RING_R, a, 20.3), Vector(0, 0, 1)))
        liner = liner.fuse(boss)

        n = f"03s{i}_vaporizer_stick"
        collar = cq.Solid.makeCylinder(4.2, 1.5, polar(RING_R, a, 19.8), Vector(0, 0, 1))
        collar = collar.cut(cq.Solid.makeCylinder(2.2, 3.5, polar(RING_R, a, 18.8), Vector(0, 0, 1)))
        parts[n] = single(parts[n].fuse(collar))
    parts["03_combustor_liner"] = single(liner)
    hole = cq.Solid.makeCylinder(2.5, 8.0, polar(49.0, 270, RING_Z), Vector(0, -1, 0))
    parts["04_casing_body"] = single(parts["04_casing_body"].cut(hole))
    return parts


def load(name):
    return cq.importers.importStep(os.path.join(OUT, name + ".step")).val()


def inside(classifier, p):
    classifier.Perform(gp_Pnt(*p), 1e-6)
    return classifier.State() in (TopAbs_IN, TopAbs_ON)


def check_fuel_path(parts):
    """Trace line segments through the exported solids, including the six vaporizer bends."""
    selected = {}
    for n, s in parts.items():
        b = s.BoundingBox()
        if b.zmax >= 13 and b.zmin <= 51:
            cls = BRepClass3d_SolidClassifier(s.wrapped)
            selected[n] = (b, cls)
    paths = {
        "inlet": ((0, -66, RING_Z), (0, -RING_R, RING_Z)),
    }
    for k in range(72):
        paths[f"ring_{k}"] = (polar(RING_R, 5*k, RING_Z).toTuple(),
                              polar(RING_R, 5*(k+1), RING_Z).toTuple())
    for i, a in enumerate(ANGLES, 1):
        def p(r, z):
            return polar(r, a, z).toTuple()
        paths[f"needle_{i}"] = (p(RING_R, RING_Z), p(RING_R, 45.9))
        bend = []
        for k in range(13):
            t = math.pi * k / 12
            bend.append(p(31.9 + 3.6 * math.cos(t), 45.9 + 3.6 * math.sin(t)))
        for k in range(12):
            paths[f"vaporizer_{i}_bend_{k}"] = (bend[k], bend[k+1])
        paths[f"vaporizer_{i}_outlet"] = (p(28.3, 45.9), p(28.3, 35.0))

    blocked = []
    samples = 0
    for label, (a, b) in paths.items():
        count = max(2, int(math.ceil(math.dist(a, b) / 0.2)) + 1)
        points = [tuple(a[j] + (b[j]-a[j]) * k/(count-1) for j in range(3)) for k in range(count)]
        # Also test the lumen around each narrow needle passage.
        if label.startswith("needle_"):
            base = list(points)
            for q in base:
                for dx, dy in ((.10, 0), (-.10, 0), (0, .10), (0, -.10)):
                    points.append((q[0]+dx, q[1]+dy, q[2]))
        samples += len(points)
        lo = [min(q[j] for q in points) for j in range(3)]
        hi = [max(q[j] for q in points) for j in range(3)]
        for n, (bb, cls) in selected.items():
            if (hi[0] < bb.xmin or lo[0] > bb.xmax or hi[1] < bb.ymin or
                lo[1] > bb.ymax or hi[2] < bb.zmin or lo[2] > bb.zmax):
                continue
            hits = [q for q in points if inside(cls, q)]
            if hits:
                blocked.append(dict(path=label, part=n, samples=len(hits), first=[round(x, 3) for x in hits[0]]))

    # Confirm that the vapourizers are actual tubes, not merely empty space.
    vapor = {}
    for i, a in enumerate(ANGLES, 1):
        n = f"03s{i}_vaporizer_stick"
        cls = BRepClass3d_SolidClassifier(parts[n].wrapped)
        test = []
        pts = [(RING_R, 16.6), (RING_R, 25), (RING_R, 40), (28.3, 40), (28.3, 36.0)]
        ok = True
        for r, z in pts:
            center = inside(cls, polar(r, a, z).toTuple())
            walls = [inside(cls, polar(r+d, a, z).toTuple()) for d in (-2.6, 2.6)]
            ok = ok and not center and all(walls)
        t = cls
        for k in range(1, 12):
            ang = math.pi*k/12
            c = (31.9+3.6*math.cos(ang), 45.9+3.6*math.sin(ang))
            ok = ok and not inside(t, polar(c[0], a, c[1]).toTuple())
            for d in (-2.6, 2.6):
                rr = 3.6+d
                ok = ok and inside(t, polar(31.9+rr*math.cos(ang), a, 45.9+rr*math.sin(ang)).toTuple())
        vapor[n] = dict(hollow=bool(ok), od_mm=6.0, id_mm=4.4)
    return dict(clear=not blocked and all(x["hollow"] for x in vapor.values()),
                sampled_points=samples, blocked=blocked, vaporizers=vapor)


_PARTS = None

def overlap_pair(pair):
    a, b = pair
    try:
        common = _PARTS[a].intersect(_PARTS[b])
        v = sum(s.Volume() for s in common.Solids())
        return a, b, v, None
    except Exception as e:
        return a, b, 0.0, str(e)


def stl_data(path):
    data = open(path, "rb").read()
    if len(data) < 84:
        raise RuntimeError("Invalid STL: " + path)
    count = struct.unpack("<I", data[80:84])[0]
    if len(data) != 84 + 50*count:
        raise RuntimeError("Expected binary STL: " + path)
    return data


def write_no_cover(names):
    ordered = []
    for n in names:
        if n in ("04_casing_body", "05_inlet_compressor_cover") or n.startswith("03s"):
            continue
        ordered.append(n)
        if n == "03r_fuel_manifold_ring":
            ordered.extend(f"03s{i}_vaporizer_stick" for i in range(1, 7))

    chunks = [stl_data(os.path.join(OUT, n + ".stl"))[84:] for n in ordered]
    count = sum(len(c)//50 for c in chunks)
    header = b"KJ66 40N no cover".ljust(80, b" ")
    path = os.path.join(SHARE, "00_assembly_microturbine_40N_no_cover.stl")
    os.makedirs(SHARE, exist_ok=True)
    with open(path, "wb") as f:
        f.write(header + struct.pack("<I", count))
        for c in chunks:
            f.write(c)
    return path


def check_mounting(parts):
    liner = parts["03_combustor_liner"]
    out = {}
    for i, a in enumerate(ANGLES, 1):
        sn = f"03s{i}_vaporizer_stick"
        nn = f"03n{i}_fuel_needle"
        stick, needle = parts[sn], parts[nn]
        sc = BRepClass3d_SolidClassifier(stick.wrapped)
        nc = BRepClass3d_SolidClassifier(needle.wrapped)
        lc = BRepClass3d_SolidClassifier(liner.wrapped)
        tip = needle.BoundingBox().zmax
        tip_point = polar(RING_R, a, tip - 0.05)
        # Needle material just below its tip must lie within the vaporizer bore.
        radial_tip = polar(RING_R + 0.8, a, tip - 0.05)
        tip_inside = (stick.BoundingBox().zmin < tip < 45.9
                      and inside(nc, radial_tip.toTuple())
                      and not inside(sc, radial_tip.toTuple())
                      and not inside(sc, tip_point.toTuple()))
        # Surrounding vaporizer wall at the same axial station.
        surrounding = all(inside(sc, polar(RING_R + d, a, tip - .05).toTuple()) for d in (-2.6, 2.6))
        wall_contact = all(
            inside(sc, polar(RING_R+d, a, 23.0).toTuple()) is False
            and inside(lc, polar(RING_R+d, a, 23.0).toTuple())
            and inside(sc, polar(RING_R+d*.99, a, 23.0).toTuple())
            for d in (-3.01, 3.01))
        # Use fixed offsets either side of the interface.
        wall_contact = all(
            inside(sc, polar(RING_R + sign*2.99, a, 23.0).toTuple())
            and inside(lc, polar(RING_R + sign*3.01, a, 23.0).toTuple())
            for sign in (-1, 1))
        collar_contact = (inside(sc, polar(RING_R+3.5, a, 21.29).toTuple())
                          and inside(lc, polar(RING_R+3.5, a, 21.31).toTuple()))
        overlap = sum(q.Volume() for q in stick.intersect(liner).Solids())
        dist = stick.distance(liner)
        out[sn] = dict(distance_to_liner_mm=round(dist, 6), overlap_mm3=round(overlap, 6),
                       wall_contact=bool(wall_contact), collar_contact=bool(collar_contact),
                       needle=nn, needle_tip_z_mm=round(tip, 3),
                       vaporizer_inlet_z_mm=round(stick.BoundingBox().zmin, 3),
                       needle_insertion_mm=round(tip-stick.BoundingBox().zmin, 3),
                       needle_tip_inside=bool(tip_inside and surrounding))
    connections = {}
    for a, b in [("14_fuel_inlet_fitting", "14b_fuel_feed_tube"),
                 ("14b_fuel_feed_tube", "03r_fuel_manifold_ring")] + [
                 ("03r_fuel_manifold_ring", f"03n{i}_fuel_needle") for i in range(1, 7)]:
        connections[a + " -- " + b] = round(parts[a].distance(parts[b]), 6)
    ok = (all(v["distance_to_liner_mm"] < 1e-5 and v["overlap_mm3"] <= .01
              and v["wall_contact"] and v["collar_contact"] and v["needle_tip_inside"]
              for v in out.values())
          and all(v < 1e-5 for v in connections.values()))
    return dict(ok=ok, head_plate_z_mm=[22.5, 23.5], hole_diameter_mm=6.0,
                liner_boss_od_mm=9.2, liner_boss_z_mm=[21.3, 22.5],
                vaporizer_collar_od_mm=8.4, vaporizer_collar_z_mm=[19.8, 21.3],
                vaporizers=out, connection_distances_mm=connections)


def metadata(parts, no_cover):
    return dict(
        manifold_centerline_radius_mm=RING_R, manifold_z_mm=RING_Z,
        manifold_od_mm=RING_OD, manifold_id_mm=RING_OD-2*WALL, manifold_wall_mm=WALL,
        inlet_feed=dict(part="14b_fuel_feed_tube", od_mm=RING_OD, id_mm=RING_OD-2*WALL,
                        connector_od_mm=5.0, angle_deg=270, end_radius_mm=FEED_END_R),
        needles=dict(count=6, od_mm=NEEDLE_OD, id_mm=NEEDLE_ID,
                     wall_mm=(NEEDLE_OD-NEEDLE_ID)/2, base="saddled onto manifold"),
        fuel_path=check_fuel_path(parts), mounting=check_mounting(parts),
        assembly_solids=len(parts), no_cover_assembly=no_cover)


def add_feed_order(parts, feed):
    from build_engine_ports import PORT_NEW
    new_names=set(PORT_NEW.values())
    out={}
    for n,p in parts.items():
        if n in new_names:
            continue
        out[n]=p
        if n in PORT_NEW:
            child=PORT_NEW[n]
            out[child]=feed if child=="14b_fuel_feed_tube" else parts.get(child)
    return out


def main():
    global _PARTS
    import trimesh
    import build_engine_v2 as engine

    validation_path = os.path.join(OUT, "validation.json")
    old = json.load(open(validation_path))
    names = list(add_feed_order({n: None for n in old["parts"]}, None))
    # Rebuild from the original port and mounting geometry so repeated runs
    # produce the same result.
    backup = os.path.join(ROOT, "backup_before_fuel_rail", "out_parts")
    from build_engine_ports import build_ports, PORT_INPUTS
    new_names = {"14b_fuel_feed_tube", "13b_glow_plug", "15b_egt_probe"}
    current = {}
    reset = set(PORT_INPUTS + [f"03s{i}_vaporizer_stick" for i in range(1,7)])
    for n in names:
        if n in new_names:
            continue
        if n in reset:
            current[n] = cq.importers.importStep(os.path.join(backup,n+".step")).val()
        else:
            current[n] = load(n)
    fuel = build_fuel_parts()
    changed = dict(fuel)
    mounting_input = {n: current[n] for n in reset}
    mount_vaporizers(mounting_input)
    build_ports(mounting_input)
    changed.update(mounting_input)
    resume = "--resume" in sys.argv
    if resume:
        changed = {n: changed[n] for n in ("13b_glow_plug", "15b_egt_probe")}
    for n, shape in changed.items():
        cq.exporters.export(cq.Workplane().add(shape), os.path.join(OUT, n + ".step"))
        cq.exporters.export(cq.Workplane().add(shape), os.path.join(OUT, n + ".stl"),
                            tolerance=0.012, angularTolerance=0.10)
        print("exported", n, flush=True)

    parts = {}
    results = {}
    for n in names:
        shape = load(n)
        sols = shape.Solids()
        valid = bool(shape.isValid() and len(sols) == 1 and all(q.isValid() for q in sols))
        bb = shape.BoundingBox()
        results[n] = dict(valid=valid, solids=len(sols), volume_mm3=round(sum(q.Volume() for q in sols), 1),
                          z=[round(bb.zmin, 2), round(bb.zmax, 2)],
                          step=os.path.join(OUT, n + ".step"), stl=os.path.join(OUT, n + ".stl"))
        parts[n] = sols[0] if len(sols) == 1 else shape
        print(f"{n}: valid={valid} solids={len(sols)} vol={results[n]['volume_mm3']}", flush=True)
    if not all(r["valid"] for r in results.values()):
        raise RuntimeError("Invalid parts; see output above")

    if resume:
        from build_engine_ports import PORT_INPUTS
        changed_names = (set(PORT_INPUTS) | {"13b_glow_plug","14b_fuel_feed_tube","15b_egt_probe","03r_fuel_manifold_ring"}
                         | {f"03n{i}_vaporizer_stick" for i in []})
        changed_names |= {f"03n{i}_fuel_needle" for i in range(1,7)}
        changed_names |= {f"03s{i}_vaporizer_stick" for i in range(1,7)}
        changed = {n: parts[n] for n in sorted(changed_names)}
    stl_checks = {}
    for n in changed:
        m = trimesh.load(os.path.join(OUT, n + ".stl"), force="mesh")
        stl_checks[n] = dict(watertight=bool(m.is_watertight), winding_consistent=bool(m.is_winding_consistent),
                             volume_mm3=round(float(m.volume), 4))
    print("STL:", json.dumps(stl_checks), flush=True)
    if not all(x["watertight"] and x["winding_consistent"] for x in stl_checks.values()):
        raise RuntimeError("Invalid STL")

    no_cover_path = os.path.join(SHARE, "00_assembly_microturbine_40N_no_cover.stl")
    meta = metadata(parts, no_cover_path)
    print("FUEL PATH:", json.dumps(meta["fuel_path"]), flush=True)
    print("MOUNTING:", json.dumps(meta["mounting"]), flush=True)
    if not meta["fuel_path"]["clear"] or not meta["mounting"]["ok"]:
        raise RuntimeError("Fuel path or mounting check failed")
    from build_engine_ports import port_report
    meta["ports"] = port_report(parts)
    print("PORTS:", json.dumps(meta["ports"]), flush=True)
    meta["stl"] = stl_checks

    _PARTS = parts
    bbs = {n: parts[n].BoundingBox() for n in names}
    pairs = []
    for a, b in itertools.combinations(names, 2):
        ba, bb = bbs[a], bbs[b]
        if ba.zmax < bb.zmin - 1e-6 or bb.zmax < ba.zmin - 1e-6:
            continue
        if ba.xmax < bb.xmin or bb.xmax < ba.xmin or ba.ymax < bb.ymin or bb.ymax < ba.ymin:
            continue
        pairs.append((a, b))
    overlaps = []
    if True:
        for k, (a, b, v, err) in enumerate(map(overlap_pair, pairs), 1):
            if err:
                overlaps.append((a, b, "error " + err))
            elif v > 0.01:
                overlaps.append((a, b, round(v, 3)))
            if k % 10 == 0 or err or v > .01:
                print(f"overlap check {k}/{len(pairs)}: {a}, {b}: {err or round(v, 4)}", flush=True)
    overlaps.sort()
    print("OVERLAPS:", overlaps, flush=True)


    assy = cq.Assembly(name="microturbine_40N_v2")
    for n in names:
        assy.add(parts[n], name=n)
    astep = os.path.join(OUT, "00_assembly_microturbine_40N.step")
    astl = os.path.join(OUT, "00_assembly_microturbine_40N.stl")
    assy.export(astep)
    comp = cq.Compound.makeCompound([parts[n] for n in names])
    cq.exporters.export(cq.Workplane().add(comp), astl, tolerance=0.06, angularTolerance=0.2)
    write_no_cover(names)
    print("assemblies written", astep, astl, no_cover_path, flush=True)

    total = len(names)*(len(names)-1)//2
    old.update(parts=results, overlaps=overlaps, assembly=[astep, astl],
               overlap_check=dict(total_pairs=total, boolean_pairs=len(pairs),
                                  separated_by_bounding_boxes=total-len(pairs), threshold_mm3=0.01),
               fuel_system=meta)
    with open(validation_path, "w") as f:
        json.dump(old, f, indent=2, default=str)
    engine.write_mass_report(results)
    print("done", flush=True)


if __name__ == "__main__":
    main()
