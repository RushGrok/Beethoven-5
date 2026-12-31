#!/usr/bin/env python3
"""Dimensioned 2D section of one fuel needle and the adjoining fuel-system parts."""
import os, sys, math
import numpy as np
import cadquery as cq
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.path import Path
from matplotlib.patches import PathPatch, Patch
from matplotlib.lines import Line2D

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_fuel_rail as f

OUT = "/workspace/turbine_cad/renders/fuel_needle_detail.png"

def section(shape):
    plane = cq.Face.makePlane(100, 100, cq.Vector(35.5, 0, 19), cq.Vector(0, 1, 0))
    # Keep the section operation local to the displayed region.
    box = cq.Solid.makeBox(16, 16, 15, cq.Vector(27.5, -8, 10.5))
    local = shape.intersect(box)
    cut = local.intersect(plane)
    patches = []
    for face in cut.Faces():
        verts, codes = [], []
        wires = [face.outerWire()] + list(face.innerWires())
        for wire in wires:
            edges = wire.orderedEdges() if hasattr(wire, "orderedEdges") else wire.Edges()
            pts = []
            for e in edges:
                n = 2 if e.geomType() == "LINE" else 120
                ep = [(p.z, p.x-35.5) for p in e.positions(np.linspace(0, 1, n))]
                if pts:
                    d0 = math.dist(pts[-1], ep[0])
                    d1 = math.dist(pts[-1], ep[-1])
                    if d1 < d0:
                        ep.reverse()
                elif len(edges) > 1:
                    nxt = edges[1]
                    ends = [(p.z, p.x-35.5) for p in (nxt.startPoint(), nxt.endPoint())]
                    dstart = min(math.dist(ep[0], q) for q in ends)
                    dend = min(math.dist(ep[-1], q) for q in ends)
                    if dstart < dend:
                        ep.reverse()
                pts.extend(ep if not pts else ep[1:])
            if not pts:
                continue
            pts.append(pts[0])
            verts.extend(pts)
            codes.extend([Path.MOVETO] + [Path.LINETO]*(len(pts)-2) + [Path.CLOSEPOLY])
        patches.append(Path(verts, codes))
    return patches

