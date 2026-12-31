#!/usr/bin/env python3
"""Glow plug, EGT thermocouple and through-wall fuel inlet for the 40 N engine."""
import math
import cadquery as cq
from cadquery import Vector
import build_turbine as bt
import build_nozzle_liner as bn

GLOW_Z = 38.5
GLOW_ANGLE = 90.0
EGT_Z = 137.0
EGT_ANGLE = 270.0

def single(s):
    ss = s.Solids()
    if len(ss) != 1 or not ss[0].isValid():
        raise RuntimeError(f"Invalid port geometry: {len(ss)} solids, valid={s.isValid()}")
    return ss[0]

def c(r, a, b):
    """Cylinder in local coordinates; local X is radially outward."""
    return cq.Solid.makeCylinder(r, b-a, Vector(a,0,0), Vector(1,0,0))

def cone(r1,r2,a,b):
    return cq.Solid.makeCone(r1,r2,b-a,Vector(a,0,0),Vector(1,0,0))

def place(s,angle,z):
    return s.rotate((0,0,0),(0,0,1),angle).translate((0,0,z))

def hexagon(af,a,b):
    # Across-flats dimension; CadQuery polygon uses the circumscribed diameter.
    diameter=af/math.cos(math.pi/6)
    p=cq.Workplane("YZ",origin=(a,0,0)).polygon(6,diameter).extrude(b-a).val()
    return p

def threaded_grooves(body,r,a,b,pitch,depth):
    # Cosmetic annular representation of the thread; retain a continuous core.
    tools=[]
    x=a+pitch/2
    while x<b-pitch/2:
        outer=c(r+.2,x-pitch*.23,x+pitch*.23)
        inner=c(r-depth,x-pitch*.24,x+pitch*.24)
        tools.append(outer.cut(inner))
        x+=pitch
    if tools:
        body=body.cut(*tools)
    return body

def build_ports(parts):
    casing=parts["04_casing_body"]
    liner=parts["03_combustor_liner"]

    # Fuel inlet fitting: outer body remains unchanged. A 5 mm spigot passes
    # through the casing and ends in an internal socket holding the feed tube.
    fuel=c(4.0,55.5,65.5).fuse(c(2.5,53.5,55.5)).fuse(c(2.8,51.5,53.5))
    fuel=fuel.cut(c(2.1,54.5,66.5))
    fuel=fuel.cut(c(1.6,53.4,54.6))
    fuel=fuel.cut(c(2.0,50.5,53.5))
    parts["14_fuel_inlet_fitting"]=single(place(fuel,270.0,14.0))

    # O.S. #8 long glow plug, representative 1/4-32 model.
    # Extend the existing casing boss inward as an adapter reaching the liner.
    # The adapter's inner end is trimmed to the cylindrical liner outer surface.
    glow_boss=c(5.0,55.5,64.5)
    adapter=c(3.8,46.5,55.6)
    glow_boss=glow_boss.fuse(adapter)
    liner_outer=cq.Solid.makeCylinder(47.0,20,Vector(0,0,-10),Vector(0,0,1))
    # Local coordinates below are handled after placing the boss.
    glow_boss=place(glow_boss,GLOW_ANGLE,GLOW_Z)
    glow_boss=glow_boss.cut(cq.Solid.makeCylinder(47.0,20,Vector(0,0,GLOW_Z-10),Vector(0,0,1)))

    # Adapter extends outward to the original boss end. Shorten the outer boss?
    # Keep original outer length so the plug has a long, supported thread.
    bore=place(c(3.175,46.0,65.5),GLOW_ANGLE,GLOW_Z)
    glow_boss=glow_boss.cut(bore)
    parts["13_glow_plug_boss"]=single(glow_boss)

    casing=casing.cut(place(c(3.8,52.0,57.0),GLOW_ANGLE,GLOW_Z))
    liner=liner.cut(place(c(1.5,44.0,49.0),GLOW_ANGLE,GLOW_Z))

    tip=46.1-3.0
    # Rounded closed element tip, with a small exposed electrode body.
    element=cone(.7,1.2,tip,tip+.5).fuse(c(1.2,tip+.5,47.6))
    nose=cone(1.2,2.6,47.4,48.4)
    body=c(2.6,48.3,53.0)
    thread=c(3.175,53.6,64.5)
    shoulder=cone(2.6,3.175,52.9,53.6)
    # Build the thread from a core and helical... annular grooves are cosmetic.
    thread=threaded_grooves(thread,3.175,54.0,64.3,25.4/32,.30)
    head=c(4.5,64.5,65.2).fuse(hexagon(8.0,65.2,68.7))
    insulator=c(2.3,68.7,69.7)
    terminal=c(1.5,69.7,72.0)
    glow=element.fuse(nose,body,shoulder,thread,head,insulator,terminal)
    parts["13b_glow_plug"]=single(place(glow,GLOW_ANGLE,GLOW_Z))

    # The original EGT station (z=113) lies beside the turbine rotor.
    # Close that unused casing hole and relocate the boss just downstream
    # of the nozzle flange, into the exhaust flow behind the turbine.
    casing=casing.fuse(
        place(c(1.6,52.0,57.0),0.0,113.0)
        .intersect(cq.Solid.makeCylinder(55.5,10,Vector(0,0,108),Vector(0,0,1)))
        .cut(cq.Solid.makeCylinder(53.7,10,Vector(0,0,108),Vector(0,0,1)))
    )

    z=EGT_Z
    g=bn.geometry(122.0, round(bt.nozzle_exit()["exit_d"],1))
    # Determine nozzle exterior by cutting a continuous radial boss.
    slope=(bn.bt.NOZ["inlet_d"]/2-round(bt.nozzle_exit()["exit_d"],1)/2)/(bt.NOZ["length"]-bt.CAS["flange_t"])
    off=bn.NL["wall"]+bn.NL["gap"]
    outer_r=g["radius"](z,off)+bt.NOZ["wall"]+1.5
    inner_r=g["radius"](z)

    nozzle=parts["06_exit_nozzle"]
    nlin=parts["06c_nozzle_perforated_liner"]
    hole=place(c(0.85,inner_r-2.0,outer_r+10.0),EGT_ANGLE,z)
    liner_hole=place(c(0.85,inner_r-2.0,inner_r+3.0),EGT_ANGLE,z)
    parts["06_exit_nozzle"]=single(nozzle.cut(hole))
    parts["06c_nozzle_perforated_liner"]=single(nlin.cut(liner_hole))

    # Boss follows the outer nozzle surface and retains the original 7 mm OD.
    boss=place(c(3.5,inner_r+1.0,outer_r+6.0),EGT_ANGLE,z)
    boss=boss.cut(nozzle)
    # Remove material inside the nozzle/cooling gap using a revolved envelope
    # of the nozzle's outer cone, extended as a solid.
    def outer_cone_radius(zz):
        # Use the actual outer profile from build_nozzle_liner.
        rstart=g["radius"](127.0,off)+bt.NOZ["wall"]+1.5
        rend=g["radius"](167.0,off)+bt.NOZ["wall"]
        return rstart+(rend-rstart)*(zz-127.0)/(167.0-127.0)
    za,zb=z-6,z+6
    env=cq.Solid.makeCone(outer_cone_radius(za),outer_cone_radius(zb),zb-za,Vector(0,0,za),Vector(0,0,1))
    boss=boss.cut(env).cut(place(c(.85,inner_r-2,outer_r+10),EGT_ANGLE,z))
    parts["15_egt_sensor_boss"]=single(boss)

    # 1.5 mm closed-sheath K-type probe with integral compression nut.
    tip_r=inner_r-6.0
    probe=cone(.45,.75,tip_r,tip_r+.3).fuse(c(.75,tip_r+.3,outer_r+12.0))
    nut_start=outer_r+6.0
    nut=c(2.5,nut_start,nut_start+.8).fuse(hexagon(6.0,nut_start+.8,nut_start+3.8))
    rear=c(1.5,nut_start+3.8,outer_r+15.0)
    probe=probe.fuse(nut,rear)
    parts["15b_egt_probe"]=single(place(probe,EGT_ANGLE,z))

    parts["04_casing_body"]=single(casing)
    parts["03_combustor_liner"]=single(liner)
    return parts


