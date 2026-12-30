import bpy, bmesh, os, json, math, sys, time
from mathutils import Vector, Matrix
from bpy_extras.object_utils import world_to_camera_view

ROOT = "/workspace/turbine_cad"
MESH = os.path.join(ROOT, "renders", "cutaway_meshes")
REN = os.path.join(ROOT, "renders")
V = json.load(open(os.path.join(ROOT, "out_parts", "validation.json")))

COLORS = {
 "01_compressor_impeller": "#2674C8",
 "02a_diffuser_common_backplate": "#16866B",
 "02b_diffuser_ring_A_66mm": "#83B83E",
 "02c_impeller_seat_spacer_A": "#B5A16A",
 "03_combustor_liner": "#E58A32",
 "03r_fuel_manifold_ring": "#D83B78",
 "04_casing_body": "#A8B0BA",
 "05_inlet_compressor_cover": "#7564B8",
 "06_exit_nozzle": "#B94B42",
 "06b_tail_cone": "#E0BC43",
 "06c_nozzle_perforated_liner": "#16A6B6",
 "07_ngv_ring": "#E5C52C",
 "08_turbine_wheel": "#D94C43",
 "09_bearing_tunnel": "#527C91",
 "10_shaft": "#343D4A",
 "11a_bearing_front_608": "#A33CC2",
 "11b_bearing_rear_608": "#A33CC2",
 "12_bearing_spacer": "#C7A0D5",
 "13_glow_plug_boss": "#E32636",
 "14_fuel_inlet_fitting": "#2877CC",
 "15_egt_sensor_boss": "#32A36A",
 "16_starter_mount": "#4B4190",
}
def color(n):
    if n.endswith("_full"): n=n[:-5]
    if n in COLORS: return COLORS[n]
    if "vaporizer" in n: return "#F2C230"
    if "needle" in n: return "#F06E9E"
    if n == "liner_full": return COLORS["06c_nozzle_perforated_liner"]
    return "#888888"

def linear(c):
    return c/12.92 if c <= 0.04045 else ((c+0.055)/1.055)**2.4

def rgb(h):
    return tuple(linear(int(h[i:i+2],16)/255) for i in (1,3,5))

M = Matrix(((0,0,1,0),(1,0,0,0),(0,1,0,0),(0,0,0,1)))

def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene
    sc.render.engine='CYCLES'
    sc.cycles.device='CPU'
    sc.cycles.samples=24
    sc.cycles.use_adaptive_sampling=True
    sc.cycles.adaptive_threshold=0.025
    sc.cycles.max_bounces=6
    sc.render.threads_mode='AUTO'
    sc.cycles.use_denoising=False
    sc.render.film_transparent=True
    sc.render.image_settings.file_format='PNG'
    sc.render.image_settings.color_mode='RGBA'
    sc.view_settings.view_transform='Standard'
    sc.view_settings.look='None'
    sc.view_settings.exposure=-0.35
    sc.view_settings.gamma=1
    world=bpy.data.worlds.new("WhiteWorld")
    sc.world=world
    world.use_nodes=True
    world.node_tree.nodes["Background"].inputs[0].default_value=(1,1,1,1)
    world.node_tree.nodes["Background"].inputs[1].default_value=0.65
    return sc

def add(name, path=None):
    path=path or os.path.join(MESH,name+".stl")
    if not os.path.exists(path):
        print("Omitted by cutaway:",name)
        return None
    bpy.ops.wm.stl_import(filepath=path)
    ob=bpy.context.selected_objects[0]
    ob.name=name
    ob.data.transform(M)
    bm=bmesh.new()
    bm.from_mesh(ob.data)
    bmesh.ops.remove_doubles(bm,verts=bm.verts,dist=0.0001)
    bm.to_mesh(ob.data)
    bm.free()
    ob.data.update()
    mat=bpy.data.materials.new(name)
    mat.use_nodes=True
    bs=mat.node_tree.nodes.get("Principled BSDF")
    bs.inputs["Base Color"].default_value=(*rgb(color(name)),1)
    bs.inputs["Metallic"].default_value=0.12
    bs.inputs["Roughness"].default_value=0.43
    ob.data.materials.append(mat)
    # Smooth curved surfaces while retaining sharp cut edges.
    try:
        for p in ob.data.polygons: p.use_smooth=True
        ob.data.set_sharp_from_angle(angle=math.radians(35))
    except Exception as e:
        print("smooth",e)
    return ob

def look(ob, target):
    ob.rotation_euler=(Vector(target)-ob.location).to_track_quat('-Z','Y').to_euler()

def light(name, loc, target, energy, size):
    data=bpy.data.lights.new(name,'AREA')
    data.energy=energy
    data.shape='DISK'
    data.size=size
    ob=bpy.data.objects.new(name,data)
    bpy.context.collection.objects.link(ob)
    ob.location=loc
    look(ob,target)

