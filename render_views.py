"""
Beethoven 5 Micro Gas Turbine - Engineering Renders
1) beethoven5_section.png       : True 2D axial section sliced from STL meshes on Y=0 with dimensions & callouts
2) beethoven5_iso_exploded.png  : 3D shaded cutaway isometric + axially exploded assembly view
"""

import json
import os
import numpy as np
import trimesh
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon as MplPolygon, Patch
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
from params import PARAMS as P

BASE_DIR = "/workspace/beethoven5"
with open(os.path.join(BASE_DIR, "parts_manifest.json")) as f:
    MANIFEST = json.load(f)


def render_section_view():
    fig, ax = plt.subplots(figsize=(16, 8.2), dpi=180)
    fig.patch.set_facecolor("#ffffff")
    ax.set_facecolor("#f8fafc")

    # Slice every STL mesh on Y=0 plane (normal [0, 1, 0]) -> (Z, X) coordinates
    for part in MANIFEST["parts"]:
        mesh = trimesh.load(part["stl"], force="mesh")
        section = mesh.section(plane_origin=[0.0, 0.0, 0.0], plane_normal=[0.0, 1.0, 0.0])
        if section is None:
            continue
        rgb = part["color_rgb"]
        is_purch = part["purchased"]
        edge_col = "#0f172a" if is_purch else "#334155"
        lw = 1.1 if is_purch else 0.8
        alpha = 0.92 if is_purch else 0.78

        # Plot discrete 3D polylines projected onto (z, x)
        for entity in section.entities:
            pts = section.vertices[entity.points]
            zs = pts[:, 2]
            xs = pts[:, 0]
            if len(zs) >= 3 and np.allclose(pts[0], pts[-1], atol=1e-2):
                poly = MplPolygon(
                    np.column_stack([zs, xs]),
                    closed=True,
                    facecolor=rgb,
                    edgecolor=edge_col,
                    linewidth=lw,
                    alpha=alpha,
                    hatch="///" if is_purch else None,
                )
                ax.add_patch(poly)
            else:
                ax.plot(zs, xs, color=edge_col, linewidth=lw)

    # Centerline
    ax.axhline(0.0, color="#64748b", linestyle="-.", linewidth=1.0, zorder=10)
    ax.text(P.z_bellmouth_start - 5, 1.2, "CL", color="#475569", fontsize=8, fontweight="bold")

    # Helper for clean dimension arrows
    def dim_h(z0, z1, y, label, color="#0f172a"):
        ax.annotate(
            "", xy=(z1, y), xytext=(z0, y),
            arrowprops=dict(arrowstyle="<->", color=color, lw=1.1)
        )
        ax.plot([z0, z0], [y - 2.0, y + 2.0], color=color, lw=0.7, alpha=0.6)
        ax.plot([z1, z1], [y - 2.0, y + 2.0], color=color, lw=0.7, alpha=0.6)
        ax.text(
            (z0 + z1) / 2.0, y + 1.5, label,
            ha="center", va="bottom", fontsize=8.5, fontweight="bold", color=color,
            bbox=dict(boxstyle="round,pad=0.18", facecolor="white", edgecolor="none", alpha=0.85)
        )

    def dim_v(z, y0, y1, label, dx=4.0, color="#0f172a"):
        ax.annotate(
            "", xy=(z, y1), xytext=(z, y0),
            arrowprops=dict(arrowstyle="<->", color=color, lw=1.1)
        )
        ax.text(
            z + dx, (y0 + y1) / 2.0, label,
            ha="left" if dx > 0 else "right", va="center", fontsize=8.5, fontweight="bold", color=color,
            bbox=dict(boxstyle="round,pad=0.18", facecolor="white", edgecolor="none", alpha=0.88)
        )

    # Overall dimensions
    dim_h(P.z_bellmouth_start, P.z_exhaust_end, -55.0, f"Overall Length = {P.total_length:.1f} mm")
    dim_h(P.z_front_brg_center, P.z_rear_brg_center, -46.0, f"Bearing Span = {P.brg_span_c2c:.1f} mm", color="#b45309")
    dim_v(P.z_exhaust_end + 8.0, -P.casing_od / 2.0, P.casing_od / 2.0, f"Outer Casing\nØ{P.casing_od:.1f} mm\n(3\" SS321)", dx=2.5)
    dim_v(P.z_turb_start + 7.0, -P.turb_tip_d / 2.0, P.turb_tip_d / 2.0, f"Turbine\nØ{P.turb_tip_d:.1f} mm", dx=2.5, color="#b91c1c")
    dim_v(P.z_bellmouth_start - 8.0, -P.comp_inducer_d / 2.0, P.comp_inducer_d / 2.0, f"Comp Inducer\nØ{P.comp_inducer_d:.1f} mm\n(Exd Ø{P.comp_exducer_d:.0f})", dx=-2.5, color="#1d4ed8")

    # Component callouts (top and bottom, cleanly spaced)
    callouts = [
        ((P.z_bellmouth_start + 8, 29), (-16, 52), "01 Intake Bellmouth\n(Al 6061-T6)"),
        ((10, 26), (12, 54), "03 Compressor Wheel [BUY]\nTurboSystems 40/52mm"),
        ((27, 34), (42, 54), "04 Diffuser Ring\n(Al 7075-T6, 13 vanes)"),
        ((P.z_comb_start + 18, 43), (68, 54), "17 Glow Plug [BUY]\nO.S. #8 (1/4-32)"),
        ((P.z_comb_start + 35, 33), (95, 54), "12-14 Annular Combustor\n+ 6x Vaporizers (Inc 625)"),
        ((P.z_ngv_start + 8, 30), (124, 54), "20 Matching NGV [BUY]\n(AliExpress 54mm set)"),
        ((P.z_turb_start + 7, 25), (153, 54), "21 Turbine Wheel [BUY]\n54mm Cast 713C"),
        ((P.z_exhaust_end - 18, 24), (174, 44), "24 Exhaust Nozzle\n(Inc 625 + Tailcone)"),
        ((P.z_front_brg_center, -10), (16, -38), "08 Front Bearing [BUY]\nGRW D608 (8x22x7)"),
        ((P.z_rear_brg_center, -10), (96, -38), "09 Rear Bearing [BUY]\nGRW D608 (8x22x7)"),
        ((62, -4), (58, -28), "06 Main Shaft (4340)\nØ8mm journal + 07 Tunnel"),
        ((P.z_comb_end - 6, -42), (134, -38), "18 Fuel Fitting [BUY]\nFesto M5-4mm"),
    ]
    for xy, xytext, text in callouts:
        is_buy = "[BUY]" in text
        ax.annotate(
            text, xy=xy, xytext=xytext,
            ha="center", va="center", fontsize=7.6,
            fontweight="bold" if is_buy else "normal",
            color="#0f172a",
            bbox=dict(
                boxstyle="round,pad=0.25",
                facecolor="#fef3c7" if is_buy else "#ffffff",
                edgecolor="#d97706" if is_buy else "#94a3b8",
                linewidth=0.9,
            ),
            arrowprops=dict(arrowstyle="->", color="#475569", lw=0.85, shrinkA=2, shrinkB=2),
        )

    # Legend
    legend_handles = [
        Patch(facecolor="#338ce0", edgecolor="#0f172a", hatch="///", label="Purchased: Compressor Wheel (40/52mm)"),
        Patch(facecolor="#f2b826", edgecolor="#0f172a", hatch="///", label="Purchased: GRW D608 Bearings & Hardware"),
        Patch(facecolor="#eb382e", edgecolor="#0f172a", hatch="///", label="Purchased: 54mm Cast Turbine Wheel & NGV"),
        Patch(facecolor="#94adc7", edgecolor="#334155", label="Custom Cold Section (Al 6061 / 7075)"),
        Patch(facecolor="#7a808a", edgecolor="#334155", label="Custom Shaft / Tunnel / Casing (4340/4140/321SS)"),
        Patch(facecolor="#d16b40", edgecolor="#334155", label="Custom Hot Section (Inconel 625 / 718)"),
    ]
    ax.legend(handles=legend_handles, loc="lower left", ncol=3, fontsize=7.8, framealpha=0.94)

    ax.set_xlim(P.z_bellmouth_start - 26, P.z_exhaust_end + 34)
    ax.set_ylim(-64, 65)
    ax.set_aspect("equal", adjustable="box")
    ax.set_xlabel("Axial Station Z (mm)  [Z = 0 at Compressor Inducer]", fontsize=10, fontweight="bold")
    ax.set_ylabel("Radial Position X (mm)", fontsize=10, fontweight="bold")
    ax.set_title(
        "Beethoven 5 Single-Stage Micro Gas Turbine (~40 N Class) — Axial Section View (Y = 0)\n"
        "First-Pass Parametric Concept Model ('Design to the Shelf') | Overall: Ø76.2 mm × 185.4 mm",
        fontsize=12, fontweight="bold", pad=12
    )
    ax.grid(True, linestyle=":", color="#cbd5e1", linewidth=0.7)

    out_path = os.path.join(BASE_DIR, "beethoven5_section.png")
    fig.tight_layout()
    fig.savefig(out_path, dpi=180)
    plt.close(fig)
    print(f"Saved {out_path}")


