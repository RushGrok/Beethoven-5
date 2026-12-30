
import math, numpy as np, cadquery as cq
from cadquery import Vector, Edge, Wire
import sys
sys.path.insert(0, '/workspace/turbine_cad/scripts')
from proto_impeller import P, camber, curve_at_span, zf_disk, z_shr_exit, Zle, hub_ctrl, shr_ctrl, bez

def pt(z, r, th):
    return Vector(r*math.cos(th), r*math.sin(th), z)

def blade_sections(f_start, n_sec, n_span, root_sink=0.6, tip_extend=0.0, thick_scale=1.0):
    spans = np.linspace(0, 1, n_span)
    cams = [camber(u, 0.0) for u in spans]
    # chord stations: cosine spacing in f
    s = np.linspace(0, 1, n_sec)
    fvals = f_start + (1-f_start)*(0.5 - 0.5*np.cos(np.pi*s))
    wires = []
    for f in fvals:
        C = []; T = []
        for cam in cams:
            z = np.interp(f, cam['f'], cam['z']); r = np.interp(f, cam['f'], cam['r']); th = np.interp(f, cam['f'], cam['th'])
            C.append(np.array([r*math.cos(th), r*math.sin(th), z]))
        C = np.array(C)
        # tangents along chord by finite diff
        df = 1e-3
        for k, cam in enumerate(cams):
            f1, f2 = max(f-df, cam['f'][0]), min(f+df, cam['f'][-1])
            def P3(ff):
                z = np.interp(ff, cam['f'], cam['z']); r = np.interp(ff, cam['f'], cam['r']); th = np.interp(ff, cam['f'], cam['th'])
                return np.array([r*math.cos(th), r*math.sin(th), z])
            t = P3(f2)-P3(f1); T.append(t/np.linalg.norm(t))
        T = np.array(T)
        # span direction
        S = np.gradient(C, axis=0)
        S /= np.linalg.norm(S, axis=1)[:, None]
        N = np.cross(T, S); N /= np.linalg.norm(N, axis=1)[:, None]
        # thickness
        tn = (P['t_root'] + (P['t_tip']-P['t_root'])*spans)*thick_scale
        # LE/TE rounding: ellipse factor
        x = (f - f_start)/(1-f_start)
        # end rounding over 4% chord
        def ef(x, e=0.06):
            a = np.clip(x/e, 0, 1); b = np.clip((1-x)/e, 0, 1)
            return np.sqrt(max(1-(1-a)**2, 0.02))*np.sqrt(max(1-(1-b)**2, 0.02))
        fac = ef(x)
        # sink root
        C2 = C.copy()
        C2[0] = C[0] - S[0]*root_sink
        C2[-1] = C[-1] + S[-1]*tip_extend
        left = [C2[k] + N[k]*tn[k]*fac/2 for k in range(n_span)]
        right = [C2[k] - N[k]*tn[k]*fac/2 for k in range(n_span)]
        # closed polygon: left root->tip, tip cap, right tip->root, root cap
        pts = left + right[::-1]
        vs = [Vector(*p) for p in pts]
        edges = [Edge.makeLine(vs[i], vs[(i+1) % len(vs)]) for i in range(len(vs))]
        wires.append(Wire.assembleEdges(edges))
    return wires

if __name__ == '__main__':
    import time
    t0 = time.time()
    w = blade_sections(0.0, 21, 5)
    solid = cq.Solid.makeLoft(w, ruled=True)
    print('loft', solid.isValid(), solid.Volume(), time.time()-t0)
    cq.exporters.export(cq.Workplane().add(solid), '/workspace/turbine_cad/renders/proto_blade.stl')

from OCP.ShapeAnalysis import ShapeAnalysis_FreeBounds
from OCP.TopExp import TopExp_Explorer
from OCP.TopAbs import TopAbs_WIRE
from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeFace, BRepBuilderAPI_Sewing
from OCP.TopoDS import TopoDS
from OCP.BRepFill import BRepFill_Filling
from OCP.GeomAbs import GeomAbs_Shape

def close_solid(s):
    fb = ShapeAnalysis_FreeBounds(s.wrapped, 1e-6, False, False)
    ws=[]
    ex = TopExp_Explorer(fb.GetClosedWires(), TopAbs_WIRE)
    while ex.More(): ws.append(cq.Wire(TopoDS.Wire_s(ex.Current()))); ex.Next()
    sew = BRepBuilderAPI_Sewing(1e-6)
    for f in s.Faces(): sew.Add(f.wrapped)
    for ww in ws:
        mf = BRepBuilderAPI_MakeFace(ww.wrapped, True)
        if mf.IsDone():
            sew.Add(mf.Face())
        else:
            fill = BRepFill_Filling()
            for e in ww.Edges(): fill.Add(e.wrapped, GeomAbs_Shape.GeomAbs_C0)
            fill.Build()
            sew.Add(fill.Face())
    sew.Perform()
    sewn = cq.Shape.cast(sew.SewedShape())
    shells = sewn.Shells()
    sol = cq.Solid.makeSolid(shells[0])
    return sol, [sh.wrapped.Closed() for sh in shells]