def camera(sc, objs, direction, target, width, height, margin=1.08):
    data=bpy.data.cameras.new("Camera")
    cam=bpy.data.objects.new("Camera",data)
    bpy.context.collection.objects.link(cam)
    sc.camera=cam
    data.type='ORTHO'
    data.clip_start=0.1
    data.clip_end=5000
    target=Vector(target)
    cam.location=target+Vector(direction).normalized()*600
    look(cam,target)
    scale=0.4 if PREVIEW else 2.0
    sc.render.resolution_x=int(width*scale)
    sc.render.resolution_y=int(height*scale)
    sc.render.resolution_percentage=100
    bpy.context.view_layer.update()

    inv=cam.matrix_world.inverted()
    xs=[]; ys=[]
    for ob in objs:
        verts=ob.data.vertices
        step=max(1,len(verts)//20000)
        for i in range(0,len(verts),step):
            p=inv @ verts[i].co
            xs.append(p.x); ys.append(p.y)
    minx,maxx=min(xs),max(xs)
    miny,maxy=min(ys),max(ys)
    cx,cy=(minx+maxx)/2,(miny+maxy)/2
    cam.location += cam.rotation_euler.to_matrix() @ Vector((cx,cy,0))
    aspect=width/height
    data.ortho_scale=max(maxx-minx,(maxy-miny)*aspect)*margin
    bpy.context.view_layer.update()
    return cam

def setup_lights(target):
    t=Vector(target)
    light("Key",t+Vector((-150,-250,300)),t,1800000,250)
    light("Fill",t+Vector((220,-180,100)),t,1000000,300)
    light("Rim",t+Vector((0,200,250)),t,1400000,200)

def nearest(ob, desired):
    d=M @ Vector(desired)
    best=None; bd=1e30
    for v in ob.data.vertices:
        dd=(v.co-d).length_squared
        if dd<bd:
            best=v.co.copy(); bd=dd
    return best

def project(sc,cam,p):
    q=world_to_camera_view(sc,cam,p)
    return [q.x,1-q.y]

def render(sc,path):
    if PREVIEW:
        sc.cycles.samples=12
        path=path.replace("_raw.png","_preview.png")
    sc.render.filepath=path
    t=time.time()
    bpy.ops.render.render(write_still=True)
    print("RENDERED",path,round(time.time()-t,1),flush=True)

args=sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else []
mode=args[0] if args else "all"
PREVIEW="preview" in args

mode=sys.argv[sys.argv.index("--")+1] if "--" in sys.argv else "all"

if mode in ("all","full"):
    sc=reset()
    objs=[o for o in (add(n) for n in V["parts"]) if o is not None]
    by={o.name:o for o in objs}
    setup_lights((69,0,0))
    cam=camera(sc,objs,(-0.22,-1.0,0.34),(69,0,0),3200,2100,margin=1.04)
    # Anchor coordinates are in the original engine frame.
    anchors={
      "inlet":("05_inlet_compressor_cover",(0.2,34,-27)),
      "impeller":("01_compressor_impeller",(0.2,22,-8)),
      "diffuser":("02b_diffuser_ring_A_66mm",(0.2,42,-2)),
      "backplate":("02a_diffuser_common_backplate",(0.2,-42,7)),
      "straighteners":("02a_diffuser_common_backplate",(0.2,52,16)),
      "combustor":("03_combustor_liner",(0.2,46.5,76)),
      "vaporizers":("03_combustor_liner",(0.2,30,40)),
      "manifold":("03r_fuel_manifold_ring",(0.2,-35.5,13)),
      "glow":("13_glow_plug_boss",(0.2,61,38.5)),
      "tunnel":("09_bearing_tunnel",(0.2,12.5,68)),
      "shaft":("10_shaft",(0,0,48)),
      "bearing_front":("11a_bearing_front_608",(0.2,-7.5,11.5)),
      "bearing_rear":("11b_bearing_rear_608",(0.2,-7.5,96.5)),
      "ngv":("07_ngv_ring",(0.2,29,106.5)),
      "turbine":("08_turbine_wheel",(0.2,-28,116.5)),
      "nozzle_liner":("06c_nozzle_perforated_liner",(0.2,30,144)),
      "nozzle":("06_exit_nozzle",(0.2,-32,143)),
      "tailcone":("06b_tail_cone",(0.2,8,143)),
      "casing":("04_casing_body",(0.2,-54.6,65)),
      "fuel":("14_fuel_inlet_fitting",(0.2,-61,14)),
      "starter":("16_starter_mount",(0.2,-40,-27)),
      "egt":("15_egt_sensor_boss",(58,0,113)),
    }

    # Fixed points on the section plane avoid snapping to distant vertices
    # of large, flat CAD faces.
    anchors["casing"]=("04_casing_body",(0,-54.6,73))
    anchors["backplate"]=("02a_diffuser_common_backplate",(0,-43,7))
    anchors["manifold"]=("03r_fuel_manifold_ring",(0,-35.5,14))
    anchors["bearing_front"]=("11b_bearing_rear_608",(0,-7.5,96.5))
    anchors["tunnel"]=("09_bearing_tunnel",(0,-12.3,78))
    anchors["shaft"]=("10_shaft",(-4.0,0,57))
    anchors["tailcone"]=("06b_tail_cone",(0,-5,140))
    anchors["nozzle"]=("06_exit_nozzle",(0,-29.5,151))
    anchors["combustor"]=("03_combustor_liner",(0,46.55,82))
    anchors["vaporizers"]=("03s3_vaporizer_stick",(0,0,0))

    # Find a visible point on a remaining vaporizer by casting rays from the camera.
    bpy.context.view_layer.update()
    deps=bpy.context.evaluated_depsgraph_get()
    forward=cam.rotation_euler.to_matrix() @ Vector((0,0,-1))

    def visible(ob,p):
        origin=p-forward*500
        hit,loc,normal,index,obj,mat=sc.ray_cast(deps,origin,forward)
        return hit and obj.name.split(".")[0]==ob.name and (loc-p).length<0.3

    projected={}
    for key,(name,pt) in anchors.items():
        p=M@Vector(pt)
        if key=="vaporizers":
            candidates=[]
            for n in by:
                if "vaporizer" not in n: continue
                ob=by[n]
                for poly in list(ob.data.polygons)[::12]:
                    c=poly.center.copy()
                    # Prefer upper vaporizer near z=40.
                    desired=M@Vector((20,30,43))
                    candidates.append(((c-desired).length,n,c))
            candidates.sort(key=lambda q:q[0])
            for _,n,c in candidates:
                if visible(by[n],c):
                    name,p=n,c
                    break
        elif key in ("impeller","diffuser","straighteners","inlet","ngv","turbine"):
            ob=by[name]
            candidates=[]
            for poly in ob.data.polygons:
                c=poly.center
                candidates.append(((c-p).length_squared,c.copy()))
            candidates.sort(key=lambda q:q[0])
            for _,c in candidates[:300]:
                if visible(ob,c):
                    p=c
                    break
        projected[key]=dict(uv=project(sc,cam,p),part=name,color=color(name))
    json.dump(projected,open(os.path.join(REN,"cutaway_anchors.json"),"w"),indent=2)
    render(sc,os.path.join(MESH,"full_raw.png"))


    # End of full engine view.

def scene_view(key, names, direction, width=3200, height=2200, full_names=(), shifts=None, margin=1.08):
    shifts=shifts or {}
    sc=reset()
    objs=[]
    for n in names:
        path=os.path.join(MESH,n+("_full.stl" if n in full_names else ".stl"))
        ob=add(n,path)
        if ob is None:
            continue
        if n in shifts:
            ob.data.transform(Matrix.Translation(Vector(shifts[n])))
            ob.data.update()
        objs.append(ob)
    # Save camera-dependent framing; lights follow the camera so closeups remain well lit.
    cam=camera(sc,objs,direction,(0,0,0),width,height,margin)
    target=cam.location + cam.rotation_euler.to_matrix() @ Vector((0,0,-600))
    setup_lights(target)
    if direction[0] < -0.5:
        light("Front",target+Vector(direction).normalized()*350+Vector((0,0,100)),target,900000,250)
    if direction[0] > 0.5:
        light("Rear",target+Vector(direction).normalized()*350+Vector((0,0,100)),target,900000,250)
    render(sc,os.path.join(MESH,key+"_raw.png"))

if mode in ("all","nozzle"):
    # Show the outer shell and inlet slots on the rear half, with a half-section liner.
    scene_view("nozzle",
        ["06_exit_nozzle","06b_tail_cone","06c_nozzle_perforated_liner"],
        (-0.38,-0.85,0.62),width=3200,height=2200)
    scene_view("nozzle_outer",["06_exit_nozzle"],
        (0.65,-0.8,0.65),width=3200,height=2200,full_names=["06_exit_nozzle"])
    scene_view("liner",["06c_nozzle_perforated_liner"],
        (-0.85,-0.8,0.55),width=3200,height=2200,full_names=["06c_nozzle_perforated_liner"])

if mode in ("all","turbine"):
    # Separate NGV and rotor axially only for this detail view.
    scene_view("turbine_ngv",["07_ngv_ring"],
        (-1.0,-0.65,0.48),width=2400,height=2400,full_names=["07_ngv_ring"])
    scene_view("turbine_rotor",["08_turbine_wheel"],
        (1.0,-0.65,0.48),width=2400,height=2400,full_names=["08_turbine_wheel"])

if mode in ("all","compressor"):
    scene_view("compressor",
        ["01_compressor_impeller","05_inlet_compressor_cover","02a_diffuser_common_backplate",
         "02b_diffuser_ring_A_66mm","16_starter_mount"],
        (-0.85,-0.8,0.48),width=2600,height=2400)
    scene_view("diffuser",
        ["02b_diffuser_ring_A_66mm","02a_diffuser_common_backplate"],
        (-1.0,-0.55,0.45),width=2600,height=2400,
        shifts={"02b_diffuser_ring_A_66mm":(-12,0,0)})

if mode in ("all","combustor"):
    names=[n for n in V["parts"] if n.startswith("03")] + [
        "09_bearing_tunnel","10_shaft","11a_bearing_front_608","11b_bearing_rear_608",
        "12_bearing_spacer","13_glow_plug_boss","14_fuel_inlet_fitting"]
    scene_view("combustor",names,(-0.25,-1.0,0.40),width=3200,height=2400)
