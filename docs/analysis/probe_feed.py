import cadquery as cq
from OCP.BRepClass3d import BRepClass3d_SolidClassifier
from OCP.TopAbs import TopAbs_IN, TopAbs_ON
from OCP.gp import gp_Pnt
O="/workspace/turbine_cad/out_parts/"
feed = cq.importers.importStep(O+"14b_fuel_feed_tube.step").val()
fit = cq.importers.importStep(O+"14_fuel_inlet_fitting.step").val()
ring = cq.importers.importStep(O+"03r_fuel_manifold_ring.step").val()
def st(s,p):
    c=BRepClass3d_SolidClassifier(s.wrapped, gp_Pnt(*p), 1e-6)
    return {TopAbs_IN:"I", TopAbs_ON:"O"}.get(c.State(),".")
def bore(s, y, z=14.0):
    # largest x where not material, scanning outward
    x=0.0; last=0.0
    while x<3.0:
        if st(s,(x,y,z))=="I": break
        last=x; x+=0.02
    return round(2*last,2)
y=-65.4
while y<-35.0:
    print(round(y,2), "fit", bore(fit,y), "feed", bore(feed,y), "ring", bore(ring,y), "fitmat", st(fit,(3.0,y,14)), st(fit,(0,y,14)))
    y+=0.5
