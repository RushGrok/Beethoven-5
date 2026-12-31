#!/usr/bin/env python3
"""Realistic overhead 180-degree cutaway of the Beethoven 5 KJ66 40 N v2.
Run:
  /workspace/turbine_cad/venv/bin/python /workspace/turbine_cad/scripts/render_realistic_topdown.py
Add --fuel-v2 to render the hollow fuel rail, keep the previous camera, use 16 samples,
and also create the fuel rail close-up.
Add --tail-v3 to render the hollow tail cone with the previous camera and 16 samples.
Add --preview for a smaller test render. Set BLENDER to the Blender executable if needed.
"""
import os, sys, json, math, subprocess, shutil, tempfile

ROOT = "/workspace/turbine_cad"
MESH = os.path.join(ROOT, "renders", "cutaway_meshes")
REN = os.path.join(ROOT, "renders")
ELEVATION = 60.0
AZIMUTH = 14.0  # offset toward the inlet

try:
    import bpy
except ImportError:
    bpy = None


def blender_main(args):
    import bmesh
    import numpy as np
    from mathutils import Vector, Matrix
    from bpy_extras.object_utils import world_to_camera_view

    preview = "--preview" in args
    fuel_v2 = "--fuel-v2" in args
    work = args[args.index("--work") + 1]
    os.makedirs(work, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = 16 if fuel_v2 else (32 if preview else 96)
    sc.cycles.use_adaptive_sampling = True
    sc.cycles.adaptive_threshold = 0.025 if preview else 0.012
    sc.cycles.max_bounces = 8
    sc.cycles.glossy_bounces = 4
    sc.cycles.diffuse_bounces = 3
    sc.cycles.sample_clamp_indirect = 4.0
    sc.cycles.use_denoising = True
    try:
        sc.cycles.denoiser = "OPENIMAGEDENOISE"
    except Exception as e:
        print("Denoiser:", e)
    sc.render.threads_mode = "AUTO"
    sc.render.film_transparent = True
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.color_mode = "RGBA"
    sc.render.image_settings.color_depth = "8"
    sc.view_settings.view_transform = "AgX"
    try:
        sc.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        pass
    sc.view_settings.exposure = 0.0

    S = 0.01  # 1 Blender unit = 100 mm
    # Engine axis -> +X; original +Y -> +Y; removed half (-original X) -> +Z.
    M = Matrix(((0, 0, S, -69*S),
                (0, S, 0, 0),
                (-S, 0, 0, 0),
                (0, 0, 0, 1)))

    def linear(c):
        return c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4

    def rgb(h):
        return tuple(linear(int(h[i:i+2], 16) / 255) for i in (1, 3, 5)) + (1,)

    def node(nt, kind, **kw):
        n = nt.nodes.new(kind)
        for k, v in kw.items():
            setattr(n, k, v)
        return n

    def mathnode(nt, op, a=None, b=None):
        n = node(nt, "ShaderNodeMath", operation=op)
        for i, v in enumerate((a, b)):
            if v is None:
                continue
            if isinstance(v, (int, float)):
                n.inputs[i].default_value = v
            else:
                nt.links.new(v, n.inputs[i])
        return n.outputs[0]

    def ramp(nt, fac, stops):
        n = node(nt, "ShaderNodeValToRGB")
        cr = n.color_ramp
        while len(cr.elements) > 2:
            cr.elements.remove(cr.elements[-1])
        cr.elements[0].position = stops[0][0]
        cr.elements[0].color = rgb(stops[0][1])
        cr.elements[1].position = stops[-1][0]
        cr.elements[1].color = rgb(stops[-1][1])
        for pos, col in stops[1:-1]:
            cr.elements.new(pos).color = rgb(col)
        nt.links.new(fac, n.inputs[0])
        return n.outputs[0]

    def material(name, base, rough=.3, kind="brushed", cut=False):
        mat = bpy.data.materials.new(name)
        mat.use_nodes = True
        nt = mat.node_tree
        bs = nt.nodes.get("Principled BSDF")
        L = nt.links.new
        bs.inputs["Metallic"].default_value = .35 if cut else 1.0
        bs.inputs["Roughness"].default_value = rough
        bs.inputs["Base Color"].default_value = rgb(base)
        tc = node(nt, "ShaderNodeTexCoord")
        pos = tc.outputs["Object"]
        sep = node(nt, "ShaderNodeSeparateXYZ")
        L(pos, sep.inputs[0])

        broad = node(nt, "ShaderNodeTexNoise")
        broad.inputs["Scale"].default_value = 3.2
        broad.inputs["Detail"].default_value = 5
        broad.inputs["Roughness"].default_value = .65
        L(pos, broad.inputs["Vector"])

        vec = node(nt, "ShaderNodeVectorMath", operation="MULTIPLY")
        L(pos, vec.inputs[0])
        if kind == "cast":
            vec.inputs[1].default_value = (650, 650, 650)
        else:
            vec.inputs[1].default_value = (16, 1100, 1100)
        fine = node(nt, "ShaderNodeTexNoise")
        fine.inputs["Scale"].default_value = 1
        fine.inputs["Detail"].default_value = 2
        fine.inputs["Roughness"].default_value = .6
        L(vec.outputs[0], fine.inputs["Vector"])

        color = None
        if cut:
            # Subtle diagonal section hatching, darker matte metal.
            h = mathnode(nt, "ADD", sep.outputs["X"], sep.outputs["Y"])
            h = mathnode(nt, "MULTIPLY", h, 2 * math.pi / .035)
            h = mathnode(nt, "SINE", h)
            h = mathnode(nt, "GREATER_THAN", h, .88)
            mix = node(nt, "ShaderNodeMixRGB")
            L(mathnode(nt, "MULTIPLY", h, .32), mix.inputs[0])
            mix.inputs[1].default_value = rgb(base)
            mix.inputs[2].default_value = tuple(c * .4 for c in rgb(base)[:3]) + (1,)
            color = mix.outputs[0]
        elif kind in ("heat", "nozzle"):
            # Axial temperature tint, slightly broken up by surface variation.
            axial = mathnode(nt, "MULTIPLY_ADD", sep.outputs["X"], 1 / 1.96)
            axial.node.inputs[2].default_value = .5
            f = mathnode(nt, "ADD", axial,
                         mathnode(nt, "MULTIPLY",
                                  mathnode(nt, "SUBTRACT", broad.outputs["Fac"], .5), .12))
            if kind == "heat":
                stops = [(.15, "#B8B8B3"), (.24, "#B9AC8D"), (.33, "#AA946F"),
                         (.43, "#8F858A"), (.53, "#6F7D91"), (.64, "#8B8790"),
                         (.72, "#A99B7D"), (.85, "#B5B4AD")]
            else:
                stops = [(.65, "#A89A78"), (.73, "#9A8B78"), (.80, "#7D7D91"),
                         (.87, "#78899E"), (.94, "#B0B2B2"), (1, "#C0C1BE")]
            color = ramp(nt, f, stops)
            tint = node(nt, "ShaderNodeMixRGB")
            tint.inputs[0].default_value = .76
            tint.inputs[1].default_value = rgb("#B9BBBA")
            L(color, tint.inputs[2])
            color = tint.outputs[0]

        mr = node(nt, "ShaderNodeMapRange")
        L(broad.outputs["Fac"], mr.inputs["Value"])
        mr.inputs["From Min"].default_value = .2
        mr.inputs["From Max"].default_value = .8
        mr.inputs["To Min"].default_value = max(.08, rough - .07)
        mr.inputs["To Max"].default_value = min(.95, rough + .10)
        L(mr.outputs[0], bs.inputs["Roughness"])

        # Cycles ambient occlusion strengthens contact shading in narrow passages.
        ao = node(nt, "ShaderNodeAmbientOcclusion", samples=8)
        ao.inputs["Distance"].default_value = .065
        ao.only_local = False
        mix = node(nt, "ShaderNodeMixRGB", blend_type="MULTIPLY")
        mix.inputs[0].default_value = .45
        if color is not None:
            L(color, mix.inputs[1])
        else:
            mix.inputs[1].default_value = rgb(base)
        L(ao.outputs["AO"], mix.inputs[2])
        L(mix.outputs[0], bs.inputs["Base Color"])

        bump = node(nt, "ShaderNodeBump")
        bump.inputs["Strength"].default_value = .32 if kind == "cast" else .16
        bump.inputs["Distance"].default_value = .0005 if kind == "cast" else .00018
        L(fine.outputs["Fac"], bump.inputs["Height"])
        L(bump.outputs["Normal"], bs.inputs["Normal"])
        if not cut and kind == "brushed" and "Anisotropic" in bs.inputs:
            bs.inputs["Anisotropic"].default_value = .35
        return mat

    def spec(n):
        if n in ("01_compressor_impeller",):
            return "#D4D7DA", .22, "brushed", "#62676B"
        if n.startswith("02") or n in ("04_casing_body", "05_inlet_compressor_cover"):
            return "#C4C8CB", .30, "brushed", "#55595D"
        if n == "02c_impeller_seat_spacer_A":
            return "#B7BCC0", .3, "brushed", "#74787B"
        if n == "03_combustor_liner":
            return "#B8B2A5", .23, "heat", "#756653"
        if n == "06c_nozzle_perforated_liner":
            return "#B8B2A5", .23, "nozzle", "#77716A"
        if n == "06_exit_nozzle":
            return "#C0C0BC", .22, "nozzle", "#80766A"
        if n == "06b_tail_cone":
            if "--tail-v3" in args:
                return "#C2C4C5", .25, "brushed", "#C4C6C5"
            return "#AAA9A3", .29, "polished", "#77716A"
        if n in ("07_ngv_ring", "08_turbine_wheel"):
            return ("#8A8478" if n == "08_turbine_wheel" else "#716F67"), .43, "cast", "#59564F"
        if n == "10_shaft":
            return "#555B62", .27, "brushed", "#45484B"
        if "bearing_front" in n or "bearing_rear" in n:
            return "#D0D3D6", .16, "polished", "#858A8E"
        if n == "13_glow_plug_boss":
            return "#C9A15A", .25, "polished", "#967744"
        if fuel_v2 and (n in ("03r_fuel_manifold_ring", "14b_fuel_feed_tube") or "fuel_needle" in n):
            return "#C58D55", .28, "polished", "#8C5734"
        if n == "14_fuel_inlet_fitting":
            return "#B8985C", .28, "polished", "#8A7047"
        if fuel_v2 and n == "13b_glow_plug":
            return "#E0E2E3", .22, "polished", "#8A8D90"
        if fuel_v2 and n == "15b_egt_probe":
            return "#79A8C4", .25, "polished", "#416C88"
        if n.startswith("03"):
            return "#A5A39B", .29, "polished", "#77736B"
        return "#74787C", .36, "brushed", "#5B5E61"

    parts = json.load(open(os.path.join(ROOT, "out_parts", "validation.json")))["parts"]
    if fuel_v2:
        for extra in ("13b_glow_plug", "14b_fuel_feed_tube", "15b_egt_probe"):
            if os.path.exists(os.path.join(ROOT, "out_parts", extra + ".step")):
                parts.setdefault(extra, {})
    excluded = {"02_diffuser_ring", "03_combustor_flame_tube", "03a_combustor_liner_only"}
    rotors = {"01_compressor_impeller", "08_turbine_wheel", "10_shaft"}
    objects = []
    report = {}
    for n in parts:
        if n in excluded:
            continue
        suffix = "_full" if n in ("01_compressor_impeller", "08_turbine_wheel") else ""
        path = os.path.join(MESH, n + suffix + ".stl")
        if not os.path.exists(path):
            print("Removed entirely by section:", n, flush=True)
            report[n] = "removed entirely by section"
            continue
        bpy.ops.wm.stl_import(filepath=path)
        ob = bpy.context.selected_objects[0]
        ob.name = n
        me = ob.data
        me.transform(M)
        bm = bmesh.new()
        bm.from_mesh(me)
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=.000001)
        bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=.00000001)
        bm.to_mesh(me)
        bm.free()
        me.update()

        base, rough, kind, cutcol = spec(n)
        me.materials.append(material(n, base, rough, kind))
        if n == "06b_tail_cone" and "--tail-v3" in args:
            section_mat = material(n + " section", cutcol, .28, "brushed", cut=True)
            section_mat.node_tree.nodes.get("Principled BSDF").inputs["Metallic"].default_value = 1.0
            me.materials.append(section_mat)
        else:
            me.materials.append(material(n + " section", cutcol, .57, "cast", cut=True))
        cuts = 0
        for p in me.polygons:
            p.use_smooth = True
            if n not in rotors and abs(p.center.z) < .00002 and p.normal.z > .99:
                p.material_index = 1
                p.use_smooth = False
                cuts += 1
        me.set_sharp_from_angle(angle=math.radians(32))
        # Keep section boundaries sharp even when adjacent surfaces meet shallowly.
        bm = bmesh.new()
        bm.from_mesh(me)
        for e in bm.edges:
            if len(e.link_faces) == 2:
                a, b = e.link_faces
                if a.material_index != b.material_index:
                    e.smooth = False
        bm.to_mesh(me)
        bm.free()
        me.update()
        objects.append(ob)
        report[n] = {"faces": len(me.polygons), "cut_faces": cuts, "whole": n in rotors}
        print("Loaded", n, report[n], flush=True)

    def look(ob, target):
        q = (Vector(target) - ob.location).to_track_quat("-Z", "Y")
        ob.rotation_euler = q.to_euler()
        if ob.type == "CAMERA":
            # Roll around the viewing direction to keep the engine axis horizontal.
            bpy.context.view_layer.update()
            inv = ob.matrix_world.inverted()
            def proj(x):
                c = inv @ Vector((x, 0, 0))
                return Vector((c.x / -c.z, c.y / -c.z, 0))
            d = proj(.9) - proj(-.9)
            ang = math.atan2(d.y, d.x)
            ob.rotation_euler = (q @ Matrix.Rotation(ang, 4, "Z").to_quaternion()).to_euler()

    # Procedural photographic studio environment for coherent metal reflections.
    w, h = 1024, 512
    u = (np.arange(w) + .5) / w
    v = (np.arange(h) + .5) / h
    uu, vv = np.meshgrid(u, v)
    lon = (uu - .5) * 2 * np.pi
    lat = (vv - .5) * np.pi
    dx = -np.cos(lon) * np.cos(lat)
    dy = np.sin(lon) * np.cos(lat)
    dz = np.sin(lat)
    env = np.where(dz > 0, .20 + .65 * dz, .07 + .13 * (1 + dz) ** 2)
    def panel(direction, sx, sy, strength):
        d = np.array(direction, dtype=float); d /= np.linalg.norm(d)
        ref = np.array([0., 0., 1.]) if abs(d[2]) < .95 else np.array([0., 1., 0.])
        a = np.cross(ref, d); a /= np.linalg.norm(a)
        b = np.cross(d, a)
        dot = dx*d[0] + dy*d[1] + dz*d[2]
        pa = dx*a[0] + dy*a[1] + dz*a[2]
        pb = dx*b[0] + dy*b[1] + dz*b[2]
        q = (np.abs(pa) / sx) ** 6 + (np.abs(pb) / sy) ** 6
        return strength * np.exp(-q) * (dot > 0)
    warm = panel((-.3, -.5, .8), .65, .23, 3.0)
    cool = panel((.2, .65, .65), .75, .16, 3.5)
    side = panel((- .85, .1, .4), .25, .55, 2.2)
    front = panel((.3, -.9, .25), .5, .12, 1.6)
    pixels = np.ones((h, w, 4), dtype=np.float32)
    pixels[..., 0] = env + warm * 1.0 + cool * .91 + side + front
    pixels[..., 1] = env + warm * .97 + cool * .96 + side + front
    pixels[..., 2] = env + warm * .92 + cool * 1.05 + side + front
    image = bpy.data.images.new("Studio environment", width=w, height=h, float_buffer=True)
    image.colorspace_settings.name = "Linear Rec.709"
    image.pixels.foreach_set(pixels.ravel())
    image.pack()
    world = bpy.data.worlds.new("Studio")
    world.use_nodes = True
    sc.world = world
    nt = world.node_tree
    tex = nt.nodes.new("ShaderNodeTexEnvironment")
    tex.image = image
    bg = nt.nodes.get("Background")
    nt.links.new(tex.outputs["Color"], bg.inputs["Color"])
    bg.inputs["Strength"].default_value = .65

    def light(name, loc, energy, size, size_y):
        data = bpy.data.lights.new(name, "AREA")
        data.energy = energy
        data.shape = "RECTANGLE"
        data.size = size
        data.size_y = size_y
        ob = bpy.data.objects.new(name, data)
        sc.collection.objects.link(ob)
        ob.location = loc
        look(ob, (0, 0, 0))

    light("Large overhead softbox", (-.8, -1.5, 3.0), 180, 2.8, 1.8)
    light("Rear strip", (.7, 2.0, 2.2), 150, 2.8, .7)
    light("Front fill", (1.8, -2.4, 1.8), 65, 1.5, 1.8)
    light("Inlet rim", (-2.6, .6, 1.6), 100, 1.3, 1.8)

    bpy.ops.mesh.primitive_plane_add(size=200, location=(0, 0, -.6205))
    floor = bpy.context.object
    floor.name = "Shadow catching floor"
    floor.is_shadow_catcher = True

    cd = bpy.data.cameras.new("Camera")
    cam = bpy.data.objects.new("Camera", cd)
    sc.collection.objects.link(cam)
    sc.camera = cam
    cd.type = "PERSP"
    cd.lens = 85
    cd.sensor_width = 36
    cd.sensor_fit = "HORIZONTAL"
    cd.clip_start = .01
    cd.clip_end = 100

    width, height = (1200, 840) if preview else ((2400, 1680) if fuel_v2 else (2800, 1960))
    sc.render.resolution_x = width
    sc.render.resolution_y = height
    sc.render.resolution_percentage = 100
    el, az = math.radians(ELEVATION), math.radians(AZIMUTH)
    direction = Vector((-math.cos(el)*math.sin(az),
                        -math.cos(el)*math.cos(az),
                        math.sin(el)))

    pts = []
    for ob in objects:
        arr = np.empty(len(ob.data.vertices)*3, dtype=np.float32)
        ob.data.vertices.foreach_get("co", arr)
        pts.append(arr.reshape(-1, 3))
    pts = np.concatenate(pts)

    target = Vector((0, 0, -.23))
    distance = 5.5
    for iteration in range(5):
        cam.location = target + direction * distance
        look(cam, target)
        cd.shift_x = 0
        cd.shift_y = 0
        bpy.context.view_layer.update()
        inv = np.array(cam.matrix_world.inverted())
        cp = pts @ inv[:3, :3].T + inv[:3, 3]
        f = cd.lens / cd.sensor_width
        px = .5 + f * cp[:, 0] / -cp[:, 2]
        py = .5 + f * cp[:, 1] / -cp[:, 2] * width / height
        sx = px.max() - px.min()
        sy = py.max() - py.min()
        fit = max(sx / .89, sy / .73)
        distance *= fit
    cam.location = target + direction * distance
    look(cam, target)
    bpy.context.view_layer.update()
    inv = np.array(cam.matrix_world.inverted())
    cp = pts @ inv[:3, :3].T + inv[:3, 3]
    f = cd.lens / cd.sensor_width
    px = .5 + f * cp[:, 0] / -cp[:, 2]
    py = .5 + f * cp[:, 1] / -cp[:, 2] * width / height
    cx = (px.max() + px.min()) / 2
    cy = (py.max() + py.min()) / 2
    cd.shift_x = float(cx - .5)
    cd.shift_y = float((cy - .5) * height / width)
    if fuel_v2:
        # Exact camera used for the previous realistic top-down cutaway.
        cam.location = (-0.6746915578842163, -2.706040143966675, 4.600484848022461)
        cam.rotation_euler = (0.5140235424041748, -0.10447437316179276, -0.06171642616391182)
        cd.lens = 85.0
        cd.sensor_width = 36.0
        cd.shift_x = 0.0061545949429273605
        cd.shift_y = 0.026313932612538338
        sc.cycles.adaptive_threshold = .04
    bpy.context.view_layer.update()

    deps = bpy.context.evaluated_depsgraph_get()

    def visible_anchor(n, desired):
        ob = bpy.data.objects[n]
        d = M @ Vector(desired)
        candidates = []
        for p in ob.data.polygons:
            if p.area > 1e-9:
                candidates.append(((p.center-d).length_squared, p.index))
        candidates.sort()
        # First try the supplied point via a camera ray, useful for flat sections.
        def cast_at(p):
            origin = cam.location
            ray = (p-origin).normalized()
            return sc.ray_cast(deps, origin, ray)

        hit, loc, normal, idx, obj, _ = cast_at(d)
        best = None
        if hit and obj.name == n and (loc-d).length < .08:
            best = loc.copy()
        else:
            stride = 1
            for _, idx in candidates[:4000:stride]:
                p = ob.data.polygons[idx].center
                hit, loc, normal, hi, obj, _ = cast_at(p)
                if hit and obj.name == n and (loc-p).length < .002:
                    best = loc.copy()
                    break
        if best is None:
            print("WARNING: no visible anchor", n, flush=True)
            best = d
        q = world_to_camera_view(sc, cam, best)
        return [q.x, 1-q.y]

    anchors = {
        "Compressor": ("01_compressor_impeller", (-17, -12, -14)),
        "Diffuser": ("02b_diffuser_ring_A_66mm", (3, -40, -2)),
        "Combustor": ("03_combustor_liner", (30, 28, 68)),
        "NGV": ("07_ngv_ring", (4, 29, 106.5)),
        "Turbine": ("08_turbine_wheel", (-22, -25, 116.5)),
        "Nozzle": ("06c_nozzle_perforated_liner", (22, -23, 143)),
    }
    projected = {k: visible_anchor(*v) for k, v in anchors.items()}
    meta = dict(anchors=projected, parts=report, elevation=ELEVATION, azimuth=AZIMUTH,
                width=width, height=height)
    with open(os.path.join(work, "meta.json"), "w") as fh:
        json.dump(meta, fh, indent=2)
    sc.render.filepath = os.path.join(work, "raw.png")
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(work, "scene.blend"))
    bpy.ops.render.render(write_still=True)
    print("RENDERED", sc.render.filepath, flush=True)

    if fuel_v2 and "--with-closeup" in args:
        # Save projections so the overview can include an enlarged inset.
        def project_main(pt):
            q = world_to_camera_view(sc, cam, M @ Vector(pt))
            return [q.x, 1-q.y]
        meta["fuel_anchors"] = {
            "ring_upper": project_main((0, 35.5, 14)),
            "ring_lower": project_main((0, -35.5, 14)),
            "feed": project_main((0, -46, 14)),
            "mount": project_main((0, 35.5, 22)),
        }
        with open(os.path.join(work, "meta.json"), "w") as fh:
            json.dump(meta, fh, indent=2)

        for ob in list(sc.objects):
            if ob.type == "MESH":
                ob.hide_render = True

        # Close-up meshes are rotated so needle 4 lies on the section plane.
        center = M @ Vector((0, 35.5, 20.0))
        close_objects = []
        for n in ("03r_fuel_manifold_ring", "03n4_fuel_needle", "03s4_vaporizer_stick", "03_combustor_liner"):
            path = os.path.join(work, "close_" + n + ".stl")
            bpy.ops.wm.stl_import(filepath=path)
            ob = bpy.context.selected_objects[0]
            ob.name = "close_" + n
            me = ob.data
            me.transform(Matrix.Translation(-center) @ M)
            bm = bmesh.new()
            bm.from_mesh(me)
            bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=.000001)
            bm.to_mesh(me)
            bm.free()
            me.update()
            base, rough, kind, cutcol = spec(n)
            if n == "03n4_fuel_needle":
                base, cutcol = "#C9826A", "#A54E3D"
            elif "vaporizer" in n:
                base, cutcol = "#C2B58D", "#81734C"
            me.materials.append(material("close " + n, base, rough, kind))
            me.materials.append(material("close section " + n, cutcol, .48, "cast", cut=True))
            for poly in me.polygons:
                poly.use_smooth = True
                if abs(poly.center.z) < .00002 and poly.normal.z > .99:
                    poly.material_index = 1
                    poly.use_smooth = False
            me.set_sharp_from_angle(angle=math.radians(32))
            close_objects.append(ob)

        sc.render.resolution_x = 1800
        sc.render.resolution_y = 1200
        cd.type = "ORTHO"
        cd.ortho_scale = .245
        cd.shift_x = 0
        cd.shift_y = 0
        cam.location = Vector((-.035, -.075, .40))
        look(cam, Vector((0, 0, 0)))
        bpy.context.view_layer.update()
        close_pts = {
            "ring": (0, 35.5-1.8, 13.2),
            "bore": (0, 35.5, 14),
            "needle": (0, 35.5+.6, 16.3),
            "needle_bore": (0, 35.5, 16.5),
            "inlet": (0, 35.5+2.6, 16.5),
            "collar": (0, 35.5-3.6, 20.5),
            "boss": (0, 35.5-3.8, 21.9),
            "head": (0, 35.5+6.0, 23.0),
            "vaporizer": (0, 35.5+2.6, 27.0),
        }
        close_meta = {}
        for k, pt in close_pts.items():
            q = world_to_camera_view(sc, cam, M @ Vector(pt) - center)
            close_meta[k] = [q.x, 1-q.y]
        with open(os.path.join(work, "close_meta.json"), "w") as fh:
            json.dump(close_meta, fh, indent=2)
        sc.render.filepath = os.path.join(work, "close_raw.png")
        bpy.ops.render.render(write_still=True)
        print("RENDERED", sc.render.filepath, flush=True)



