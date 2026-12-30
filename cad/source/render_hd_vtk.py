#!/usr/bin/env python3
"""High-resolution offscreen VTK renders from fine CAD tessellation.
Run with xvfb-run -a.
"""
import os, sys, json, math, time
import numpy as np
import vtk
from vtk.util.numpy_support import vtk_to_numpy, numpy_to_vtk
from PIL import Image

ROOT="/workspace/turbine_cad"
REN=os.path.join(ROOT,"renders")
MESH=os.path.join(REN,"cutaway_meshes")
V=json.load(open(os.path.join(ROOT,"out_parts","validation.json")))

src=open(os.path.join(ROOT,"scripts","render_cutaway_blender.py")).read()
env={}
exec(src[src.index("COLORS = {"):src.index("def linear")],env)
color=env["color"]

def rgb(h):
    return tuple(int(h[i:i+2],16)/255 for i in (1,3,5))

def transform(p):
    p=np.asarray(p,dtype=float)
    return np.stack((p[...,2],p[...,0],p[...,1]),axis=-1)

def unit(v):
    v=np.asarray(v,float)
    return v/np.linalg.norm(v)

class Scene:
    def __init__(self,names,direction,width=3200,height=2200,full=(),shifts=None,margin=1.08):
        self.ren=vtk.vtkRenderer()
        self.ren.SetBackground(1,1,1)
        self.ren.SetBackgroundAlpha(1)
        self.ren.UseFXAAOff()
        self.win=vtk.vtkRenderWindow()
        self.win.SetOffScreenRendering(1)
        self.win.SetMultiSamples(0)
        self.win.SetSize(width*2,height*2)
        self.win.AddRenderer(self.ren)
        self.objects={}
        self.bounds_pts=[]
        shifts=shifts or {}

        for n in names:
            path=os.path.join(MESH,n+("_full.stl" if n in full else ".stl"))
            if not os.path.exists(path):
                continue # completely removed by the half-section
            reader=vtk.vtkSTLReader()
            reader.SetFileName(path)
            reader.Update()
            poly=reader.GetOutput()
            pts=vtk_to_numpy(poly.GetPoints().GetData())
            newpts=transform(pts)+np.array(shifts.get(n,(0,0,0)),float)
            poly.GetPoints().SetData(numpy_to_vtk(np.ascontiguousarray(newpts),deep=True))
            clean=vtk.vtkCleanPolyData()
            clean.SetInputData(poly)
            clean.SetTolerance(0)
            normals=vtk.vtkPolyDataNormals()
            normals.SetInputConnection(clean.GetOutputPort())
            normals.SetFeatureAngle(35)
            normals.SplittingOn()
            normals.ConsistencyOn()
            normals.AutoOrientNormalsOn()
            normals.Update()
            data=normals.GetOutput()
            mapper=vtk.vtkPolyDataMapper()
            mapper.SetInputData(data)
            actor=vtk.vtkActor()
            actor.SetMapper(mapper)
            prop=actor.GetProperty()
            prop.SetColor(*rgb(color(n)))
            prop.SetInterpolationToPhong()
            prop.SetAmbient(0.40)
            prop.SetDiffuse(0.70)
            prop.SetSpecular(0.24)
            prop.SetSpecularPower(35)
            prop.BackfaceCullingOff()
            self.ren.AddActor(actor)
            self.objects[n]=actor
            self.bounds_pts.append(newpts)

        d=unit(direction)
        forward=-d
        right=unit(np.cross(forward,[0,0,1]))
        up=unit(np.cross(right,forward))
        self.forward,self.right,self.up=forward,right,up

        lo=np.array([np.inf,np.inf]); hi=-lo
        for pts in self.bounds_pts:
            xy=np.c_[pts@right,pts@up]
            lo=np.minimum(lo,xy.min(axis=0))
            hi=np.maximum(hi,xy.max(axis=0))
        center=(lo+hi)/2
        focal=center[0]*right+center[1]*up
        cam=self.ren.GetActiveCamera()
        cam.SetFocalPoint(*focal)
        cam.SetPosition(*(focal+d*700))
        cam.SetViewUp(*up)
        cam.ParallelProjectionOn()
        aspect=width/height
        halfheight=max((hi[1]-lo[1])/2,(hi[0]-lo[0])/(2*aspect))*margin
        cam.SetParallelScale(halfheight)
        self.ren.ResetCameraClippingRange()
        self.cam=cam
        self.focal=focal

        self.ren.RemoveAllLights()
        self.ren.AutomaticLightCreationOff()
        for vec,intensity in [
            (-0.55*right+0.85*up+0.85*d,0.85),
            (0.8*right+0.15*up+0.65*d,0.62),
            (-0.1*right-0.8*up+0.5*d,0.22),
        ]:
            light=vtk.vtkLight()
            light.SetLightTypeToSceneLight()
            light.SetPosition(*(focal+unit(vec)*500))
            light.SetFocalPoint(*focal)
            light.SetIntensity(intensity)
            light.SetPositional(False)
            self.ren.AddLight(light)

        try:
            basic=vtk.vtkRenderStepsPass()
            ssao=vtk.vtkSSAOPass()
            ssao.SetDelegatePass(basic)
            ssao.SetRadius(5.0)
            ssao.SetBias(0.5)
            ssao.SetKernelSize(64)
            ssao.SetBlur(True)
            cam_pass=vtk.vtkCameraPass()
            cam_pass.SetDelegatePass(ssao)
            self.ren.SetPass(cam_pass)
            self.passes=(basic,ssao,cam_pass)
        except Exception as e:
            print("SSAO unavailable",e)

        self.width,self.height=width,height

    def project(self,p):
        delta=np.asarray(p)-self.focal
        hh=self.cam.GetParallelScale()
        hw=hh*self.width/self.height
        return [float(.5+(delta@self.right)/(2*hw)),float(.5-(delta@self.up)/(2*hh))]

    def save(self,key):
        t=time.time()
        self.win.Render()
        grab=vtk.vtkWindowToImageFilter()
        grab.SetInput(self.win)
        grab.SetInputBufferTypeToRGBA()
        grab.ReadFrontBufferOff()
        grab.Update()
        img=grab.GetOutput()
        w,h,_=img.GetDimensions()
        arr=vtk_to_numpy(img.GetPointData().GetScalars()).reshape(h,w,-1)
        arr=np.flipud(arr)
        Image.fromarray(arr[:,:,:3]).save(os.path.join(MESH,key+"_raw.png"),compress_level=1)
        print(f"RENDERED {key}: {w}x{h}, {time.time()-t:.1f}s",flush=True)

    def close(self):
        self.win.Finalize()

