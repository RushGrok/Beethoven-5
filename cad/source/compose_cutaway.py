#!/usr/bin/env python3
import os, sys, json
from PIL import Image, ImageDraw, ImageFont
import shutil

ROOT="/workspace/turbine_cad"
REN=os.path.join(ROOT,"renders")
MESH=os.path.join(REN,"cutaway_meshes")
PREVIEW="--preview" in sys.argv
SUFFIX="_preview.png" if PREVIEW else "_raw.png"
FONT="/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
BOLD="/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"

def font(size,bold=False):
    return ImageFont.truetype(BOLD if bold else FONT,int(size))

def load(key):
    im=Image.open(os.path.join(MESH,key+SUFFIX)).convert("RGBA")
    bg=Image.new("RGBA",im.size,(255,255,255,255))
    im=Image.alpha_composite(bg,im).convert("RGB")
    size=(im.width//2,im.height//2) if not PREVIEW else (int(im.width/0.4),int(im.height/0.4))
    return im.resize(size,Image.Resampling.LANCZOS)

def save(im,name):
    if PREVIEW:
        name="preview_"+name
    path=os.path.join(REN,name)
    im.save(path,dpi=(300,300))
    print(path,im.size)

def exists(key):
    return os.path.exists(os.path.join(MESH,key+SUFFIX))

def composite_full():
    im=load("full")
    anchors=json.load(open(os.path.join(REN,"cutaway_anchors.json")))
    W,H=3600,3150
    ox,oy=200,540
    S=2

    # Render layout at 2x and downsample, keeping all leader lines antialiased.
    canvas=Image.new("RGB",(W,H),"white")

    clean=Image.new("RGB",(W,H),"white")
    clean.paste(im,(ox,oy))

    header=ImageDraw.Draw(canvas)
    title="Single-stage micro gas turbine — cutaway"
    spec="40 N  |  79,000 rpm  |  PR 1.56  |  0.126 kg/s  |  66 mm KJ66-class"

    # Determine horizontal placement; spread labels according to projected x.
    top=["inlet","diffuser","straighteners","glow","vaporizers","combustor","ngv","nozzle_liner"]
    bottom=["starter","impeller","backplate","manifold","bearing_front","shaft","casing","tunnel","bearing_rear","turbine","tailcone","nozzle"]
    bottom=["impeller","backplate","manifold","bearing_front","shaft","casing","tunnel","turbine","tailcone","nozzle"]
    labels={
      "inlet":"Inlet cover",
      "diffuser":"Diffuser ring A",
      "straighteners":"Axial straighteners",
      "glow":"Glow plug boss",
      "vaporizers":"Vaporizer sticks",
      "combustor":"Combustor liner",
      "ngv":"NGV ring",
      "nozzle_liner":"Perforated nozzle liner",
      "impeller":"Compressor impeller",
      "backplate":"Diffuser backplate",
      "manifold":"Fuel manifold",
      "bearing_front":"Bearings (608)",
      "shaft":"Shaft",
      "casing":"Casing",
      "tunnel":"Bearing tunnel",
      "turbine":"Turbine wheel",
      "tailcone":"Tail cone",
      "nozzle":"Nozzle shell",
    }

    pts={k:(a["uv"][0]*im.width+ox,a["uv"][1]*im.height+oy) for k,a in anchors.items()}

    overlay=Image.new("RGBA",(W*S,H*S),(0,0,0,0))
    d=ImageDraw.Draw(overlay)

    def line(points,fill,width):
        d.line([(x*S,y*S) for x,y in points],fill=fill,width=int(width*S),joint="curve")

    def text(x,y,t,size=50,bold=False,anchor="mm",fill="#17212D"):
        d.text((x*S,y*S),t,font=font(size*S,bold),anchor=anchor,fill=fill)

    def dot(p,c):
        x,y=p
        for r,col in [(17,"#17212D"),(12,c),(5,"#FFFFFF")]:
            d.ellipse(((x-r)*S,(y-r)*S,(x+r)*S,(y+r)*S),fill=col)

    text(150,125,title,size=104,bold=True,anchor="lm")
    text(153,245,spec,size=57,anchor="lm",fill="#465363")
    line([(150,320),(3450,320)],"#D5DCE3",3)

    def place(keys,is_top):
        keys=sorted(keys,key=lambda k:pts[k][0])
        n=len(keys)
        left,right=265,3335
        for i,k in enumerate(keys):
            x=left+(right-left)*i/(n-1)
            y=420 if is_top else 2780
            # Stagger label rows slightly to give neighboring text more room.
            if n>8:
                y += (-0 if i%2==0 else -0)
            start=(x,y+(65 if is_top else -65))
            elbow=(x,530 if is_top else 2680)
            p=pts[k]
            line([start,elbow,p],"#FFFFFF",12)
            line([start,elbow,p],"#263442",4)
            dot(p,anchors[k]["color"])
            # Split long labels onto two centered lines.
            words=labels[k]
            parts=[words]
            maxw=(right-left)/(n-1)-18
            if d.textlength(words,font=font(48*S,True))/S > maxw:
                ws=words.split()
                best=None
                for j in range(1,len(ws)):
                    a,b=" ".join(ws[:j])," ".join(ws[j:])
                    m=max(d.textlength(a,font=font(48*S,True)),d.textlength(b,font=font(48*S,True)))
                    if best is None or m<best[0]: best=(m,[a,b])
                if best: parts=best[1]
            if len(parts)==1:
                text(x,y,parts[0],48,True)
            else:
                text(x,y-27,parts[0],48,True)
                text(x,y+27,parts[1],48,True)

    # The top leader starts should be below two-line labels.
    place(top,True)
    place(bottom,False)

    foot=3025
    text(150,foot,"180° longitudinal cutaway",size=43,anchor="lm",fill="#465363")
    text(3450,foot,"Inlet",size=43,anchor="rm",fill="#465363")
    # overwrite footer flow indicator below
    # Use a clean flow arrow at the lower right.
    d.rectangle((2900*S,(foot-40)*S,3500*S,(foot+40)*S),fill=(255,255,255,255))
    text(2700,foot,"Inlet",size=43,anchor="rm",fill="#465363")
    line([(2730,foot),(3130,foot)],"#465363",5)
    d.polygon([(3130*S,(foot-15)*S),(3160*S,foot*S),(3130*S,(foot+15)*S)],fill="#465363")
    text(3190,foot,"Exhaust",size=43,anchor="lm",fill="#465363")

    # Draw overlay after engine image.
    canvas.paste(im,(ox,oy))
    overlay=overlay.resize((W,H),Image.Resampling.LANCZOS)
    canvas=Image.alpha_composite(canvas.convert("RGBA"),overlay).convert("RGB")
    save(canvas,"cutaway_github.png")

    # Crop excess white space from the unlabeled version, retaining a margin.
    box=im.convert("L").point(lambda p:255 if p<250 else 0).getbbox()
    if box:
        cropped=im.crop(box)
    else:
        cropped=im
    cw=3200
    ch=int(cropped.height*(3040/cropped.width))+160
    plain=Image.new("RGB",(cw,ch),"white")
    cr=cropped.resize((3040,ch-160),Image.Resampling.LANCZOS)
    plain.paste(cr,(80,80))
    save(plain,"cutaway_github_unlabeled.png")
    save(canvas,"hd_full_engine_cutaway.png")
    save(plain,"hd_full_engine_cutaway_clean.png")

def titled(panels,title,subtitle,name,legend):
    if len(panels)==1:
        im,_=panels[0]
        W=3200
        img=im
        H=img.height+390
        out=Image.new("RGB",(W,H),"white")
        out.paste(img,(0,270))
        d=ImageDraw.Draw(out)
    else:
        W=4000
        panels2=[]
        for im,label in panels:
            # Keep each panel at its rendered width so the final image exceeds 3000 px.
            panels2.append((im,label))
        # Two panels side by side; scale panel content only if necessary.
        pw=2000
        ph=int(panels[0][0].height*pw/panels[0][0].width)
        H=ph+470
        out=Image.new("RGB",(W,H),"white")
        d=ImageDraw.Draw(out)
        for i,(im,label) in enumerate(panels2):
            # Crop to content and fit into panel to maximize detail.
            box=im.convert("L").point(lambda p:255 if p<250 else 0).getbbox()
            crop=im.crop(box) if box else im
            scale=min((pw-100)/crop.width,(ph-60)/crop.height)
            crop=crop.resize((int(crop.width*scale),int(crop.height*scale)),Image.Resampling.LANCZOS)
            out.paste(crop,(i*pw+(pw-crop.width)//2,330+(ph-crop.height)//2))
            d.text((i*pw+pw/2,H-190),label,font=font(54,True),anchor="mm",fill="#17212D")

    d=ImageDraw.Draw(out)
    d.text((130,105),title,font=font(94,True),anchor="lm",fill="#17212D")
    d.text((133,205),subtitle,font=font(49),anchor="lm",fill="#465363")
    d.line((130,265,W-130,265),fill="#D5DCE3",width=3)

    # Legend along bottom.
    lf=font(43)
    widths=[70+d.textlength(t,font=lf)+65 for t,c in legend]
    x=(W-sum(widths))/2
    y=H-85
    for (t,c),w in zip(legend,widths):
        d.rounded_rectangle((x,y-19,x+38,y+19),radius=6,fill=c)
        d.text((x+54,y),t,font=lf,anchor="lm",fill="#263442")
        x+=w
    save(out,name)

if exists("full"):
    composite_full()
def gallery(panels, title, subtitle, name, legend, cols=None):
    cols=cols or len(panels)
    rows=(len(panels)+cols-1)//cols
    W=3600 if cols<=2 else 4500
    cw=W//cols
    ch=2250 if cols==2 else 1950
    if rows>1: ch=1600
    top=300
    H=top+rows*ch+150
    out=Image.new("RGB",(W,H),"white")
    d=ImageDraw.Draw(out)
    d.text((130,105),title,font=font(94,True),anchor="lm",fill="#17212D")
    d.text((133,205),subtitle,font=font(49),anchor="lm",fill="#465363")
    d.line((130,265,W-130,265),fill="#D5DCE3",width=3)
    for i,(im,label) in enumerate(panels):
        row,col=divmod(i,cols)
        mask=im.convert("L").point(lambda p:255 if p<250 else 0)
        box=mask.getbbox()
        crop=im.crop(box) if box else im
        scale=min((cw-120)/crop.width,(ch-200)/crop.height)
        crop=crop.resize((round(crop.width*scale),round(crop.height*scale)),Image.Resampling.LANCZOS)
        x=col*cw+(cw-crop.width)//2
        y=top+row*ch+(ch-140-crop.height)//2
        out.paste(crop,(x,y))
        d.text((col*cw+cw/2,top+(row+1)*ch-75),label,font=font(54,True),anchor="mm",fill="#17212D")
    lf=font(43)
    widths=[70+d.textlength(t,font=lf)+65 for t,c in legend]
    x=(W-sum(widths))/2
    y=H-75
    for (t,c),w in zip(legend,widths):
        d.rounded_rectangle((x,y-19,x+38,y+19),radius=6,fill=c)
        d.text((x+54,y),t,font=lf,anchor="lm",fill="#263442")
        x+=w
    save(out,name)

if exists("nozzle") and exists("liner") and exists("nozzle_outer"):
    gallery([(load("nozzle_outer"),"Outer shell and ejector slots"),
             (load("nozzle"),"Longitudinal cutaway"),
             (load("liner"),"Separate perforated liner")],
      "Exit nozzle and perforated cooling liner",
      "0.8 mm liner  |  1.5 mm cooling gap  |  340 holes Ø1.5 mm  |  12 ambient-air inlet slots",
      "hd_nozzle_liner_closeup.png",
      [("Outer nozzle shell","#B94B42"),("Perforated liner","#16A6B6"),("Tail cone","#E0BC43")])
    titled([(load("liner"),"")],"Perforated nozzle liner",
      "Separate part  |  Exit diameter 40.4 mm  |  Four integral standoff ribs",
      "nozzle_liner_alone.png",[("Perforated liner","#16A6B6")])
    titled([(load("nozzle"),"")],"Nozzle section",
      "Ambient air enters through slots behind the flange and exits around the jet",
      "nozzle_liner_section.png",
      [("Outer nozzle shell","#B94B42"),("Perforated liner","#16A6B6"),("Tail cone","#E0BC43")])

if exists("turbine_ngv") and exists("turbine_rotor"):
    gallery([(load("turbine_ngv"),"NGV ring — 25 vanes, inlet side"),
             (load("turbine_rotor"),"Turbine wheel — 27 blades, exit side")],
      "Turbine stage",
      "Nozzle guide vanes and axial turbine wheel  |  Separate views to show both sets of blades",
      "hd_turbine_stage_closeup.png",
      [("Nozzle guide vane ring","#E5C52C"),("Turbine wheel","#D94C43")])

if exists("compressor") and exists("diffuser"):
    gallery([(load("compressor"),"Impeller inside the inlet shroud"),
             (load("diffuser"),"Diffuser ring A and common backplate")],
      "Compressor inlet and diffuser",
      "66 mm compressor impeller  |  6 main blades + 6 splitters  |  15 diffuser vanes",
      "hd_compressor_inlet_closeup.png",
      [("Inlet cover","#7564B8"),("Impeller","#2674C8"),("Diffuser ring A","#83B83E"),
       ("Common backplate","#16866B"),("Starter mount","#4B4190")])
if exists("combustor"):
    titled([(load("combustor"),"")],"Annular combustor section",
      "Combustor liner, six vaporizer sticks, fuel manifold and bearing support",
      "hd_combustor_section.png",
      [("Combustor liner","#E58A32"),("Vaporizer sticks","#F2C230"),("Fuel manifold","#D83B78"),
       ("Glow plug boss","#E32636"),("Bearing tunnel","#527C91"),("Shaft","#343D4A"),("Bearings","#A33CC2")])