def main():
    # Use saved deliverables, or generate the same geometry from the original parts.
    saved = ("--from-backup" not in sys.argv and
             os.path.exists(os.path.join(f.OUT, "14b_fuel_feed_tube.step")))
    names = ["03_combustor_liner", "04_casing_body"] + [f"03s{i}_vaporizer_stick" for i in range(1, 7)]
    if saved:
        parts = {n: f.load(n) for n in names + ["03r_fuel_manifold_ring", "03n4_fuel_needle", "14b_fuel_feed_tube"]}
    else:
        backup = os.path.join(f.ROOT, "backup_before_fuel_rail", "out_parts")
        parts = {n: cq.importers.importStep(os.path.join(backup, n + ".step")).val() for n in names}
        parts.update(f.build_fuel_parts())
        f.mount_vaporizers(parts)

    needle = parts["03n4_fuel_needle"]
    stick = parts["03s4_vaporizer_stick"]
    ring = parts["03r_fuel_manifold_ring"]

    from OCP.BRepAdaptor import BRepAdaptor_Surface
    def cylinders(s):
        rs = set()
        for face in s.Faces():
            if face.geomType() == "CYLINDER":
                c = BRepAdaptor_Surface(face.wrapped).Cylinder()
                if abs(c.Axis().Direction().Z()) > .99 and abs(c.Location().X()-35.5)<1e-4 and abs(c.Location().Y())<1e-4:
                    rs.add(round(c.Radius(), 4))
        return sorted(rs)

    nr, sr = cylinders(needle), cylinders(stick)
    ni, no = nr[0], nr[-1]
    si, so = sr[0], sr[1]
    tori = []
    for face in ring.Faces():
        if face.geomType() == "TORUS":
            t = BRepAdaptor_Surface(face.wrapped).Torus()
            tori.append((t.MinorRadius(), t.Location().Z()))
    ri, zc = min(tori)
    ro = max(t[0] for t in tori)
    nb, sb, lb = needle.BoundingBox(), stick.BoundingBox(), parts["03_combustor_liner"].BoundingBox()
    tip, inlet = nb.zmax, sb.zmin
    base = zc + ro
    head = lb.zmin
    print(dict(saved=saved, needle=nr, stick=sr, ring=(ri,ro,zc), needle_z=(nb.zmin,nb.zmax),
               stick_z=inlet, head=head), flush=True)

    plt.rcParams.update({"font.family":"DejaVu Sans", "font.size":12, "hatch.linewidth":.7})
    fig = plt.figure(figsize=(17, 11), facecolor="white")
    styles = {
        "03_combustor_liner": ("#B7BEC6", "//", "Combustor front head plate and boss"),
        "03s4_vaporizer_stick": ("#F2C75C", "//", "Vaporizer stick with brazing collar"),
        "03r_fuel_manifold_ring": ("#E58B70", "xx", "Hollow fuel manifold ring"),
        "03n4_fuel_needle": ("#C84C8A", "///", "Fuel needle"),
    }
    styles_items = list(styles.values())
    sections = {n: section(parts[n]) for n in styles}

    def populate(ax):
        for n, (color, hatch, label) in styles.items():
            for path in sections[n]:
                ax.add_patch(PathPatch(path, facecolor=color, edgecolor="#25292D",
                                       linewidth=1.15, hatch=hatch, zorder=3))
        ax.plot([10.8, 26.0], [0, 0], color="#777777", lw=.8, ls=(0,(8,3,1.5,3)), zorder=2)
        ax.set_aspect("equal")
        ax.axis("off")

    ax = fig.add_axes([.02,.10,.52,.80])
    bx = fig.add_axes([.545,.10,.435,.80])
    populate(ax); populate(bx)

    dark="#20262C"; dim="#263746"; fuel="#C62828"; air="#1769AA"

    def arrow(a, start, end, color=dim, lw=1.3, style="<->", ms=12, z=6):
        a.annotate("", xy=end, xytext=start,
                   arrowprops=dict(arrowstyle=style,color=color,lw=lw,shrinkA=0,shrinkB=0,
                                   mutation_scale=ms),zorder=z)

    def callout(a,text,target,at,ha="center",size=12):
        a.annotate(text,xy=target,xytext=at,ha=ha,va="center",fontsize=size,color=dark,
                   linespacing=1.35,zorder=9,
                   arrowprops=dict(arrowstyle="-|>",color=dark,lw=1.05,shrinkA=5,shrinkB=1,
                                   mutation_scale=11),
                   bbox=dict(boxstyle="round,pad=.15",fc="white",ec="none",alpha=.95))

    def line(a,xs,ys):
        a.plot(xs,ys,color=dim,lw=.85,zorder=4)

    # Main view: assembly and mounting.
    ax.set_title("A   Manifold-to-vaporizer assembly",loc="left",fontsize=15,fontweight="bold",pad=12,color=dark)
    callout(ax, f"Hollow fuel manifold ring\nØ{2*ro:.2f} OD / Ø{2*ri:.2f} ID\nWall thickness {ro-ri:.2f}",
            (12.5,-1.25),(13.1,-4.65))
    callout(ax,"Open vaporizer inlet\n(upstream side)",(inlet,2.65),(14.25,4.65))
    callout(ax,"Vaporizer collar, Ø8.40 × 1.50\nBrazed to the stick",
            (20.5,-3.65),(18.65,-5.25))
    callout(ax,"Head-plate boss, Ø9.20 × 1.20\nIntegral with combustor liner",
            (21.9,4.0),(19.8,5.25))
    callout(ax,"Front head plate\n1.00 thick; Ø6.00 hole",
            (23.0,-5.0),(25.4,-5.15))

    # Vaporizer diameter dimensions.
    for sign in (-1,1):
        line(ax,[25.6,26.25],[sign*so,sign*so])
        line(ax,[25.6,27.35],[sign*si,sign*si])
    arrow(ax,(26.15,-so),(26.15,so))
    arrow(ax,(27.25,-si),(27.25,si))
    ax.text(26.15,3.2,f"OD Ø{2*so:.2f}",rotation=90,ha="center",va="bottom",fontsize=11,color=dim)
    ax.text(27.25,2.4,f"ID Ø{2*si:.2f}",rotation=90,ha="center",va="bottom",fontsize=11,color=dim)
    ax.text(25.0,-1.0,"",fontsize=1)

    # Fuel and air.
    for a in (ax,bx):
        arrow(a,(zc,-.85),(zc,.85),color=fuel,lw=2,style="-|>",ms=15,z=7)
        arrow(a,(14.9,0),(tip+.2,0),color=fuel,lw=1.8,style="-|>",ms=13,z=7)
        arrow(a,(tip+.45,0),(19.4,0),color=fuel,lw=2.2,style="-|>",ms=16,z=7)
        for sign in (-1,1):
            arrow(a,(15.65,sign*2.55),(17.15,sign*1.55),color=air,lw=1.9,style="-|>",ms=15,z=7)
            arrow(a,(17.7,sign*1.4),(19.3,sign*1.4),color=air,lw=1.9,style="-|>",ms=15,z=7)
    arrow(ax,(21.0,0),(25.0,0),color=fuel,lw=2.2,style="-|>",ms=16,z=7)
    for sign in (-1,1):
        arrow(ax,(21.0,sign*1.35),(25.0,sign*1.35),color=air,lw=2,style="-|>",ms=16,z=7)
    ax.text(23.0,.35,"FUEL",color=fuel,fontsize=11,fontweight="bold",ha="center",zorder=8)
    ax.text(23.0,1.55,"AIR",color=air,fontsize=11,fontweight="bold",ha="center",zorder=8)
    ax.text(23.0,-1.55,"AIR",color=air,fontsize=11,fontweight="bold",ha="center",va="top",zorder=8)

    from matplotlib.patches import Rectangle
    ax.add_patch(Rectangle((14.5,-2.85),3.5,5.7,fill=False,ec="#555",lw=1.1,ls="--",zorder=5))
    ax.text(16.25,-3.05,"B",ha="center",va="top",fontsize=12,fontweight="bold",color=dark)

    ax.set_xlim(11.2,28.0)
    ax.set_ylim(-6.1,6.1)

    # Enlarged detail.
    bx.set_title("B   Enlarged needle and vaporizer inlet",loc="left",fontsize=15,fontweight="bold",pad=12,color=dark)

    # Needle outside diameter.
    xd=18.0
    for sign in (-1,1):
        line(bx,[tip+.03,xd+.12],[sign*no,sign*no])
    arrow(bx,(xd,no),(xd,-no))
    bx.text(18.55,-.65,f"Needle OD\nØ{2*no:.2f}",ha="center",va="center",fontsize=11.5,color=dim,zorder=9)

    # Needle inside diameter.
    callout(bx,f"Needle ID Ø{2*ni:.2f}  |  Wall {no-ni:.2f}\nBore connects directly to manifold",
            (16.25,0),(14.55,-3.75))

    # Air gap.
    gapx=16.78
    arrow(bx,(gapx,no),(gapx,si),color=air,lw=1.4,ms=11)
    callout(bx,f"Annular air gap\n{si-no:.2f} radial ({si*2-no*2:.2f} diametral)",
            (gapx,(no+si)/2),(18.55,1.55),ha="center",size=11.5)

    # Overall length.
    top=3.25
    line(bx,[nb.zmin,nb.zmin],[1.05,top+.13])
    line(bx,[tip,tip],[no,top+.13])
    arrow(bx,(nb.zmin,top),(tip,top))
    bx.text((nb.zmin+tip)/2,top+.12,f"Overall length {tip-nb.zmin:.2f}",ha="center",va="bottom",fontsize=12,color=dim)
    callout(bx,f"Centerline length {tip-base:.2f}\n(manifold surface to needle tip)",
            (base,.15),(13.95,3.65),size=11)

    # Insertion depth.
    bottom=-3.35
    line(bx,[inlet,inlet],[-so,bottom-.12])
    line(bx,[tip,tip],[-no,bottom-.12])
    arrow(bx,(inlet,bottom),(tip,bottom))
    bx.text(17.15,bottom,f"Insertion depth {tip-inlet:.2f}",ha="left",va="center",fontsize=12,color=dim)

    bx.set_xlim(12.2,20.6)
    bx.set_ylim(-4.35,4.35)

    # Divider.
    fig.add_artist(Line2D([.535,.535],[.13,.87],transform=fig.transFigure,color="#D5D8DB",lw=1.2))
    fig.suptitle("Beethoven 5 KJ66 40 N — Fuel needle detail",fontsize=22,fontweight="bold",color=dark,y=.98)
    fig.text(.5,.925,"Longitudinal section  |  All dimensions in mm  |  Typical of all six fuel needles",
             ha="center",fontsize=13,color="#444")
    handles=[Patch(facecolor=c,edgecolor=dark,hatch=h,label=l) for c,h,l in styles_items]
    handles += [Line2D([0],[0],color=fuel,lw=2.5,label="Fuel flow"),
                Line2D([0],[0],color=air,lw=2.5,label="Combustion air flow")]
    fig.legend(handles=handles,loc="lower center",ncol=6,frameon=False,fontsize=11,
               bbox_to_anchor=(.5,.025),columnspacing=1.5,handlelength=1.8)
    fig.savefig(OUT,dpi=140,facecolor="white")
    print(OUT)

if __name__=="__main__":
    main()
