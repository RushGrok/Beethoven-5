"""Render the Beethoven 5 half-section with VTK offscreen rendering."""
import numpy as np
import vtk
from vtk.util.numpy_support import numpy_to_vtk, numpy_to_vtkIdTypeArray, vtk_to_numpy
from PIL import Image, ImageDraw, ImageFont
from matplotlib.colors import to_rgb

from params import PARAMS as P


def norm(v):
    v = np.asarray(v, dtype=float)
    return v / np.linalg.norm(v)


def font(size, bold=False):
    path = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
    try:
        return ImageFont.truetype(path, size)
    except OSError:
        return ImageFont.load_default()


def face_polydata(faces, tolerance=0.04):
    verts, tris = [], []
    offset = 0
    for face in faces:
        vs, ts = face.tessellate(tolerance, 0.12)
        if not ts:
            continue
        verts.extend((v.x, v.y, v.z) for v in vs)
        tris.extend((a + offset, b + offset, c + offset) for a, b, c in ts)
        offset += len(vs)
    if not tris:
        return None
    points = vtk.vtkPoints()
    points.SetData(numpy_to_vtk(np.asarray(verts, dtype=float), deep=True))
    tris = np.asarray(tris, dtype=np.int64)
    cells = vtk.vtkCellArray()
    data = np.hstack([np.full((len(tris), 1), 3, dtype=np.int64), tris]).ravel()
    cells.SetCells(len(tris), numpy_to_vtkIdTypeArray(data, deep=True))
    poly = vtk.vtkPolyData()
    poly.SetPoints(points)
    poly.SetPolys(cells)
    clean = vtk.vtkCleanPolyData()
    clean.SetInputData(poly)
    clean.Update()
    normals = vtk.vtkPolyDataNormals()
    normals.SetInputConnection(clean.GetOutputPort())
    normals.SetFeatureAngle(35)
    normals.ConsistencyOn()
    normals.SplittingOn()
    normals.Update()
    out = vtk.vtkPolyData()
    out.DeepCopy(normals.GetOutput())
    return out


def add_actor(renderer, poly, color, cut=False):
    if poly is None:
        return
    mapper = vtk.vtkPolyDataMapper()
    mapper.SetInputData(poly)
    actor = vtk.vtkActor()
    actor.SetMapper(mapper)
    prop = actor.GetProperty()
    prop.SetColor(*color)
    prop.SetAmbient(0.40 if cut else 0.30)
    prop.SetDiffuse(0.78)
    prop.SetSpecular(0.18)
    prop.SetSpecularPower(25)
    renderer.AddActor(actor)


