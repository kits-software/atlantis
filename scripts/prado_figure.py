"""Plot measured record conflicts, not an archaeological location or tsunami reconstruction."""
import argparse
from hashlib import sha256
import json
import subprocess
from xml.etree import ElementTree as ET

from kerne_plate import label, line, node, INK, SOFT, SEA, RED, TEAL, PAPER, SAND
from prado import OUT, INPUT, ROOT

PLATE = ROOT/"plates/prado"


def picture(doc):
    fig = json.loads(INPUT.read_bytes())["figure5"]
    chart = ET.Element("svg", {"xmlns":"http://www.w3.org/2000/svg","width":"1420","height":"880",
                               "font-family":"Helvetica Neue, Arial, sans-serif"})
    node(chart,"title").text = "Guadarranque: two registers disagree, two beds must stay distinct"
    def text(x,y,s,size=18,color=INK,bold=False,anchor="start"):
        label(chart,x,y,s,size,color,bold,anchor)
    def box(x,y,w,h,fill):
        node(chart,"rect",x=x,y=y,width=w,height=h,fill=fill)
    box(0,0,1420,880,PAPER)
    text(55,47,"STRAIT OF GIBRALTAR    /    GUADARRANQUE    •    SOURCE CHECK",17,TEAL,True)
    text(53,106,"Which record belongs to which core?",46,INK,True)
    text(55,150,"The survey tables disagree. The deeper marine trace is reported in S-2, not in the old settlement’s S-7.",23,SOFT)
    line(chart,55,180,1365,180,INK)
    line(chart,747,214,747,772,"#bac8c5")
    text(55,233,"01   /   Two versions of S-7",27,INK,True)
    text(55,271,"Separation of S-1 and S-7 in each published table",19,SOFT)
    survey = doc["survey"]
    xx = lambda n: 74+n*0.398
    for m in (0,500,1000,1500):
        line(chart,xx(m),322,xx(m),534,"#cedad7",1)
        text(xx(m),312,f"{m:,} m",15,SOFT,False,"middle")
    for n,(name,key,col) in enumerate([("2008 campaign table","WGS84",RED),("Thesis, fig. 36","thesisGrid",TEAL)]):
        y = 366+n*102
        length = survey[key]["distance12_23_17M"][2]
        text(86,y-7,name,17,INK,True)
        box(74,y+7,xx(length)-74,15,col)
        text(xx(length)+10,y+22,f"{length:,.0f} m",16,col,True)
    text(55,570,"Could a renumbering explain it?",22,INK,True)
    text(55,610,"40,320 assignments tested per datum.",20,SOFT)
    miss = survey["ED50"]["bestMaximumPairErrorM"]
    text(55,646,f"Even the best has a {miss/1000:.2f} km pairwise mismatch.",20,RED,True)
    text(55,698,"Both later plans agree closely with the thesis for S-1–6.",18,SOFT)
    text(55,730,"They do not locate S-7 or S-8.",18,SOFT)
    text(790,233,"02   /   Core S-2 in the 2015 paper",27,INK,True)
    text(790,271,"Elevation relative to the paper’s sea-level reference",19,SOFT)
    yy = lambda z: 495-z*66
    for z in range(-3,3):
        line(chart,851,yy(z),966,yy(z),"#97acae",1)
        text(841,yy(z)+6,("0 m" if z==0 else f"{z:+} m"),16,SOFT,False,"end")
    top,base = fig["collarsM"][1],fig["baseM"]
    box(866,yy(top),66,yy(base)-yy(top),SAND)
    box(866,yy(top),66,yy(1.21)-yy(top),"#bcb7ae")
    box(866,yy(1.21),66,yy(.91)-yy(1.21),SEA)
    box(866,yy(-1.99),66,yy(-2.20)-yy(-1.99),"#82765f")
    hi,low = fig["ue203TopM"],fig["ue203BottomM"]
    box(866,yy(hi),66,yy(low)-yy(hi),TEAL)
    deep = fig["ue209bTextM"]
    line(chart,860,yy(deep),972,yy(deep),RED,3,stroke_dasharray="6 4")
    line(chart,931,yy(hi),973,yy(hi),TEAL,2)
    text(980,332,"Core head  +2.71 m",19,INK,True)
    text(980,367,"Recent fill above the sequence",17,SOFT)
    text(980,464,"UE 203   /   +0.31 to +0.14 m",20,TEAL,True)
    text(980,495,"Upper event candidate",18)
    text(980,521,"Tentative Roman comparison",17,SOFT)
    text(980,599,"UE 209b   /   about −1.71 m",20,RED,True)
    text(980,630,"Punic amphora fragment reported",18)
    text(980,656,"Text only; thickness not given",17,SOFT)
    text(980,700,"Core base  −3.29 m",19,INK,True)
    text(790,757,"The 2.02 m top-to-point gap is not a time interval.",18,RED,True)
    line(chart,55,790,1365,790,INK)
    text(55,825,"Sources: AAA 2008, p. 335; Jiménez Vialás, fig. 36; AAA 2011, fig. 9; Arteaga, Blánquez & Roldán 2015, figs. 3, 5 and §5.2.2.",16,SOFT)
    text(55,854,"Calculated distances and simplified section. No direct event age or connection to a settlement floor. Not a location map.",16,SOFT)
    return ET.tostring(chart,encoding="utf-8")


def render(check=False):
    data = json.loads(OUT.read_bytes())
    if data["inputSha256"]!=sha256(INPUT.read_bytes()).hexdigest():
        raise ValueError("Check prerequisites")
    svg = picture(data)
    png = subprocess.run(["rsvg-convert"],input=svg,capture_output=True,check=True).stdout
    PLATE.mkdir(exist_ok=True,parents=True)
    path = PLATE/"cores.png"
    if check:
        if path.read_bytes()!=png:
            raise ValueError("Recheck rendered comparison")
    else:
        path.write_bytes(png)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--check",action="store_true")
    render(p.parse_args().check)