def add_shaded_mesh(ax, mesh, rgb, z_offset=0.0, cutaway=False, max_faces=1400):
    tris = mesh.triangles.copy()
    normals = mesh.face_normals.copy()

    if cutaway:
        # Remove triangles in front-top quadrant (X > 0 and Y < 0) so interior is exposed
        centroids = tris.mean(axis=1)
        keep = ~((centroids[:, 0] < 0.0) & (centroids[:, 1] > 0.0))
        tris = tris[keep]
        normals = normals[keep]

    if len(tris) == 0:
        return
    pass  # render all triangles for solid watertight surfaces

    # Shift along Z and remap (Z, X, Y) so engine axis is horizontal in 3D view
    tris[:, :, 2] += z_offset
    tris_plot = np.stack([tris[:, :, 2], tris[:, :, 0], tris[:, :, 1]], axis=-1)

    # Lambertian shading
    light = np.array([0.45, 0.65, 0.61])
    light /= np.linalg.norm(light)
    n_plot = np.stack([normals[:, 2], normals[:, 0], normals[:, 1]], axis=-1)
    intensity = np.clip(0.32 + 0.68 * np.abs(n_plot @ light), 0.2, 1.0)
    base = np.array(rgb)
    colors = np.clip(intensity[:, None] * base[None, :], 0.0, 1.0)
    rgba = np.hstack([colors, np.ones((len(colors), 1))])

    poly = Poly3DCollection(tris_plot, facecolors=rgba, edgecolor="none", linewidths=0.0)
    ax.add_collection3d(poly)


