"""Plot measured record positions and the alternative sample-age models."""
import argparse
import json
import subprocess
from xml.etree import ElementTree as ET

from kerne_plate import label, line, node, INK, SOFT, SEA, RED, TEAL, PAPER, SAND
from euboea import OUT, ROOT, INPUT
import euboea_ages as a

PNG = ROOT/"plates/euboea/section.png"


def picture(doc,ages):
    chart = ET.Element("svg", {"xmlns":"http://www.w3.org/2000/svg","width":"1450","height":"960",
                              "font-family":"Helvetica Neue, Arial, sans-serif"})
    node(chart,"title").text = "Kynos: horizontal separation and conditional radiocarbon ages"
    def text(x,y,s,size=18,color=INK,bold=False,anchor="start"):
        label(chart,x,y,s,size,color,bold,anchor)
    def box(x,y,w,h,fill):
        node(chart,"rect",x=x,y=y,width=w,height=h,fill=fill)
    box(0,0,1450,960,PAPER)
    text(55,49,"GULF OF EUBOEA    /    KYNOS     •     COASTAL SECTION X2",17,TEAL,True)
    text(53,110,"The two dated samples are about 106 metres apart",43,INK,True)
    text(55,152,"A marine shell and a charcoal sample come from opposite ends of the cliff. They do not form one vertical log.",22,SOFT)
    line(chart,55,180,1395,180,INK)

    pos = lambda d: 60+d*11.05
    text(55,219,"01    /    Distance along the exposure    •    south to north",21,INK,True)
    box(60,272,1326,49,SEA)
    box(pos(20),272,pos(100)-pos(20),49,"#eceae5")
    text(720,303,"80 m not shown between the 2001 panels",19,SOFT,True,"middle")
    for d in (0,20,100,120):
        line(chart,pos(d),267,pos(d),328,SOFT,1)
        text(pos(d),352,f"{d} m",17,SOFT,False,"end" if d==120 else "start")
    for d,name,color,align in zip(doc["X2"]["markChainageM"],["T   /   bivalve","B1   /   charcoal"],
                                  [TEAL,RED],["start","end"],strict=True):
        x = pos(d)
        text(x,259,f"{name}   ·   ~{d:.0f} m",18,color,True,align)
        node(chart,"circle",cx=x,cy=297,r=9,fill=color)
    text(55,391,"Positions read from Fig. 3, not GPS fixes. The 1999 drawing includes the intervening section.",18,SOFT)
    line(chart,55,415,1395,415,INK)
    text(55,456,"02    /    When did the shell grow?",22,INK,True)
    x = lambda yr: 436+(yr+800-int(yr>0))*.704
    yrs = [-800,-600,-426,-200,1,200,400,550]
    for year in yrs:
        c = RED if year==-426 else SOFT
        line(chart,x(year),508,x(year),815,RED if year==-426 else "#cedbd8",2 if year==-426 else 1)
        text(x(year),494,str(abs(year))+(" BCE" if year<0 else " CE"),16,c,year==-426,"middle")

    options = [
        ("Marine20   /   no local offset",ages["T"]["raw"]["signed95_45"],TEAL),
        ("Marine20   /   Aegean comparison",ages["T"]["noti"]["signed95_45"],TEAL),
        ("If 320 years were already removed",ages["T"]["undo320"]["signed95_45"],SOFT),
        ("If already equivalent to air carbon",ages["T"]["alreadyAtmospheric"]["signed95_45"],SOFT),
        ("Pottery in A beneath T   /   reported",[[1,200]],RED),
        ("B1 charcoal   /   separate position",ages["B1"]["signed95_45"],INK)]
    for i,(name,spans,c) in enumerate(options):
        y = 539+i*51
        text(55,y+6,name,18,c,True)
        for old,young in spans:
            box(x(old),y-6,max(2,x(young)-x(old)),12,c)
            if young-old>15:
                for yr in (old,young):
                    line(chart,x(yr),y-10,x(yr),y+10,c,2)
    text(55,851,"Bars: 95.45% material-age sets, except the pottery’s reported centuries. The 320-year subtraction is hypothetical.",18,SOFT)
    text(55,887,"If the Roman sherds were sealed below T, that part of the sand deposit cannot date to 426 BCE.",22,RED,True)
    line(chart,55,907,1395,907,INK)
    text(55,938,"Gaki-Papanastassiou et al. (1999), pp. 106–107, 110 and (2001), p. 25   /   Palyvos, p. 28   /   Marine20 and IntCal20",16,SOFT)
    return ET.tostring(chart,encoding="utf-8")


def render(check):
    from hashlib import sha256
    doc,ages = [json.loads(p.read_bytes()) for p in (OUT,a.OUT)]
    if not doc["inputSha256"]==ages["inputSha256"]==sha256(INPUT.read_bytes()).hexdigest():
        raise ValueError("Check prerequisites")
    svg = picture(doc,ages)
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
