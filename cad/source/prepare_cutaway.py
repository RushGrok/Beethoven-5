#!/usr/bin/env python3
"""Create capped cutaway meshes for rendering only; CAD deliverables are unchanged."""
import os, json, sys, time
from multiprocessing import Pool
import cadquery as cq
from cadquery import Vector

ROOT = "/workspace/turbine_cad"
OUT = os.path.join(ROOT, "out_parts")
DST = os.path.join(ROOT, "renders", "cutaway_meshes")

def cut_one(name):
    t = time.time()
    shape = cq.importers.importStep(os.path.join(OUT, name + ".step")).val()
    if name != "10_shaft":
        # Remove engine x < 0 (the half facing the camera).
        cutter = cq.Solid.makeBox(200, 400, 400, Vector(-200, -200, -100))
        shape = shape.cut(cutter)
    path = os.path.join(DST, name + ".stl")
    cq.exporters.export(cq.Workplane().add(shape), path, tolerance=0.012, angularTolerance=0.06)
    print(f"{name}: {time.time()-t:.1f}s", flush=True)
    return name

def full_one(name):
    shape = cq.importers.importStep(os.path.join(OUT, name + ".step")).val()
    cq.exporters.export(cq.Workplane().add(shape), os.path.join(DST, name + "_full.stl"),
                        tolerance=0.012, angularTolerance=0.06)
    print(name + " full done", flush=True)

if __name__ == "__main__":
    os.makedirs(DST, exist_ok=True)
    v = json.load(open(os.path.join(OUT, "validation.json")))
    names = sys.argv[1:] or list(v["parts"])
    with Pool(4) as pool:
        list(pool.imap_unordered(cut_one, names))
    with Pool(4) as pool:
        list(pool.imap_unordered(full_one, ["01_compressor_impeller", "07_ngv_ring", "08_turbine_wheel",
                                           "06c_nozzle_perforated_liner", "06_exit_nozzle"]))
    import shutil
    shutil.copyfile(os.path.join(DST, "06c_nozzle_perforated_liner_full.stl"),
                    os.path.join(DST, "liner_full.stl"))
