
import sys
import cadquery as cq
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection

OUT = '/workspace/turbine_cad/out_parts/'
parts = [
    ('01_compressor_impeller', 'tab:blue'),
    ('02_diffuser_ring', 'tab:green'),
    ('03_combustor_flame_tube', 'tab:orange'),
    ('04_casing_body', 'k'),
    ('05_inlet_compressor_cover', 'tab:purple'),
    ('06_exit_nozzle', 'tab:red'),
    ('07_ngv_ring_PLACEHOLDER', 'tab:brown'),
    ('08_turbine_wheel_PLACEHOLDER', 'tab:pink'),
]
fig, ax = plt.subplots(figsize=(18, 8))
for name, col in parts:
    shp = cq.importers.importStep(OUT + name + '.step').val()
    sec = cq.Workplane('XY').add(shp).section(0)  # plane? 
    # section() cuts with the workplane plane. Use XZ plane: normal Y
    wp = cq.Workplane(cq.Plane(origin=(0, 0, 0), normal=(0, 1, 0))).add(shp)
    try:
        sec = wp.section(0)
    except Exception as e:
        print(name, 'section failed', e); continue
    segs = []
    for e in sec.val().Edges():
        pts = [e.positionAt(t) for t in [i / 12 for i in range(13)]]
        for a, b in zip(pts[:-1], pts[1:]):
            segs.append([(a.z, a.x), (b.z, b.x)])
    ax.add_collection(LineCollection(segs, colors=col, linewidths=0.8, label=name))
    print(name, 'edges', len(sec.val().Edges()))
ax.autoscale(); ax.set_aspect('equal')
ax.legend(loc='upper right', fontsize=8)
ax.grid(alpha=0.3)
ax.set_xlabel('Z (mm)'); ax.set_ylabel('X (mm)')
fig.savefig('/workspace/turbine_cad/renders/section_check.png', dpi=110)
ax.set_xlim(-35, 10); ax.set_ylim(0, 65); fig.savefig('/workspace/turbine_cad/renders/section_front.png', dpi=110)
ax.set_xlim(95, 180); ax.set_ylim(0, 65); fig.savefig('/workspace/turbine_cad/renders/section_rear.png', dpi=110)

