import cadquery as cq
from OCP.BRepClass3d import BRepClass3d_SolidClassifier
from OCP.TopAbs import TopAbs_IN
from OCP.gp import gp_Pnt
O="/workspace/turbine_cad/out_parts/"
ring = cq.importers.importStep(O+"03r_fuel_manifold_ring.step").val()
nd = cq.importers.importStep(O+"03n1_fuel_needle.step").val()
feed = cq.importers.importStep(O+"14b_fuel_feed_tube.step").val()
fit = cq.importers.importStep(O+"14_fuel_inlet_fitting.step").val()
def inside(s,p):
    c=BRepClass3d_SolidClassifier(s.wrapped, gp_Pnt(*p), 1e-6); return c.State()==TopAbs_IN
print("needle bore scan z: ring needle")
z=15.0
while z<17.05:
    print(round(z,2), inside(ring,(-35.5,0,z)), inside(nd,(-35.5,0,z)))
    z+=0.05
print("ring wall scan off-axis x=-35.0")
z=15.0
while z<16.05:
    print(round(z,2), inside(ring,(-35.0,0,z)))
    z+=0.05
print("feed scan along y: fit feed ring")
y=-66.0
while y<-34:
    print(round(y,2), inside(fit,(0,y,14)), inside(feed,(0,y,14)), inside(ring,(0,y,14)))
    y+=0.5
print("fitting radial scan y=-60")
for x in [0,1.0,1.5,2.0,2.05,2.1,2.2,2.5]:
    print(x, inside(fit,(x,-60,14)))
print("fitting radial scan y=-53")
for x in [0,1.5,1.6,1.7,1.9,2.0,2.1,2.5]:
    print(x, inside(fit,(x,-53,14)))
