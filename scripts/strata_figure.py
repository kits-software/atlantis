"""Compare dated samples; neither a map nor an inferred ancient water level."""
import argparse
from hashlib import sha256
import json
import subprocess
from xml.etree import ElementTree as ET

from kerne_plate import label, line, node, INK, SOFT, SEA, RED, TEAL, PAPER, SAND
from strata import OUT, INPUT, ROOT

PLATE = ROOT/"plates/strata"


def picture(doc):
    rows = {r[0]:r for r in json.loads(INPUT.read_bytes())["assays"]}
    chart = ET.Element("svg", {"xmlns":"http://www.w3.org/2000/svg","width":"1420","height":"870",
                              "font-family":"Helvetica Neue, Arial, sans-serif"})
    node(chart,"title").text = "The dated channel samples fall on either side of the Montilla charcoal"
    def text(x,y,s,size=18,color=INK,bold=False,anchor="start"):
        label(chart,x,y,s,size,color,bold,anchor)
    def box(x,y,w,h,fill):
        node(chart,"rect",x=x,y=y,width=w,height=h,fill=fill)
    box(0,0,1420,870,PAPER)
    text(55,50,"RÍO GUADIARO     /     MONTILLA                                    WATER ACCESS    •    CHRONOLOGY",17,TEAL,True)
    text(53,110,"Was the channel there when people lived at Montilla?",43,INK,True)
    text(55,154,"Four samples from four cores. The measurements date organic material, not the lifetime of a waterway.",23,SOFT)
    line(chart,55,184,1365,184,INK)
    x = lambda year: 408+(year+3000-int(year>0))*0.303
    for yr in range(-3000,1,500):
        line(chart,x(yr),244,x(yr),573,"#c6d4d2",1)
        text(x(yr),227,str(-yr)+" BCE" if yr else "1 CE",16,SOFT,False,"middle")
    for i,(lab,title,colour) in enumerate([
        ("UBA33451","M7   /   Lagoon plant remains",TEAL),
        ("UBA31239","G6   /   Channel sample",TEAL),
        ("UBA31177","M1   /   Possible occupation",RED),
        ("UBA29228","G2   /   Channel sample",TEAL)]):
        a,b = rows[lab][-2:]
        y = 280+i*83
        if lab=="UBA31177":
            box(49,y-34,1314,73,"#f1e5d7")
        text(60,y-2,title,20,colour,True)
        text(60,y+23,lab+"   •   "+str(-a)+"–"+str(-b)+" BCE" if b<0 else lab+"   •   169 BCE–7 CE",17,SOFT)
        box(x(a),y-6,x(b)-x(a),12,colour)
        for t in (a,b):
            line(chart,x(t),y-11,x(t),y+11,colour,2)
    text(55,600,"Bars show the published outer 2σ limits. Probability is uneven and can be split into several intervals.",18,SOFT)
    line(chart,55,626,1365,626,INK)
    gaps = doc["table"]["printedEndpointGapsYears"]
    for i,(val,description) in enumerate([
        (gaps["M7_to_M1"],"M7 plant to M1 charcoal"),
        (gaps["G6_to_M1"],"G6 sample to M1 charcoal"),
        (gaps["M1_to_G2"],"M1 charcoal to G2 sample")]):
        text(55+445*i,686,f"{val:,} years",33,INK,True)
        text(55+445*i,722,description,20,SOFT)
    text(55,774,"These are gaps between sample ranges, not evidence that the channel was dry between dates.",22,RED,True)
    line(chart,55,801,1365,801,INK)
    text(55,838,"Source: May et al. (2023), Geoarchaeology 38, Table 1 and pp. 142, 147, 151–152. No water depth or navigable reach is inferred.",17,SOFT)
    return ET.tostring(chart,encoding="utf-8")


def render(check=False):
    data = json.loads(OUT.read_bytes())
    if data["inputSha256"]!=sha256(INPUT.read_bytes()).hexdigest():
        raise ValueError("Check prerequisites")
    svg = picture(data)
    png = subprocess.run(["rsvg-convert"],input=svg,capture_output=True,check=True).stdout
    PLATE.mkdir(exist_ok=True,parents=True)
    path = PLATE/"comparison.png"
    if check:
        if path.read_bytes()!=png:
            raise ValueError("Recheck rendered comparison")
    else:
        path.write_bytes(png)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--check",action="store_true")
    render(p.parse_args().check)
