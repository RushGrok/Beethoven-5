import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, FancyArrowPatch, Polygon, Circle
fig, ax = plt.subplots(figsize=(17,11))
ax.set_xlim(0,170); ax.set_ylim(0,110); ax.axis("off")
ax.text(85,105,"Beethoven 5 - Drop-Off Square-Drive Launch Starter (concept)",ha="center",fontsize=20,weight="bold")
ax.text(85,100.5,"Ground starter spins the rotor through a square key, then is left behind as the engine thrusts away",ha="center",fontsize=12,style="italic")
# rail
ax.add_patch(Rectangle((5,38),160,2,color="#555")); ax.text(150,35.5,"launch rail / ground",fontsize=9,color="#555")
# engine
ex=70
ax.add_patch(Rectangle((ex,48),75,22,fc="#cfd8dc",ec="k",lw=1.5))
ax.add_patch(Polygon([[ex+75,48],[ex+90,53],[ex+90,65],[ex+75,70]],fc="#b0bec5",ec="k"))
ax.add_patch(Polygon([[ex,48],[ex-6,45],[ex-6,73],[ex,70]],fc="#eceff1",ec="k"))
ax.text(ex+37,72,"BEETHOVEN 5 ENGINE (on airframe)",ha="center",fontsize=11,weight="bold")
ax.plot([ex-2,ex+80],[59,59],color="#37474f",lw=4)
ax.text(ex+38,60.5,"main shaft",fontsize=9,ha="center")
ax.add_patch(Rectangle((ex-4,56),5,6,fc="#ffcc80",ec="k"))
ax.annotate("square socket in\ncompressor nut (front of shaft)",xy=(ex-1.5,59),xytext=(ex+5,80),fontsize=9,arrowprops=dict(arrowstyle="->"))
ax.text(ex+92,59,"exhaust\n(hot side -\nnothing back here)",fontsize=8,va="center")
# starter carriage
sx=18
ax.add_patch(Rectangle((sx,47),26,24,fc="#90caf9",ec="k",lw=1.5)); ax.text(sx+13,59,"STARTER\nMOTOR",ha="center",va="center",fontsize=11,weight="bold")
ax.add_patch(Rectangle((sx+26,56),6,6,fc="#a5d6a7",ec="k")); ax.text(sx+29,64,"one-way\nclutch",ha="center",fontsize=8)
ax.add_patch(Rectangle((sx+32,57.5),18,3,fc="#ffb74d",ec="k"))
ax.add_patch(Rectangle((sx+50,56.5),4,5,fc="#ff9800",ec="k"))
ax.annotate("square drive key\n(won't slip like a flathead)",xy=(sx+51,59),xytext=(sx+30,82),fontsize=9,arrowprops=dict(arrowstyle="->"))
ax.add_patch(Rectangle((sx+40,44),2.5,30,fc="#78909c",ec="k")); ax.text(sx+41,76,"blast shield",ha="center",fontsize=9)
ax.add_patch(Rectangle((sx-2,40),32,7,fc="#bdbdbd",ec="k")); ax.text(sx+14,43.5,"sliding carriage",ha="center",fontsize=8)
ax.add_patch(Circle((sx+3,43.5),1.4,fc="red",ec="k")); ax.annotate("shear / detent pin",xy=(sx+3,42),xytext=(3,28),fontsize=9,arrowprops=dict(arrowstyle="->"))
# thrust arrow
ax.add_patch(FancyArrowPatch((ex+40,88),(ex+80,88),arrowstyle="-|>",mutation_scale=25,lw=3,color="#c62828"))
ax.text(ex+60,90.5,"engine + airframe move this way",ha="center",color="#c62828",fontsize=10)
ax.add_patch(FancyArrowPatch((sx+44,25),(sx+20,25),arrowstyle="-|>",mutation_scale=20,lw=2,color="#1565c0"))
ax.text(sx+32,21,"starter stays behind",ha="center",color="#1565c0",fontsize=9)
# sequence box
seq=["1. SLIDE IN - carriage pushes the square key into the socket in the shaft nose.",
"2. SPIN - starter motor spins the rotor to light-off speed (glow plug + fuel on).",
"3. OVERRUN - engine self-sustains; one-way clutch lets the shaft outrun the key.",
"4. KICK FREE - thrust builds, engine moves forward, square key slides out of the socket.",
"5. CLEAR - shear pin lets the carriage drop back; blast shield protects the motor. Airborne."]
ax.add_patch(Rectangle((60,3),105,30,fc="#fffde7",ec="k"))
ax.text(62,30,"Launch sequence",fontsize=12,weight="bold")
for i,s in enumerate(seq): ax.text(62,25.5-i*5,s,fontsize=10)
ax.text(3,3,"Concept sketch, not to scale. Key size, socket depth, clutch, and pin load still to be set.",fontsize=8,color="#666")
plt.savefig("beethoven5_starter_diagram.png",dpi=150,bbox_inches="tight"); plt.savefig("beethoven5_starter_diagram.pdf",bbox_inches="tight")
