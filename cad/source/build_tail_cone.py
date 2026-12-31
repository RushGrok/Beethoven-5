#!/usr/bin/env python3
"""Hollow Inconel 625 tail cone with three integral radial mounting struts."""
import os, sys, math, json, itertools
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cadquery as cq
from cadquery import Vector

ROOT = "/workspace/turbine_cad"
OUT = os.path.join(ROOT, "out_parts")
WALL = 0.7  # mm, normal to the sheet surface
DENSITY = 8.44  # g/cm3, Inconel 625

def strut_angle(i):
    import build_turbine as bt
    # Place two struts where the top-down cutaway shows the mounting.
    return (85.0 + 360.0*i/bt.NOZ["n_struts"]) % 360.0


def build_geometry(z_start, exit_d):
    import build_turbine as bt
    import build_nozzle_liner as nl
    P = bt.NOZ
    cb = P["cone_base_d"] / 2
    z0 = z_start + 3.0
    zc = z0 + 8.0
    tip = zc + P["cone_len"]
    k = cb / P["cone_len"]
    norm = math.sqrt(1 + k*k)
    t = WALL
    zi = tip - (cb - t + t*norm) / k
    inner_tip = tip - t*norm/k
    cone = bt.revolve_profile([
        (cb, z0), (cb, zc), (0, tip),
        (0, inner_tip), (cb-t, zi), (cb-t, z0)
    ])
    cone = bt.as_solid(cone)

    g = nl.geometry(z_start, exit_d)
    R = g["radius"]
    # Struts start in the middle of the cone wall, leaving the interior clear.
    zs, ze = z0, z0 + 2.0
    inner = cb - t/2
    outer = bt.NOZ["inlet_d"]/2 + 3
    struts = []
    for i in range(P["n_struts"]):
        s = cq.Solid.makeBox(outer-inner, P["strut_t"], ze-zs,
                             Vector(inner, -P["strut_t"]/2, zs))
        struts.append(s.rotate((0,0,0),(0,0,1), strut_angle(i)))
    bore = bt.revolve_profile([(0, zs-1)] + g["path"](0, zs-1, ze+1) + [(0, ze+1)])
    tail = cone
    for s in struts:
        s = bt.as_solid(s.intersect(bore).clean())
        tail = tail.fuse(s)
    tail = bt.as_solid(tail.clean())
    return tail

def export(shape):
    import numpy as np
    import trimesh
    from OCP.BRepMesh import BRepMesh_IncrementalMesh
    step = os.path.join(OUT, "06b_tail_cone.step")
    stl = os.path.join(OUT, "06b_tail_cone.stl")
    cq.exporters.export(cq.Workplane().add(shape), step)
    cq.exporters.export(cq.Workplane().add(shape), stl, tolerance=.025, angularTolerance=.08)
    m = trimesh.load(stl, force="mesh")
    if not (m.is_watertight and m.is_winding_consistent and m.is_volume):
        clean = m.copy()
        clean.update_faces(clean.nondegenerate_faces())
        clean.update_faces(clean.unique_faces())
        clean.remove_unreferenced_vertices()
        clean.merge_vertices()
        trimesh.repair.fix_normals(clean)
        clean.export(stl)
        m = trimesh.load(stl, force="mesh")
    if not (m.is_watertight and m.is_winding_consistent and m.is_volume):
        raise RuntimeError("Tail cone STL is not a closed, consistently oriented mesh")
    return m


def exact_bounds(shape):
    from OCP.Bnd import Bnd_Box
    from OCP.BRepBndLib import BRepBndLib
    b = Bnd_Box()
    BRepBndLib.AddOptimal_s(shape.wrapped, b, False, False)
    return list(b.Get())


