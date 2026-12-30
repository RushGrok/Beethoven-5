
import sys, math, numpy as np, cadquery as cq
sys.path.insert(0, '/workspace/turbine_cad/scripts')
import proto_blade as pb
from proto_impeller import P, bez, hub_ctrl, shr_ctrl, zf_disk, Zle
from proto_blade import close_solid

def hub_solid():
    # profile in (r, z) plane of workplane XZ: revolve around Z
    ts = np.linspace(0, 1, 60)
    hc = bez(hub_ctrl, ts)  # z, r ; t=0 exit
    rb = P['bore_d']/2
    pts = [(rb, 0.0), (33.0, 0.0)]
    # back disk outer edge up to zf_disk, slight chamfer optional
    pts += [(33.0, zf_disk)]
    # hub curve from exit to LE
    pts += [(float(r), float(z)) for z, r in hc]
    # nose: from LE hub down to bore
    pts += [(rb, Zle)]
    dd=[pts[0]]
    for p in pts[1:]:
        if math.hypot(p[0]-dd[-1][0], p[1]-dd[-1][1])>1e-6: dd.append(p)
    pts=dd
    wp = cq.Workplane("XZ").polyline(pts).close()
    return wp.revolve(360, (0, 0), (0, 1)).val()

def make_blade(f_start):
    w = pb.blade_sections(f_start, 21, 5)
    s = cq.Solid.makeLoft(w, ruled=True)
    sol, _ = close_solid(s)
    return sol

def impeller():
    body = hub_solid()
    main = make_blade(0.0)
    spl = make_blade(P['split_start'])
    pitch = 360.0 / P['n_main']
    for k in range(P['n_main']):
        body = body.fuse(main.rotate((0,0,0), (0,0,1), k*pitch))
        body = body.fuse(spl.rotate((0,0,0), (0,0,1), k*pitch + pitch/2))
    body = body.clean()
    sols = body.Solids()
    return body, sols

if __name__ == '__main__':
    import time; t0=time.time()
    h = hub_solid(); print('hub valid', h.isValid(), h.Volume())
    body, sols = impeller()
    print('solids', len(sols), [s.isValid() for s in sols], 'vol', sum(s.Volume() for s in sols), time.time()-t0)
    cq.exporters.export(cq.Workplane().add(body), '/workspace/turbine_cad/renders/proto_imp.stl', tolerance=0.05, angularTolerance=0.2)
    from render_util import *
    tris = read_stl('/workspace/turbine_cad/renders/proto_imp.stl')
    fig = plt.figure(figsize=(15,5.5))
    for i,(e,a) in enumerate([(90,-90),(30,-60),(0,-90)]):
        ax = fig.add_subplot(1,3,i+1, projection='3d')
        draw(ax, [(tris,(0.72,0.74,0.8))], elev=e, azim=a)
    fig.savefig('/workspace/turbine_cad/renders/proto_imp.png', dpi=90)
