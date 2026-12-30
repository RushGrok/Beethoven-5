
import sys, math
sys.path.insert(0, '/workspace/turbine_cad/scripts')
from render_util import *
import cadquery as cq
from matplotlib.collections import LineCollection

OUT = '/workspace/turbine_cad/out_parts/'
REN = '/workspace/turbine_cad/renders/'

COL = {
    '01_compressor_impeller': (0.62, 0.70, 0.86),
    '02_diffuser_ring': (0.55, 0.72, 0.58),
    '03_combustor_flame_tube': (0.86, 0.62, 0.40),
    '04_casing_body': (0.70, 0.70, 0.73),
    '05_inlet_compressor_cover': (0.72, 0.66, 0.84),
    '06_exit_nozzle': (0.80, 0.52, 0.50),
    '07_ngv_ring_PLACEHOLDER': (0.90, 0.78, 0.40),
    '08_turbine_wheel_PLACEHOLDER': (0.90, 0.62, 0.45),
}

def clip_half(tris, axis=1, keep_negative=True):
    """Keep triangles whose centroid is on one side of the plane through the axis."""
    c = tris.mean(axis=1)
    m = c[:, axis] <= 0 if keep_negative else c[:, axis] >= 0
    return tris[m]

# ---------- impeller ----------
imp = read_stl(OUT + '01_compressor_impeller.stl')
fig = plt.figure(figsize=(15, 5.6), dpi=110)
views = [(-90, -90, 'Looking into the inlet (inducer)'), (-35, -55, 'Isometric, blade side'), (-12, -90, 'Side view')]
for i, (e, a, t) in enumerate(views):
    ax = fig.add_subplot(1, 3, i + 1, projection='3d')
    draw(ax, [(imp, COL['01_compressor_impeller'])], elev=e, azim=a, title=t)
fig.suptitle('Compressor impeller: Ø66 tip, 6 main blades + 6 splitters, 6 mm bore, 24 mm long', fontsize=13, fontweight='bold')
fig.tight_layout()
fig.savefig(REN + 'impeller_preview.png')
plt.close(fig)

# ---------- exploded assembly ----------
explode = {
    '05_inlet_compressor_cover': -95,
    '01_compressor_impeller': -48,
    '02_diffuser_ring': 0,
    '04_casing_body': 0,
    '03_combustor_flame_tube': 40,
    '07_ngv_ring_PLACEHOLDER': 75,
    '08_turbine_wheel_PLACEHOLDER': 95,
    '06_exit_nozzle': 125,
}
items = []
for n, dz in explode.items():
    t = read_stl(OUT + n + '.stl').copy()
    t[:, :, 2] += dz
    if n == '04_casing_body':
        t[:, :, 1] += 150.0   # lift casing sideways so the internals are visible
    # swap axes so engine axis is horizontal in view: plot (z, x, y)
    t = t[:, :, [2, 0, 1]]
    items.append((t, COL[n]))
fig = plt.figure(figsize=(16, 7), dpi=110)
ax = fig.add_subplot(111, projection='3d')
ax.set_proj_type('ortho')
draw(ax, items, elev=24, azim=-60)
ax.set_title('40 N micro gas turbine, exploded: inlet, impeller, diffuser, casing, combustor, NGV (placeholder), turbine (placeholder), nozzle', fontsize=12, fontweight='bold')
fig.tight_layout()
fig.savefig(REN + 'assembly_exploded.png')
plt.close(fig)

# ---------- cutaway assembly ----------
items = []
for n in COL:
    t = read_stl(OUT + n + '.stl')
    t = clip_half(t, axis=0, keep_negative=False)
    if len(t) == 0:
        continue
    t = t[:, :, [2, 0, 1]]
    items.append((t, COL[n]))
fig = plt.figure(figsize=(16, 7), dpi=110)
ax = fig.add_subplot(111, projection='3d')
ax.set_proj_type('ortho')
draw(ax, items, elev=38, azim=-90)
ax.set_title('40 N micro gas turbine, half cutaway (casing and internals cut on the axis plane)', fontsize=12, fontweight='bold')
fig.tight_layout()
fig.savefig(REN + 'assembly_cutaway.png')
plt.close(fig)

# ---------- 2D section ----------
parts = [
    ('01_compressor_impeller', '#2b5fa8', 'Compressor impeller'),
    ('02_diffuser_ring', '#2e8b57', 'Diffuser + straighteners'),
    ('03_combustor_flame_tube', '#d2691e', 'Combustor / flame tube'),
    ('04_casing_body', '#222222', 'Casing body'),
    ('05_inlet_compressor_cover', '#7b4fb3', 'Inlet / compressor cover'),
    ('06_exit_nozzle', '#c0392b', 'Exit nozzle + tail cone'),
    ('07_ngv_ring_PLACEHOLDER', '#b8860b', 'NGV ring (placeholder)'),
    ('08_turbine_wheel_PLACEHOLDER', '#d63384', 'Turbine wheel (placeholder)'),
]
fig, ax = plt.subplots(figsize=(18, 8), dpi=110)
for name, col, label in parts:
    shp = cq.importers.importStep(OUT + name + '.step').val()
    wp = cq.Workplane(cq.Plane(origin=(0, 0, 0), normal=(0, 1, 0))).add(shp)
    sec = wp.section(0).val()
    segs = []
    for e in sec.Edges():
        pts = [e.positionAt(t) for t in [i / 12 for i in range(13)]]
        for a, b in zip(pts[:-1], pts[1:]):
            segs.append([(a.z, a.x), (b.z, b.x)])
    ax.add_collection(LineCollection(segs, colors=col, linewidths=1.1, label=label))
ax.axhline(0, color='#999', lw=0.6, ls='-.')
ax.autoscale(); ax.set_aspect('equal')
ax.legend(loc='lower center', bbox_to_anchor=(0.5, -0.2), ncol=4, fontsize=9, frameon=False)
ax.grid(alpha=0.25)
ax.set_xlabel('Axial position Z (mm), inlet at left')
ax.set_ylabel('Radius (mm)')
ax.set_title('Section through the axis: single-stage micro gas turbine sized for 40 N static thrust', fontsize=13, fontweight='bold')
fig.tight_layout()
fig.savefig(REN + 'assembly_section.png')
plt.close(fig)
print('rendered')
