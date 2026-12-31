#!/usr/bin/env python3
"""Quickly assemble the exported parts and check overlaps involving changed components."""
import os,sys,json,itertools
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import build_fuel_rail as f
import cadquery as cq
from multiprocessing import get_context

def main():
    vp=os.path.join(f.OUT,"validation.json")
    old=json.load(open(vp))
    names=list(f.add_feed_order({n:None for n in old["parts"]},None))
    lines=open(os.path.join(f.ROOT,"fuel_rail_build.log")).read().splitlines()
    # Restore the full list of modified components.
    import build_engine_ports as ports
    changed=set(ports.PORT_INPUTS)|{"13b_glow_plug","14b_fuel_feed_tube","15b_egt_probe","03r_fuel_manifold_ring"}
    changed|={f"03n{i}_fuel_needle" for i in range(1,7)}
    changed|={f"03s{i}_vaporizer_stick" for i in range(1,7)}
    parts={};results={}
    for n in names:
        s=f.load(n)
        sols=s.Solids()
        parts[n]=sols[0] if len(sols)==1 else s
        if n in changed:
            bb=s.BoundingBox()
            results[n]=dict(valid=bool(s.isValid() and len(sols)==1 and all(q.isValid() for q in sols)),
                solids=len(sols),volume_mm3=round(sum(q.Volume() for q in sols),1),
                z=[round(bb.zmin,2),round(bb.zmax,2)],
                step=os.path.join(f.OUT,n+".step"),stl=os.path.join(f.OUT,n+".stl"))
        else:
            results[n]=old["parts"][n]
    print("invalid:",[n for n,r in results.items() if not r["valid"]],flush=True)

    astep=os.path.join(f.OUT,"00_assembly_microturbine_40N.step")
    astl=os.path.join(f.OUT,"00_assembly_microturbine_40N.stl")
    nocover=os.path.join(f.SHARE,"00_assembly_microturbine_40N_no_cover.stl")
    assy=cq.Assembly(name="microturbine_40N_v2")
    for n in names:assy.add(parts[n],name=n)
    assy.export(astep)
    comp=cq.Compound.makeCompound(list(parts.values()))
    cq.exporters.export(cq.Workplane().add(comp),astl,tolerance=.06,angularTolerance=.2)
    f.write_no_cover(names)
    print("assemblies written",len(parts),flush=True)

    bbs={n:parts[n].BoundingBox() for n in names}
    pairs=[];full=0
    for a,b in itertools.combinations(names,2):
        ba,bb=bbs[a],bbs[b]
        if ba.zmax<bb.zmin-1e-6 or bb.zmax<ba.zmin-1e-6:continue
        if ba.xmax<bb.xmin or bb.xmax<ba.xmin or ba.ymax<bb.ymin or bb.ymax<ba.ymin:continue
        full+=1
        if a in changed or b in changed:pairs.append((a,b))
    f._PARTS=parts
    overlaps=[]
    if True:
        for k,(a,b,v,err) in enumerate(map(f.overlap_pair,pairs),1):
            pass
            if err:
                overlaps.append((a,b,"error "+err))
            elif v>.01:
                overlaps.append((a,b,round(v,3)))
            if err or v>.01 or k%10==0:
                print(f"overlap {k}/{len(pairs)} {a} / {b}: {err or round(v,4)}",flush=True)
    print("OVERLAPS:",overlaps,flush=True)

    total=len(names)*(len(names)-1)//2
    old.update(parts=results,overlaps=sorted(overlaps),assembly=[astep,astl],
        overlap_check=dict(total_pairs=total,boolean_pairs=len(pairs),
        separated_by_bounding_boxes=total-full,
        unchanged_pairs_not_rechecked=full-len(pairs),threshold_mm3=.01,
        scope="All bounding-box candidate pairs involving a changed or new part; earlier validation found no overlaps among unchanged parts."))
    old["fuel_system"]=dict(
        manifold_centerline_radius_mm=35.5,manifold_z_mm=14.,
        manifold_od_mm=4.,manifold_id_mm=3.2,manifold_wall_mm=.4,
        inlet_feed=dict(part="14b_fuel_feed_tube",od_mm=4.,id_mm=3.2,angle_deg=270,end_radius_mm=53.5),
        needles=dict(count=6,od_mm=2.,id_mm=.3,wall_mm=.85,base="saddled onto manifold"),
        assembly_solids=len(parts),no_cover_assembly=nocover)
    with open(vp,"w") as fh:json.dump(old,fh,indent=2,default=str)
    import build_engine_v2 as engine
    engine.write_mass_report(results)
    print("reports written",flush=True)

    mount=f.check_mounting(parts)
    print("MOUNTING:",mount["ok"],mount["connection_distances_mm"],flush=True)
    for n,v in mount["vaporizers"].items():
        print(n,v,flush=True)
    old["fuel_system"]["mounting"]=mount
    old["fuel_system"]["ports"]=ports.port_report(parts)
    print("PORTS:",old["fuel_system"]["ports"],flush=True)
    with open(vp,"w") as fh:json.dump(old,fh,indent=2,default=str)
    print("done",flush=True)

if __name__=="__main__":
    main()