def prepare_fuel_meshes(work):
    import cadquery as cq
    import importlib
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import prepare_cutaway

    names = ["03_combustor_liner", "04_casing_body", "03r_fuel_manifold_ring", "14b_fuel_feed_tube",
             "06_exit_nozzle", "06c_nozzle_perforated_liner", "13_glow_plug_boss", "13b_glow_plug",
             "14_fuel_inlet_fitting", "15_egt_sensor_boss", "15b_egt_probe"]
    names += [f"03n{i}_fuel_needle" for i in range(1, 7)]
    names += [f"03s{i}_vaporizer_stick" for i in range(1, 7)]
    cutter = cq.Solid.makeBox(200, 400, 400, cq.Vector(-200, -200, -100))
    for n in names:
        shape = cq.importers.importStep(os.path.join(ROOT, "out_parts", n + ".step")).val()
        cut = shape.cut(cutter)
        path = os.path.join(MESH, n + ".stl")
        if cut.Solids():
            cq.exporters.export(cq.Workplane().add(cut), path, tolerance=.012, angularTolerance=.06)
        elif os.path.exists(path):
            os.remove(path)
        print("Prepared cutaway:", n, flush=True)

    for n in ("03r_fuel_manifold_ring", "03n4_fuel_needle", "03s4_vaporizer_stick", "03_combustor_liner"):
        shape = cq.importers.importStep(os.path.join(ROOT, "out_parts", n + ".step")).val()
        # Trim to the neighborhood of needle 4 for a clear rendering-only section.
        region = cq.Solid.makeBox(18, 9, 19, cq.Vector(27, -9, 10))
        shape = shape.intersect(region)
        shape = shape.rotate((0, 0, 0), (0, 0, 1), 90)
        cq.exporters.export(cq.Workplane().add(shape), os.path.join(work, "close_" + n + ".stl"),
                            tolerance=.008, angularTolerance=.05)