mode=sys.argv[1] if len(sys.argv)>1 else "all"

if mode in ("all","full"):
    sc=Scene(list(V["parts"]),(-.22,-1,.34),3200,2100,margin=1.04)
    anchors={
      "inlet":("05_inlet_compressor_cover",(0,34,-27)),
      "impeller":("01_compressor_impeller",(0,22,-8)),
      "diffuser":("02b_diffuser_ring_A_66mm",(0,42,-2)),
      "backplate":("02a_diffuser_common_backplate",(0,-43,7)),
      "straighteners":("02a_diffuser_common_backplate",(0,52,16)),
      "combustor":("03_combustor_liner",(0,46.55,82)),
      "manifold":("03r_fuel_manifold_ring",(10,-34.05,14)),
      "glow":("13_glow_plug_boss",(0,61,38.5)),
      "tunnel":("09_bearing_tunnel",(0,-12.3,78)),
      "shaft":("10_shaft",(-4,0,57)),
      "bearing_front":("11b_bearing_rear_608",(0,-7.5,96.5)),
      "ngv":("07_ngv_ring",(0,29,106.5)),
      "turbine":("08_turbine_wheel",(0,-28,116.5)),
      "nozzle_liner":("06c_nozzle_perforated_liner",(0,30.4,144)),
      "nozzle":("06_exit_nozzle",(0,-29.75,151)),
      "tailcone":("06b_tail_cone",(0,-5,140)),
      "casing":("04_casing_body",(0,-54.6,73)),
    }

    # Build one locator across the visible scene for visibility checks.
    trees={}
    for n,a in sc.objects.items():
        tree=vtk.vtkStaticCellLocator()
        tree.SetDataSet(a.GetMapper().GetInput())
        tree.BuildLocator()
        trees[n]=tree

    def visible(n,p):
        start=p-sc.forward*700
        end=p+sc.forward*0.2
        # Check the target is not behind another component.
        for other,tree in trees.items():
            t=vtk.mutable(0.0)
            x=[0.,0.,0.]; pc=[0.,0.,0.]
            sub=vtk.mutable(0)
            cell=tree.IntersectWithLine(start,end,0.001,t,x,pc,sub)
            if cell:
                hit=np.array(x)
                if np.linalg.norm(hit-p)>0.25:
                    return False
        return True

    projected={}
    for key,(n,pt) in anchors.items():
        p=transform(pt).astype(float)
        if key in ("inlet","impeller","diffuser","straighteners","ngv","turbine"):
            data=sc.objects[n].GetMapper().GetInput()
            pts=vtk_to_numpy(data.GetPoints().GetData())
            # Use centroids of triangles to avoid thin-edge artifacts.
            cells=data.GetPolys()
            ids=vtk_to_numpy(cells.GetConnectivityArray()).reshape(-1,3)
            centers=pts[ids].mean(axis=1)
            order=np.argsort(np.sum((centers-p)**2,axis=1))
            for idx in order[:400]:
                c=centers[idx].astype(float)
                if visible(n,c):
                    p=c
                    break
        projected[key]=dict(uv=sc.project(p),part=n,color=color(n))

    candidates=[]
    desired=transform((20,30,43))
    for n,a in sc.objects.items():
        if "vaporizer" not in n: continue
        data=a.GetMapper().GetInput()
        pts=vtk_to_numpy(data.GetPoints().GetData())
        ids=vtk_to_numpy(data.GetPolys().GetConnectivityArray()).reshape(-1,3)
        centers=pts[ids[::20]].mean(axis=1)
        for c in centers:
            candidates.append((np.linalg.norm(c-desired),n,c.astype(float)))
    candidates.sort(key=lambda q:q[0])
    # Limit repeated locator calls by testing spatially distributed candidates.
    for _,n,c in candidates[:500:5]:
        if visible(n,c):
            projected["vaporizers"]=dict(uv=sc.project(c),part=n,color=color(n))
            break
    if "vaporizers" not in projected:
        raise RuntimeError("No visible vaporizer anchor")
    json.dump(projected,open(os.path.join(REN,"cutaway_anchors.json"),"w"),indent=2)
    sc.save("full");sc.close()