def render_iso_and_exploded():
    fig = plt.figure(figsize=(15, 11), dpi=160)
    fig.patch.set_facecolor("#ffffff")

    # Panel 1: 3/4 Isometric Cutaway Assembly
    ax1 = fig.add_subplot(2, 1, 1, projection="3d")
    ax1.set_facecolor("#f8fafc")

    cutaway_outer = {
        "01_intake_bellmouth",
        "02_compressor_housing",
        "04_diffuser_vane_ring",
        "12_combustor_outer_liner",
        "14_combustor_dome",
        "23_outer_casing",
        "24_exhaust_nozzle",
    }

    for part in MANIFEST["parts"]:
        mesh = trimesh.load(part["stl"], force="mesh")
        do_cut = part["name"] in cutaway_outer
        add_shaded_mesh(ax1, mesh, part["color_rgb"], z_offset=0.0, cutaway=do_cut, max_faces=1200)

    ax1.set_xlim(P.z_bellmouth_start - 10, P.z_exhaust_end + 10)
    ax1.set_ylim(-48, 48)
    ax1.set_zlim(-48, 48)
    ax1.set_box_aspect([2.2, 1.0, 1.0], zoom=1.25)
    ax1.view_init(elev=22, azim=-50)
    ax1.set_xlabel("Z (mm)")
    ax1.set_ylabel("X (mm)")
    ax1.set_zlabel("Y (mm)")
    ax1.set_title(
        "Beethoven 5 — 3/4 Isometric Cutaway View (Outer Casing, Shroud, Combustor & Nozzle Sectioned)",
        fontsize=11.5, fontweight="bold", pad=6
    )

    # Panel 2: Axially Exploded View
    ax2 = fig.add_subplot(2, 1, 2, projection="3d")
    ax2.set_facecolor("#f8fafc")

    explode_offsets = {
        "01_intake_bellmouth": -95.0,
        "05_compressor_nut": -70.0,
        "02_compressor_housing": -55.0,
        "03_purchased_compressor_wheel": -35.0,
        "04_diffuser_vane_ring": -10.0,
        "10_purchased_preload_spring": 0.0,
        "08_purchased_front_bearing": 5.0,
        "06_main_shaft": 15.0,
        "11_bearing_spacer_sleeve": 15.0,
        "07_shaft_tunnel": 15.0,
        "09_purchased_rear_bearing": 25.0,
        "12_combustor_outer_liner": 60.0,
        "13_combustor_inner_liner": 60.0,
        "14_combustor_dome": 52.0,
        "15_fuel_manifold_ring": 78.0,
        "16_vaporizer_injectors": 65.0,
        "17_purchased_glow_plug": 100.0,
        "18_purchased_fuel_fitting": 100.0,
        "19_lube_line": 20.0,
        "23_outer_casing": 100.0,
        "20_purchased_ngv_ring": 145.0,
        "21_purchased_turbine_wheel": 175.0,
        "22_turbine_nut": 195.0,
        "24_exhaust_nozzle": 215.0,
    }

    for part in MANIFEST["parts"]:
        mesh = trimesh.load(part["stl"], force="mesh")
        z_off = explode_offsets.get(part["name"], 0.0)
        add_shaded_mesh(ax2, mesh, part["color_rgb"], z_offset=z_off, cutaway=False, max_faces=900)

    ax2.set_xlim(-125, 395)
    ax2.set_ylim(-52, 52)
    ax2.set_zlim(-52, 52)
    ax2.set_box_aspect([3.4, 0.85, 0.85], zoom=1.25)
    ax2.view_init(elev=18, azim=-58)
    ax2.set_xlabel("Exploded Axial Z (mm)", labelpad=12)
    ax2.set_ylabel("X (mm)")
    ax2.set_zlabel("Y (mm)")
    ax2.set_title(
        "Beethoven 5 — Exploded Assembly View (Blue: Comp Wheel | Gold: GRW 608 Bearings | Orange: Inc 625 Hot Section | Red: 54mm NGV & Turbine)",
        fontsize=11.0, fontweight="bold", pad=6
    )

    out_path = os.path.join(BASE_DIR, "beethoven5_iso_exploded.png")
    fig.tight_layout()
    fig.savefig(out_path, dpi=160)
    plt.close(fig)
    print(f"Saved {out_path}")


if __name__ == "__main__":
    render_section_view()
    render_iso_and_exploded()