def compose_fuel_closeup(work):
    from PIL import Image, ImageDraw, ImageFont
    raw = Image.open(os.path.join(work, "close_raw.png")).convert("RGBA")
    w, h = raw.size
    # Add canvas above and below for readable labels.
    canvas = Image.new("RGBA", (w, h+300), (39, 42, 45, 255))
    canvas.alpha_composite(raw, (0, 150))
    dr = ImageDraw.Draw(canvas)
    fp = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
    font = ImageFont.truetype(fp, 31)
    title = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 43)
    dr.text((60, 35), "Beethoven 5 — fuel manifold, needle and vaporizer mounting", font=title, fill=(245,245,240))
    meta = json.load(open(os.path.join(work, "close_meta.json")))

    labels = [
        ("bore", "Hollow manifold bore\nØ3.2 mm ID", (180, 1040), "left"),
        ("needle", "Hollow fuel needle\nØ0.30 mm ID", (100, 190), "left"),
        ("inlet", "Open vaporizer inlet", (650, 190), "left"),
        ("collar", "Brazing collar", (650, 1120), "left"),
        ("head", "Combustor front\nhead plate", (1280, 190), "left"),
        ("vaporizer", "Vaporizer stick", (1320, 1120), "left"),
    ]
    for key, label, (x,y), align in labels:
        px, py = meta[key]
        px, py = px*w, py*h+150
        box = dr.multiline_textbbox((x,y),label,font=font,spacing=6)
        start = ((box[0]+box[2])/2, box[3]+8 if y < py else box[1]-8)
        dr.line([start,(px,py)],fill=(235,235,229),width=3)
        dr.ellipse((px-6,py-6,px+6,py+6),fill=(245,245,235),outline=(20,20,20),width=2)
        dr.multiline_text((x,y),label,font=font,fill=(245,245,240),spacing=6,
                          stroke_width=2,stroke_fill=(30,32,34))
    path = os.path.join(REN, "fuel_rail_section.png")
    canvas.convert("RGB").save(path)
    print(path)



