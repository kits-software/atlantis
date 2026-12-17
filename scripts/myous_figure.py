"""Plot Myous local sea-level scenarios against fixed modern-datum bedrock."""
import argparse
from hashlib import sha256
import json
import subprocess
from xml.etree import ElementTree as ET

from kerne_plate import label, line, node, INK, SOFT, SEA, RED, TEAL, PAPER, SAND
from myous import OUT, ROOT, INPUT

PNG = ROOT/"plates/myous/rock.png"


def picture(doc):
    chart = ET.Element("svg", {"xmlns":"http://www.w3.org/2000/svg","width":"1450","height":"925",
                              "font-family":"Helvetica Neue, Arial, sans-serif"})
    node(chart,"title").text = "Myus: old and revised water levels against modern-datum bedrock"
    def text(x,y,s,size=18,color=INK,bold=False,anchor="start"):
        label(chart,x,y,s,size,color,bold,anchor)
    def box(x,y,w,h,fill):
        node(chart,"rect",x=x,y=y,width=w,height=h,fill=fill)
    box(0,0,1450,925,PAPER)
    text(55,51,"IONIA    /    MYUS     •     LANDING-PLACE TEST",17,TEAL,True)
    text(53,110,"How much water could stand above the rock?",44,INK,True)
    text(55,152,"Three cores near the town. The inner hollows differ from the marine-worn slope. None measures a harbour entrance.",22,SOFT)
    line(chart,55,180,1394,180,INK)
    y = lambda z: 293-z*125
    for i,(name,model,colour) in enumerate([
        ("Earlier Classical estimate",doc["sea"]["early"][1][1],TEAL),
        ("Regional curve at 350 BCE",doc["sea"]["model"][2][1],RED)]):
        base = 125+i*672
        text(base,228,name,25,INK,True)
        text(base,259,f"Mean water {model:+.2f} m",20,colour,True)
        box(base,y(model),544,y(-3.2)-y(model),SEA)
        for z in [0,-1,-2,-3]:
            line(chart,base,y(z),base+544,y(z),"#a6bdbb",1)
            text(base-13,y(z)+6,str(z)+" m",16,SOFT,False,"end")
        for j,(core,height) in enumerate([("MYU 2",-.45),("MYU 4",-1.35),("MYU 1",-2.30)]):
            x = base+31+181*j
            box(x,y(height),120,y(-3.2)-y(height),SAND)
            line(chart,x,y(height),x+120,y(height),INK,3)
            text(x+60,y(height)+26,f"{height:.2f} m",18,INK,True,"middle")
            text(x+60,724,core,19,INK,True,"middle")
            text(x+60,751,"inner" if j<2 else "outer edge",17,SOFT,False,"middle")
        line(chart,base,y(model),base+544,y(model),colour,3)
    text(55,808,"Rock sets an upper limit on possible depth. Actual sediment, the inlet sill and local water level could change the result.",20,INK,True)
    line(chart,55,839,1394,839,INK)
    text(55,874,"Heights relative to modern mean sea level. The second water line is read from the solid local curve, not the subsidence-corrected curve.",17,SOFT)
    text(55,903,"Brückner et al. (2002), pp. 15–16 and Fig. 4   /   Müllenhoff, Marburg Yearbook 2004, pp. 223–225 and Fig. 2. Cores are not to horizontal scale.",16,SOFT)
    return ET.tostring(chart,encoding="utf-8")


def render(check):
    doc = json.loads(OUT.read_bytes())
    if doc["inputSha256"]!=sha256(INPUT.read_bytes()).hexdigest():
        raise ValueError("Check prerequisites")
    svg = picture(doc)
    png = subprocess.run(["rsvg-convert"],input=svg,capture_output=True,check=True).stdout
    if check:
        if PNG.read_bytes()!=png:
            raise ValueError("Recheck rendered image")
    else:
        PNG.parent.mkdir(exist_ok=True,parents=True)
        PNG.write_bytes(png)


if __name__=="__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--check",action="store_true")
    render(parser.parse_args().check)
