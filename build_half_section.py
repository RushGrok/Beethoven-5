"""
Beethoven 5 - 50% longitudinal cutaway.
Rebuilds every part from params.py via build_cad.get_parts_spec().

Usage:
    pyvenv/bin/python build_half_section.py

Cuts all static parts with the Y = 0 plane through the engine axis.
By default the rotating assembly (shaft, both wheels, both nuts, spacer)
and both bearings remain whole. Set cutaway_keep_rotor_whole=False in
params.py to cut every part.
"""
import itertools
import json
import os
import warnings

import cadquery as cq
import trimesh
import matplotlib
matplotlib.use("Agg")
from matplotlib.colors import to_rgb

import build_cad as base
from params import PARAMS as P

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
STEP_PATH = os.path.join(BASE_DIR, "step", "beethoven5_half_section.step")
STL_PATH = os.path.join(BASE_DIR, "stl", "beethoven5_half_section.stl")
PNG_PATH = os.path.join(BASE_DIR, "beethoven5_half_section_render.png")

ROTOR_AND_BEARINGS = {
    "03_purchased_compressor_wheel",
    "05_compressor_nut",
    "06_main_shaft",
    "08_purchased_front_bearing",
    "09_purchased_rear_bearing",
    "11_bearing_spacer_sleeve",
    "21_purchased_turbine_wheel",
    "22_turbine_nut",
}

# Colors by material family. Turbine alloy is not stated by the seller.
MATERIALS = {
    "aluminum": ("Aluminum (6061 / 7075 / billet)", "#4f8fc6"),
    "steel": ("Alloy steel (4340 / 4140 / other)", "#59636f"),
    "stainless": ("Stainless steel (321 / 316)", "#b8c0c8"),
    "inc625": ("Inconel 625", "#e8893c"),
    "inc718": ("Inconel 718", "#a3478f"),
    "cast": ("Cast NGV and turbine (alloy unconfirmed)", "#c8403a"),
    "bearing": ("Hybrid ceramic bearings", "#f2c230"),
    "hardware": ("Glow plug and fuel fitting", "#3fae8a"),
}

PART_MATERIAL = {
    "01": "aluminum", "02": "aluminum", "03": "aluminum", "04": "aluminum",
    "05": "steel", "06": "steel", "07": "steel", "10": "steel", "11": "steel",
    "08": "bearing", "09": "bearing",
    "12": "inc625", "13": "inc625", "14": "inc625", "16": "inc625", "24": "inc625",
    "15": "stainless", "19": "stainless", "23": "stainless",
    "17": "hardware", "18": "hardware",
    "20": "cast", "21": "cast",
    "22": "inc718",
}


def as_shape(wp):
    vals = wp.vals() if isinstance(wp, cq.Workplane) else [wp]
    return vals[0] if len(vals) == 1 else cq.Compound.makeCompound(vals)


def overlaps(a, b):
    return not (
        a.xmax < b.xmin or b.xmax < a.xmin or
        a.ymax < b.ymin or b.ymax < a.ymin or
        a.zmax < b.zmin or b.zmax < a.zmin
    )


def check_interferences(original):
    found = []
    for (n1, s1), (n2, s2) in itertools.combinations(original.items(), 2):
        if not overlaps(s1.BoundingBox(), s2.BoundingBox()):
            continue
        try:
            v = s1.intersect(s2).Volume()
        except Exception as exc:
            print(f"Intersection check failed: {n1} / {n2}: {exc}")
            continue
        if v > 0.05:
            found.append({"a": n1, "b": n2, "overlap_mm3": round(v, 2)})
            print(f"OVERLAP {n1} <-> {n2}: {v:.2f} mm^3", flush=True)
    with open(os.path.join(BASE_DIR, "half_section_interferences.json"), "w") as f:
        json.dump(found, f, indent=2)
    return found


def build():
    original = {}
    for name, fn, _purch, _mat, _rgb in base.get_parts_spec():
        print(f"Building {name}", flush=True)
        original[name] = as_shape(fn())

    bbs = [s.BoundingBox() for s in original.values()]
    m = P.cutaway_margin
    xmin = min(b.xmin for b in bbs) - m
    xmax = max(b.xmax for b in bbs) + m
    ymin = min(b.ymin for b in bbs) - m
    ymax = max(b.ymax for b in bbs) + m
    zmin = min(b.zmin for b in bbs) - m
    zmax = max(b.zmax for b in bbs) + m
    if P.cutaway_keep_positive_y:
        cut_y0, cut_y1 = ymin, 0.0
    else:
        cut_y0, cut_y1 = 0.0, ymax
    half_space = cq.Solid.makeBox(
        xmax - xmin, cut_y1 - cut_y0, zmax - zmin,
        pnt=cq.Vector(xmin, cut_y0, zmin),
    )

    assy = cq.Assembly(name="Beethoven5_HalfSection")
    kept = {}
    for name, shape in original.items():
        whole = P.cutaway_keep_rotor_whole and name in ROTOR_AND_BEARINGS
        result = shape if whole else shape.cut(half_space)
        solids = result.Solids()
        if not solids:
            print(f"Removed entirely: {name}")
            continue
        result = solids[0] if len(solids) == 1 else cq.Compound.makeCompound(solids)
        if not result.isValid():
            raise RuntimeError(f"Invalid cut geometry: {name}")
        kept[name] = result
        rgb = to_rgb(MATERIALS[PART_MATERIAL[name[:2]]][1])
        assy.add(result, name=name, color=cq.Color(*rgb, 1.0))
        print(f"{name}: {'whole' if whole else 'cut'}, {len(solids)} solid(s), "
              f"volume {shape.Volume():.1f} -> {result.Volume():.1f}", flush=True)

    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        assy.save(STEP_PATH, exportType="STEP")
    compound = cq.Compound.makeCompound(list(kept.values()))
    cq.exporters.export(compound, STL_PATH, tolerance=0.05, angularTolerance=0.15)
    return original, kept


CACHE = "/tmp/beethoven5_half_section_cache"


def main():
    import pickle
    import sys
    if len(sys.argv) > 1 and sys.argv[1] == "--render-only":
        with open(CACHE, "rb") as f:
            render(pickle.load(f))
        return
    original, kept = build()
    with open(CACHE, "wb") as f:
        pickle.dump(kept, f)
    check_interferences(original)
    render(kept)


def render(kept):
    from render_half_section import render_half_section
    render_half_section(kept)


if __name__ == "__main__":
    main()
