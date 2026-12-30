import sys
sys.path.insert(0, '/workspace/turbine_cad/scripts')
from render_util import *
OUT='/workspace/turbine_cad/out_parts/'
REN='/workspace/turbine_cad/renders/'

def clip_half(tris, axis=1):
    c = tris.mean(axis=1)
    return tris[c[:, axis] <= 0]

tw = read_stl(OUT+'08_turbine_wheel.stl')
fig = plt.figure(figsize=(15,5.4), dpi=110)
for i,(e,a,t) in enumerate([(90,-90,'Looking along the axis'),(25,-60,'Isometric'),(0,-90,'Side view')]):
    ax=fig.add_subplot(1,3,i+1,projection='3d')
    draw(ax,[(tw,(0.78,0.62,0.42))],elev=e,azim=a,title=t)
fig.suptitle('Turbine wheel: 27 twisted blades, tip dia 66 mm, 6 mm bore, Inconel 713C blisk', fontsize=13, fontweight='bold')
fig.tight_layout(); fig.savefig(REN+'turbine_wheel_views.png'); plt.close(fig)

ng = read_stl(OUT+'07_ngv_ring.stl')
fig = plt.figure(figsize=(15,5.4), dpi=110)
for i,(e,a,t) in enumerate([(90,-90,'Looking along the axis'),(25,-60,'Isometric'),(0,-90,'Side view')]):
    ax=fig.add_subplot(1,3,i+1,projection='3d')
    draw(ax,[(ng,(0.85,0.72,0.35))],elev=e,azim=a,title=t)
fig.suptitle('NGV ring: 25 cambered vanes, 26.2 mm centre bore, Inconel 713C', fontsize=13, fontweight='bold')
fig.tight_layout(); fig.savefig(REN+'ngv_ring_views.png'); plt.close(fig)

import glob, os
cols = {
 '01':(0.62,0.70,0.86),'02':(0.55,0.72,0.58),'03':(0.86,0.62,0.40),'04':(0.70,0.70,0.73),
 '05':(0.72,0.66,0.84),'06':(0.80,0.52,0.50),'07':(0.90,0.78,0.40),'08':(0.90,0.62,0.45),
 '09':(0.45,0.55,0.65),'10':(0.30,0.30,0.32),'11':(0.55,0.55,0.58),'12':(0.60,0.50,0.40),
 '13':(0.85,0.35,0.30),'14':(0.30,0.55,0.80),'15':(0.35,0.70,0.45),'16':(0.50,0.40,0.70),
}
names = sorted(os.path.basename(p)[:-4] for p in glob.glob(OUT+'*.stl'))
skip = {'00_assembly_microturbine_40N','02_diffuser_ring','03_combustor_flame_tube','03a_combustor_liner_only'}
items=[]
for n in names:
    if n in skip: continue
    tris = read_stl(OUT+n+'.stl')
    items.append((n, tris, cols[n[:2]]))
print('parts drawn', len(items))

fig = plt.figure(figsize=(16,7), dpi=110)
ax=fig.add_subplot(1,1,1,projection='3d')
draw(ax,[(clip_half(t), c) for n,t,c in items], elev=0, azim=90, title='Assembly section (half cut on the Y=0 plane), inlet at left, nozzle at right')
fig.tight_layout(); fig.savefig(REN+'assembly_v2_section.png'); plt.close(fig)

fig = plt.figure(figsize=(16,7), dpi=110)
ax=fig.add_subplot(1,1,1,projection='3d')
draw(ax,[(t, c) for n,t,c in items], elev=18, azim=-70, title='Assembled engine, external view')
fig.tight_layout(); fig.savefig(REN+'assembly_v2_external.png'); plt.close(fig)

# exploded along axis
fig = plt.figure(figsize=(18,6.5), dpi=110)
ax=fig.add_subplot(1,1,1,projection='3d')
ex=[]
for n,t,c in items:
    zc = t[:,:,2].mean()
    dz = (zc-60)*0.55
    tt=t.copy(); tt[:,:,2]+=dz
    ex.append((tt,c))
draw(ax, ex, elev=15, azim=-65, title='Exploded assembly (axial spread)')
fig.tight_layout(); fig.savefig(REN+'assembly_v2_exploded.png'); plt.close(fig)
print('rendered')