PORT_INPUTS = [
    "03_combustor_liner","04_casing_body","06_exit_nozzle","06c_nozzle_perforated_liner",
    "13_glow_plug_boss","14_fuel_inlet_fitting","15_egt_sensor_boss"
]
PORT_NEW = {
    "13_glow_plug_boss":"13b_glow_plug",
    "14_fuel_inlet_fitting":"14b_fuel_feed_tube",
    "15_egt_sensor_boss":"15b_egt_probe",
}


def port_report(parts):
    pairs=[
        ("13b_glow_plug","13_glow_plug_boss"),
        ("13b_glow_plug","03_combustor_liner"),
        ("13_glow_plug_boss","03_combustor_liner"),
        ("14_fuel_inlet_fitting","14b_fuel_feed_tube"),
        ("14_fuel_inlet_fitting","04_casing_body"),
        ("15b_egt_probe","15_egt_sensor_boss"),
        ("15b_egt_probe","08_turbine_wheel"),
        ("15_egt_sensor_boss","06_exit_nozzle"),
    ]
    distances={}
    for a,b in pairs:
        distances[a+" -- "+b]=round(parts[a].distance(parts[b]),5)
    glow=parts["13b_glow_plug"].BoundingBox()
    egt=parts["15b_egt_probe"].BoundingBox()
    return dict(
        glow_plug=dict(model="O.S. #8 long, representative dimensions",thread="1/4-32",
                       angle_deg=GLOW_ANGLE,z_mm=GLOW_Z,tip_y_mm=round(glow.ymax and glow.ymin,3),
                       liner_hole_diameter_mm=3.0,protrusion_mm=round(46.1-glow.ymin,3)),
        egt_probe=dict(type="K-type",sheath_diameter_mm=1.5,angle_deg=EGT_ANGLE,z_mm=EGT_Z,
                       tip_y_mm=round(egt.ymax,3),relocated_from_z_mm=113.0),
        fuel_fitting=dict(spigot_od_mm=5.0,passes_through_casing=True,
                          feed_insertion_mm=2.0),
        distances_mm=distances)