def compose(work, preview=False):
    import numpy as np
    from PIL import Image, ImageDraw, ImageFont, ImageFilter

    raw = Image.open(os.path.join(work, "raw.png")).convert("RGBA")
    meta = json.load(open(os.path.join(work, "meta.json")))
    w, h = raw.size
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    r = ((xx/w-.48)/.65)**2 + ((yy/h-.43)/.72)**2
    t = np.clip(r, 0, 1)
    t = t*t*(3-2*t)
    center = np.array([76, 79, 82], dtype=np.float32)
    edge = np.array([25, 27, 29], dtype=np.float32)
    bg = center*(1-t[..., None]) + edge*t[..., None]
    rng = np.random.default_rng(5)
    bg += rng.normal(0, .65, (h, w, 1))
    arr = np.array(raw)
    # Preserve opaque geometry and strengthen the soft ground shadow.
    alpha = arr[..., 3].astype(np.float32) / 255
    shadow = (arr[..., :3].max(axis=2) == 0) & (alpha < 1)
    alpha[shadow] = np.clip(alpha[shadow] * 1.45, 0, .88)
    arr[..., 3] = np.uint8(np.round(alpha * 255))
    raw = Image.fromarray(arr)
    background = Image.fromarray(np.uint8(np.clip(bg, 0, 255))).convert("RGBA")
    clean = Image.alpha_composite(background, raw).convert("RGB")

    prefix = os.path.join(work, "preview") if preview else os.path.join(REN, "realistic_topdown_cutaway")
    if "--fuel-v2" in sys.argv:
        prefix += "_v2"
    if "--tail-v3" in sys.argv:
        prefix = os.path.join(work, "preview_v3") if preview else os.path.join(REN, "realistic_topdown_cutaway_v3")
    clean_path = prefix + ".png"
    labeled_path = prefix + "_labeled.png"
    clean.save(clean_path)
    if "--fuel-v2" in sys.argv or "--tail-v3" in sys.argv:
        print(clean_path)
        if os.path.exists(os.path.join(work,"close_raw.png")) and "--with-closeup" in sys.argv:
            compose_fuel_closeup(work)
        return

    scale = w / 2880
    font_paths = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/liberation2/LiberationSans-Regular.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
    ]
    fp = next((p for p in font_paths if os.path.exists(p)), None)
    font = ImageFont.truetype(fp, round(43*scale)) if fp else ImageFont.load_default()

    # Three labels above and three below, leaving the engine itself unobscured.
    layout = {
        "Compressor": (.145, .065, "top"),
        "Combustor": (.460, .065, "top"),
        "NGV": (.675, .065, "top"),
        "Diffuser": (.225, .935, "bottom"),
        "Turbine": (.650, .935, "bottom"),
        "Nozzle": (.850, .935, "bottom"),
    }
    overlay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    dr = ImageDraw.Draw(overlay)
    for label, (lx, ly, side) in layout.items():
        ax, ay = meta["anchors"][label]
        ax, ay = ax*w, ay*h
        x, y = lx*w, ly*h
        box = dr.textbbox((x, y), label, font=font, anchor="mm")
        start_y = box[3] + 15*scale if side == "top" else box[1] - 15*scale
        elbow_y = start_y + (22*scale if side == "top" else -22*scale)
        line = [(x, start_y), (x, elbow_y), (ax, ay)]
        dr.line(line, fill=(15, 17, 19, 210), width=max(2, round(7*scale)), joint="curve")
        dr.line(line, fill=(232, 232, 227, 235), width=max(1, round(2.5*scale)), joint="curve")
        for rad, col in [(9, (15, 17, 19, 230)), (5.5, (240, 240, 234, 255))]:
            rr = rad*scale
            dr.ellipse((ax-rr, ay-rr, ax+rr, ay+rr), fill=col)
        dr.text((x, y), label, font=font, anchor="mm", fill=(240, 240, 235, 255),
                stroke_width=max(1, round(2*scale)), stroke_fill=(25, 27, 29, 220))
    Image.alpha_composite(clean.convert("RGBA"), overlay).convert("RGB").save(labeled_path)
    print(clean_path)
    print(labeled_path)