views=[
 ("nozzle","nozzle",["06_exit_nozzle","06b_tail_cone","06c_nozzle_perforated_liner"],(-.38,-.85,.62),{}),
 ("nozzle","nozzle_outer",["06_exit_nozzle"],(.65,-.8,.65),dict(full=["06_exit_nozzle"])),
 ("nozzle","liner",["06c_nozzle_perforated_liner"],(-.85,-.8,.55),dict(full=["06c_nozzle_perforated_liner"])),
 ("turbine","turbine_ngv",["07_ngv_ring"],(-1,-.65,.48),dict(width=3200,height=3000,full=["07_ngv_ring"])),
 ("turbine","turbine_rotor",["08_turbine_wheel"],(1,-.65,.48),dict(width=3200,height=3000,full=["08_turbine_wheel"])),
 ("compressor","compressor",["01_compressor_impeller","05_inlet_compressor_cover","02a_diffuser_common_backplate","02b_diffuser_ring_A_66mm","16_starter_mount"],(-.85,-.8,.48),dict(width=3200,height=3000)),
 ("compressor","diffuser",["02b_diffuser_ring_A_66mm","02a_diffuser_common_backplate"],(-1,-.55,.45),dict(width=3200,height=3000,shifts={"02b_diffuser_ring_A_66mm":(-12,0,0)})),
 ("combustor","combustor",[n for n in V["parts"] if n.startswith("03")]+["09_bearing_tunnel","10_shaft","11a_bearing_front_608","11b_bearing_rear_608","12_bearing_spacer","13_glow_plug_boss","14_fuel_inlet_fitting"],(-.25,-1,.4),dict(width=3200,height=2400)),
]
for group,key,names,direction,kw in views:
    if mode in ("all",group,key):
        sc=Scene(names,direction,**kw)
        sc.save(key)
        sc.close()