def render_half_section(kept):
    from build_half_section import MATERIALS, PART_MATERIAL, ROTOR_AND_BEARINGS, PNG_PATH

    W, H = 2400, 1600
    renderer = vtk.vtkRenderer()
    renderer.SetBackground(0.97, 0.975, 0.985)
    window = vtk.vtkRenderWindow()
    window.SetOffScreenRendering(1)
    window.SetSize(W, H)
    window.SetMultiSamples(8)
    window.AddRenderer(renderer)

    for name, shape in kept.items():
        rgb = np.array(to_rgb(MATERIALS[PART_MATERIAL[name[:2]]][1]))
        whole = P.cutaway_keep_rotor_whole and name in ROTOR_AND_BEARINGS
        cut_faces, other_faces = [], []
        for f in shape.Faces():
            bb = f.BoundingBox()
            if not whole and abs(bb.ymin) < 1e-5 and abs(bb.ymax) < 1e-5 and f.geomType() == "PLANE":
                cut_faces.append(f)
            else:
                other_faces.append(f)
        add_actor(renderer, face_polydata(other_faces), rgb)
        # Darker cut faces make the section planes easy to distinguish.
        add_actor(renderer, face_polydata(cut_faces), rgb * 0.85, cut=True)

    side = 1.0 if P.cutaway_keep_positive_y else -1.0
    toward0 = np.array([0.0, -side, 0.0])
    right0 = np.array([0.0, 0.0, 1.0])
    up0 = np.cross(toward0, right0)
    # top x? Check later via camera. Use cross products for a right-handed view.
    # Camera: right x up = toward. up = toward x right.
    toward = norm(toward0 * 1.0 - right0 * 0.30 + up0 * 0.38)
    center = np.array([0.0, 0.0, (P.z_bellmouth_start + P.z_exhaust_end) / 2.0])

    cam = renderer.GetActiveCamera()
    cam.SetFocalPoint(*center)
    cam.SetPosition(*(center + toward * 800.0))
    cam.SetViewUp(*up0)
    cam.ParallelProjectionOn()
    cam.SetParallelScale(P.total_length * 0.435)
    renderer.ResetCameraClippingRange()

    renderer.RemoveAllLights()
    for direction, intensity in [
        (toward + up0 * 0.8 - right0 * 0.4, 0.85),
        (toward - up0 * 0.5 + right0 * 0.7, 0.40),
        (toward + up0 * 0.2, 0.30),
    ]:
        light = vtk.vtkLight()
        light.SetLightTypeToSceneLight()
        light.SetPosition(*(center + norm(direction) * 500))
        light.SetFocalPoint(*center)
        light.SetIntensity(intensity)
        renderer.AddLight(light)

    window.Render()
    capture = vtk.vtkWindowToImageFilter()
    capture.SetInput(window)
    capture.SetInputBufferTypeToRGB()
    capture.ReadFrontBufferOff()
    capture.Update()
    img = capture.GetOutput()
    arr = vtk_to_numpy(img.GetPointData().GetScalars()).reshape(H, W, -1)
    image = Image.fromarray(np.flipud(arr[:, :, :3]).copy())

    def project(pt):
        renderer.SetWorldPoint(float(pt[0]), float(pt[1]), float(pt[2]), 1.0)
        renderer.WorldToDisplay()
        x, y, _ = renderer.GetDisplayPoint()
        return float(x), float(H - 1 - y)

    # Label anchors: (part key, text, point on the part).
    sign = -side  # screen-up vertical direction along X
    def pt(z, radial):
        return (sign * radial, 0.0, z)

    # Choose the glow plug and fuel fitting according to which side is up.
    glow = (P.casing_od / 2 - 3.0, 0.0, P.z_comb_start + 18.0)
    fuel = (-(P.casing_od / 2 + 5.0), 0.0, P.z_comb_end - 6.0)

    top_fitting = ("18", "Fuel fitting", fuel) if sign < 0 else ("17", "Glow plug", glow)
    bottom_fitting = ("17", "Glow plug", glow) if sign < 0 else ("18", "Fuel fitting", fuel)

    upper = [
        ("02", "Compressor housing", pt(P.z_comp_start + 6, P.casing_od / 2 - 5)),
        ("08", "Front bearing", pt(P.z_front_brg_center, 7.0)),
        ("23", "Outer casing", pt(P.z_comb_start + 8, P.casing_od / 2 - P.casing_wall / 2)),
        top_fitting,
        ("07", "Bearing housing\n(shaft tunnel)", pt(75, (P.brg_od / 2 + P.tunnel_od / 2) / 2)),
        ("16", "Fuel vaporizer", pt(P.z_comb_start + 30, (P.comb_outer_d + P.comb_inner_d) / 4)),
        ("20", "Nozzle guide vanes", pt((P.z_ngv_start + P.z_ngv_end) / 2 + 2, 32)),
        ("21", "Turbine wheel, Ø54 mm", pt((P.z_turb_start + P.z_turb_end) / 2 + 2, 22)),
        ("24", "Exhaust nozzle", pt(P.z_exhaust_end - 8, P.exhaust_exit_d / 2 + 0.4)),
    ]
    lower = [
        ("01", "Intake bellmouth", pt(P.z_comp_start - 1.75, -(P.casing_od / 2 - 5))),
        ("03", "Compressor wheel\nØ40 / 52 mm", pt(P.z_comp_start + 10, -14)),
        ("04", "Diffuser", pt(P.z_diff_end - 5, -35)),
        bottom_fitting,
        ("12", "Combustor liners", pt(72, -32.6)),
        ("15", "Fuel manifold", pt(P.z_comb_end - 6, -(P.comb_outer_d + P.casing_id) / 4)),
        ("09", "Rear bearing", pt(P.z_rear_brg_center, -8.5)),
        ("06", "Main shaft", ((0.0), -side * 0.0, P.z_ngv_start + 12)),
        ("24", "Tailcone", pt(P.z_exhaust_end - 16, -6)),
    ]
    # The shaft is covered by the spacer between bearings; label the exposed
    # shaft segment just behind the rear bearing, on the viewer's side.
    lower[-2] = ("06", "Main shaft", (0.0, -side * P.brg_id / 2, P.z_ngv_start + 12))

    draw = ImageDraw.Draw(image)
    lf = font(25, True)
    tf = font(46, True)
    sf = font(25, False)

    def wrap(text):
        if "\n" in text:
            return text
        words = text.split(" ")
        if len(words) < 2:
            return text
        # Split to make two balanced lines.
        best = None
        for i in range(1, len(words)):
            l, rr = " ".join(words[:i]), " ".join(words[i:])
            score = max(draw.textlength(l, font=lf), draw.textlength(rr, font=lf))
            if best is None or score < best[0]:
                best = (score, l + "\n" + rr)
        return best[1]

    def label(rows, y):
        items = []
        for key, text, anchor in rows:
            text = wrap(text)
            ax, ay = project(anchor)
            bb = draw.multiline_textbbox((0, 0), text, font=lf, anchor="mm", align="center", spacing=5)
            items.append(dict(key=key, text=text, ax=ax, ay=ay, x=ax, w=bb[2] - bb[0] + 24))
        items.sort(key=lambda d: d["ax"])
        gap = 18
        # Relax positions toward anchors while enforcing separation.
        for _ in range(150):
            for i in range(len(items)):
                d = items[i]
                d["x"] = max(30 + d["w"] / 2, min(W - 30 - d["w"] / 2, d["x"]))
                if i > 0:
                    prev = items[i - 1]
                    need = (prev["w"] + d["w"]) / 2 + gap
                    overlap = prev["x"] + need - d["x"]
                    if overlap > 0:
                        prev["x"] -= overlap / 2
                        d["x"] += overlap / 2
        # Final deterministic left-to-right / right-to-left passes.
        for i in range(len(items)):
            d = items[i]
            lo = 30 + d["w"] / 2
            if i:
                prev = items[i - 1]
                lo = max(lo, prev["x"] + (prev["w"] + d["w"]) / 2 + gap)
            d["x"] = max(d["x"], lo)
        for i in range(len(items) - 1, -1, -1):
            d = items[i]
            hi = W - 30 - d["w"] / 2
            if i < len(items) - 1:
                nxt = items[i + 1]
                hi = min(hi, nxt["x"] - (nxt["w"] + d["w"]) / 2 - gap)
            d["x"] = min(d["x"], hi)

        for d in items:
            bb = draw.multiline_textbbox((d["x"], y), d["text"], font=lf, anchor="mm", align="center", spacing=5)
            start_y = bb[3] + 10 if y < H / 2 else bb[1] - 10
            draw.line([(d["x"], start_y), (d["ax"], d["ay"])], fill=(255, 255, 255), width=6)
            draw.line([(d["x"], start_y), (d["ax"], d["ay"])], fill=(35, 40, 48), width=2)
            draw.ellipse((d["ax"] - 7, d["ay"] - 7, d["ax"] + 7, d["ay"] + 7),
                         fill=(255, 255, 255), outline=(25, 30, 36), width=3)

        for d in items:
            bb = draw.multiline_textbbox((d["x"], y), d["text"], font=lf, anchor="mm", align="center", spacing=5)
            color = MATERIALS[PART_MATERIAL[d["key"]]][1]
            draw.rounded_rectangle((bb[0] - 11, bb[1] - 10, bb[2] + 11, bb[3] + 10),
                                   radius=9, fill=(255, 255, 255), outline=color, width=4)
            draw.multiline_text((d["x"], y), d["text"], font=lf, fill=(20, 25, 32),
                                anchor="mm", align="center", spacing=5)

    draw.text((60, 35), "Beethoven 5 — 50% longitudinal cutaway", font=tf, fill=(20, 25, 32))
    retained = ("Rotor and bearings shown whole; all static parts sectioned"
                if P.cutaway_keep_rotor_whole else "All parts sectioned")
    draw.text((62, 96),
              f"First-pass concept model  |  Ø{P.casing_od:.1f} × {P.total_length:.1f} mm  |  "
              f"Cut through engine axis (Y = 0)  |  {retained}",
              font=sf, fill=(70, 76, 86))

    label(upper, 225)
    label(lower, H - 270)

    draw.line([(60, H - 185), (W - 60, H - 185)], fill=(205, 210, 216), width=2)
    leg_font = font(24)
    # Pack legend items into rows using measured text widths.
    rows = [[], []]
    widths = [draw.textlength(t, font=leg_font) + 48 for t, _ in MATERIALS.values()]
    values = list(MATERIALS.values())
    groups = [list(range(4)), list(range(4, len(values)))]
    for ri, group in enumerate(groups):
        total = sum(widths[i] for i in group)
        spacing = (W - 140 - total) / max(1, len(group) - 1)
        spacing = min(spacing, 100)
        x = 70
        y = H - 145 + ri * 58
        for i in group:
            text, color = values[i]
            rgb = tuple(int(c * 255) for c in to_rgb(color))
            draw.rounded_rectangle((x, y, x + 34, y + 32), radius=5, fill=rgb, outline=(50, 55, 60))
            draw.text((x + 48, y + 16), text, font=leg_font, fill=(25, 30, 35), anchor="lm")
            x += widths[i] + spacing

    image.save(PNG_PATH)
    print(f"Saved {PNG_PATH}")
    window.Finalize()