if __name__ == "__main__":
    if bpy is not None:
        a = sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else []
        blender_main(a)
    else:
        preview = "--preview" in sys.argv
        tail_v3 = "--tail-v3" in sys.argv
        fuel_v2 = "--fuel-v2" in sys.argv or tail_v3
        work = os.path.join(tempfile.gettempdir(), "b5render", "tail_v3" if tail_v3 else ("fuel_v2" if fuel_v2 else ("preview" if preview else "final")))
        if "--compose-only" not in sys.argv:
            candidates = [os.environ.get("BLENDER"), shutil.which("blender"),
                          "/tmp/b5render/blender-4.5.9-linux-x64/blender"]
            exe = next((p for p in candidates if p and os.path.isfile(p)), None)
            if not exe:
                raise SystemExit("Blender not found. Set BLENDER to the Blender executable.")
            os.makedirs(work, exist_ok=True)
            if tail_v3:
                sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
                import prepare_cutaway
                prepare_cutaway.cut_one("06b_tail_cone")
            elif fuel_v2:
                prepare_fuel_meshes(work)
            cmd = [exe, "-b", "--factory-startup", "--python-exit-code", "1",
                   "--python", os.path.abspath(__file__), "--", "--work", work]
            if preview:
                cmd.append("--preview")
            if fuel_v2:
                cmd.append("--fuel-v2")
            if tail_v3:
                cmd.append("--tail-v3")
            subprocess.run(cmd, check=True)
        compose(work, preview)