def main():
    import trimesh
    import build_turbine as bt
    import build_fuel_rail as fuel
    import build_engine_v2 as engine

    vp = os.path.join(OUT, "validation.json")
    report = json.load(open(vp))
    names = list(fuel.add_feed_order({n: None for n in report["parts"]}, None))
    z_start = bt.CAS["z_front"] + bt.CAS["length"]
    exit_d = round(bt.nozzle_exit()["exit_d"], 1)
    rebuild = "--assemble-existing" not in sys.argv
    if rebuild:
        export(build_geometry(z_start, exit_d))

    parts = {}
    for n in names:
        s = fuel.load(n)
        sols = s.Solids()
        parts[n] = sols[0] if len(sols) == 1 else s

    N = "06b_tail_cone"
    tail = parts[N]
    mesh = trimesh.load(os.path.join(OUT, N + ".stl"), force="mesh")
    tb = exact_bounds(tail)
    valid = bool(tail.isValid() and len(tail.Solids()) == 1)
    report["parts"][N] = dict(valid=valid, solids=len(tail.Solids()),
        volume_mm3=round(tail.Volume(), 1), z=[round(tb[2], 2), round(tb[5], 2)],
        step=os.path.join(OUT, N+".step"), stl=os.path.join(OUT, N+".stl"),
        stl_watertight=bool(mesh.is_watertight))

    bbs = {n: parts[n].BoundingBox() for n in names}
    overlaps = []
    checked = []
    distances = {}
    full = 0
    for a, b in itertools.combinations(names, 2):
        ba, bb = bbs[a], bbs[b]
        if ba.zmax < bb.zmin-1e-6 or bb.zmax < ba.zmin-1e-6:
            continue
        if ba.xmax < bb.xmin or bb.xmax < ba.xmin or ba.ymax < bb.ymin or bb.ymax < ba.ymin:
            continue
        full += 1
        if N not in (a, b):
            continue
        other = b if a == N else a
        try:
            common = tail.intersect(parts[other])
            v = sum(s.Volume() for s in common.Solids())
            checked.append(dict(part=other, overlap_mm3=round(v, 6)))
            print("overlap", N, other, round(v, 6), flush=True)
            if v > .01:
                overlaps.append([a, b, round(v, 3)])
        except Exception as ex:
            overlaps.append([a, b, "error " + str(ex)])

    # Verify each individual strut contacts the liner.
    liner = parts["06c_nozzle_perforated_liner"]
    strut_contacts = []
    angles = [strut_angle(i) for i in range(bt.NOZ["n_struts"])]
    z0 = z_start + 3.0
    for angle in angles:
        a = math.radians(angle)
        radius = bt.NOZ["inlet_d"]/2
        pt = (radius*math.cos(a), radius*math.sin(a), z0+1.0)
        vertex = cq.Vertex.makeVertex(*pt)
        dt, dl = tail.distance(vertex), liner.distance(vertex)
        strut_contacts.append(dict(angle_deg=angle, point_mm=[round(x, 4) for x in pt],
                                   tail_distance_mm=round(dt, 6), liner_distance_mm=round(dl, 6),
                                   contact=bool(dt < 1e-4 and dl < 1e-4)))

    turbine = parts["08_turbine_wheel"]
    turb_b = exact_bounds(turbine)
    shaft_b = exact_bounds(parts["10_shaft"])
    axial = tb[2] - turb_b[5]
    for n in ["06c_nozzle_perforated_liner", "06_exit_nozzle", "15b_egt_probe"]:
        distances[n] = round(tail.distance(parts[n]), 6)
    distances["08_turbine_wheel"] = round(tail.distance(turbine), 6)
    distances["10_shaft"] = round(tail.distance(parts["10_shaft"]), 6)
    inner_points = [(0, 0, z) for z in (125.1, 129, 133, 145, 155, 165)]
    hollow = all(not tail.isInside(Vector(*p)) for p in inner_points)
    closed_tip = bool(tail.isInside(Vector(0, 0, z_start + bt.NOZ["length"] - .3)))
    ok = bool(valid and mesh.is_watertight and mesh.is_winding_consistent and mesh.is_volume
              and not overlaps and all(c["contact"] for c in strut_contacts)
              and axial >= 1 and hollow and closed_tip)
    print("checks", ok, distances, strut_contacts, flush=True)
    if not ok:
        raise RuntimeError("Tail cone validation failed")

    astep = os.path.join(OUT, "00_assembly_microturbine_40N.step")
    astl = os.path.join(OUT, "00_assembly_microturbine_40N.stl")
    assy = cq.Assembly(name="microturbine_40N_v2")
    for n in names:
        assy.add(parts[n], name=n)
    temp_step = os.path.join(OUT, ".00_assembly_tail_tmp.step")
    assy.export(temp_step)
    os.replace(temp_step, astep)
    comp = cq.Compound.makeCompound([parts[n] for n in names])
    cq.exporters.export(cq.Workplane().add(comp), astl, tolerance=.06, angularTolerance=.2)
    nocover = fuel.write_no_cover(names)
    print("assemblies written", len(parts), flush=True)

    previous = report.get("overlaps", [])
    overlaps += [o for o in previous if N not in o[:2]]
    total = len(names)*(len(names)-1)//2
    report.update(overlaps=overlaps, assembly=[astep, astl],
        overlap_check=dict(total_pairs=total, boolean_pairs=len(checked),
            separated_by_bounding_boxes=total-full,
            unchanged_pairs_not_rechecked=full-len(checked), threshold_mm3=.01,
            scope="All bounding-box candidate pairs involving the tail cone and its integral struts; earlier validation found no overlaps among unchanged parts."))
    report["tail_cone"] = dict(ok=ok, material="Inconel 625", density_g_cm3=DENSITY,
        wall_normal_mm=WALL, base="open", tip="closed pointed", hollow=hollow,
        mount=dict(type="three integral radial struts welded to nozzle liner",
                   target="06c_nozzle_perforated_liner", count=len(angles),
                   thickness_mm=bt.NOZ["strut_t"], axial_chord_mm=2.0,
                   z_mm=[z0, z0+2.0], contacts=strut_contacts),
        turbine_axial_clearance_mm=round(axial, 4),
        shaft_axial_clearance_mm=round(tb[2]-shaft_b[5], 4),
        distances_mm=distances, overlap_checks=checked,
        stl=dict(watertight=bool(mesh.is_watertight),
                 winding_consistent=bool(mesh.is_winding_consistent),
                 is_volume=bool(mesh.is_volume), triangles=len(mesh.faces),
                 volume_mm3=round(float(mesh.volume), 4)),
        assembly_parts=len(parts), no_cover_assembly=nocover)
    with open(vp+".tmp", "w") as f:
        json.dump(report, f, indent=2, default=str)
    os.replace(vp+".tmp", vp)
    engine.write_mass_report(report["parts"])
    print(json.dumps(report["tail_cone"], indent=2), flush=True)
    print("done", flush=True)


if __name__ == "__main__":
    main()
