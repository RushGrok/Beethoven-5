import cadquery as cq
from OCP.BRepClass3d import BRepClass3d_SolidClassifier
from OCP.TopAbs import TopAbs_IN, TopAbs_ON
from OCP.gp import gp_Pnt
O="/workspace/turbine_cad/out_parts/"
L=lambda n: cq.importers.importStep(O+n+".step").val()
ring=L("03r_fuel_manifold_ring"); nd=L("03n1_fuel_needle"); st=L("03s1_vaporizer_stick")
def s_(s,p):
    c=BRepClass3d_SolidClassifier(s.wrapped, gp_Pnt(*p), 1e-6)
    return {TopAbs_IN:"I", TopAbs_ON:"O"}.get(c.State(),".")
print("z  ring@dx0.10 needle@dx0.10 stick@dx0.10 | ring@dx0.5 needle@dx0.5 stick@dx0.5 | stick bore dia")
z=14.0
while z<20.01:
    row=[]
    for dx in (0.10,0.5):
        row += [s_(ring,(-35.5+dx,0,z)), s_(nd,(-35.5+dx,0,z)), s_(st,(-35.5+dx,0,z))]
    # stick bore diameter
    x=0.0
    while x<3.2 and s_(st,(-35.5+x,0,z))!="I": x+=0.02
    print(round(z,2), " ".join(row), " stickbore", round(2*x,2))
    z+=0.1
