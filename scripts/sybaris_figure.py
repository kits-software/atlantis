"""Compare material age with a historical date without assigning a flood."""
import argparse
from hashlib import sha256
import json
import subprocess
from xml.etree import ElementTree as ET

from kerne_plate import label, line, node, INK, SOFT, SEA, RED, TEAL, PAPER, SAND
from sybaris import OUT, INPUT, ROOT

PLATE = ROOT/"plates/sybaris"


def picture(doc):
    chart = ET.Element("svg", {"xmlns":"http://www.w3.org/2000/svg","width":"1420","height":"820",
                              "font-family":"Helvetica Neue, Arial, sans-serif"})
    node(chart,"title").text = "Sybaris: What did the laboratory date?"
    def text(x,y,s,size=18,color=INK,bold=False,anchor="start"):
        label(chart,x,y,s,size,color,bold,anchor)
    def box(x,y,w,h,fill):
        node(chart,"rect",x=x,y=y,width=w,height=h,fill=fill)
    box(0,0,1420,820,PAPER)
    text(55,51,"MAGNA GRAECIA     /     SYBARIS     •     DATING THE LOSS",17,TEAL,True)
    text(53,110,"The tree, the charcoal and the fall of Sybaris",45,INK,True)
    text(55,151,"Both samples can predate the conquest. Neither directly dates the sediment that covered the city.",23,SOFT)
    line(chart,55,183,1365,183,INK)
    x = lambda bce: 387+(1000-bce)*1.07
    for yr in range(1000,99,-100):
        if yr==500:
            continue
        line(chart,x(yr),260,x(yr),480,"#d4dfdb",1)
        text(x(yr),242,str(yr),17,SOFT,False,"middle")
    text(55,242,"Calendar years BCE",18,SOFT,True)
    text(x(510),242,"510",18,RED,True,"middle")
    for i,(key,title,material) in enumerate([
        ("D1_22_charcoal","Stombi   /   D1","Charcoal in basal soil"),
        ("D3_29_wood","Casa Bianca   /   D3","Tamarisk trunk, Ly-879")]):
        y=310+112*i
        text(55,y-5,title,23,INK,True)
        text(55,y+25,material,19,SOFT)
        for a,b in doc["ages"][key]["calBPEdges"]:
            box(x(b-1949),y-9,x(a-1949)-x(b-1949),18,TEAL)
    line(chart,x(510),255,x(510),486,RED,2)
    text(x(510),515,"Traditional date of conquest",18,RED,True,"middle")
    line(chart,55,548,1365,548,INK)
    text(55,595,"The same tree has three different numbers",26,INK,True)
    for i,(number,title) in enumerate([("2,330 ± 120","Laboratory result, ¹⁴C years BP"),
        ("2,395 ± 99","2011 calibrated summary, cal BP"),("2,670","Assumed age for a model, cal BP")]):
        colour = RED if i==2 else TEAL
        text(55+450*i,650,number,33,colour,True)
        text(55+450*i,683,title,19,SOFT)
    line(chart,55,724,1365,724,INK)
    text(55,757,"Bars: IntCal20 95.45% highest-density intervals for carbon in the materials. Gaps below one pixel cannot be resolved here.",17,SOFT)
    text(55,789,"Sources: Evin et al. (1976), pp. 60, 67–68; Cucci (2005), fig. 7; Ferranti et al. (2011), table 2. Conditional recalculation, not an event model.",16,SOFT)
    return ET.tostring(chart,encoding="utf-8")


def render(check=False):
    data = json.loads(OUT.read_bytes())
    if data["inputSha256"]!=sha256(INPUT.read_bytes()).hexdigest():
        raise ValueError("Check prerequisites")
    svg = picture(data)
    png = subprocess.run(["rsvg-convert"],input=svg,capture_output=True,check=True).stdout
    PLATE.mkdir(exist_ok=True,parents=True)
    path = PLATE/"ages.png"
    if check:
        if path.read_bytes()!=png:
            raise ValueError("Recheck rendered comparison")
    else:
        path.write_bytes(png)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--check",action="store_true")
    render(p.parse_args().check)
