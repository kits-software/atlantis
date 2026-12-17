"""Display the tidal timing control alongside the marine-carbon sensitivity."""
import argparse
from hashlib import sha256
import json
import subprocess
from xml.etree import ElementTree as ET

from kerne_plate import label, line, node, INK, SOFT, SEA, RED, TEAL, PAPER, SAND
from wells import OUT, ROOT, INPUT, PHASE

PNG = ROOT/"plates/wells/water.png"


def picture(doc):
    chart = ET.Element("svg", {"xmlns":"http://www.w3.org/2000/svg","width":"1450","height":"925",
                              "font-family":"Helvetica Neue, Arial, sans-serif"})
    node(chart,"title").text = "Separate time of observation from date of death"
    def text(x,y,s,size=18,color=INK,bold=False,anchor="start"):
        label(chart,x,y,s,size,color,bold,anchor)
    def box(x,y,w,h,fill):
        node(chart,"rect",x=x,y=y,width=w,height=h,fill=fill)
    box(0,0,1450,925,PAPER)
    text(55,51,"GADES    /    TWO WATER TESTS      •      MODERN TIMING AND ANCIENT MATERIAL",17,TEAL,True)
    text(55,107,"When does a well look older, or the tide run backwards?",40,INK,True)
    text(55,151,"One test changes the hour of observation. The other changes the source of carbon in dated bone.",21,SOFT)
    line(chart,55,184,1392,184,INK)
    line(chart,704,214,704,705,SOFT,1)
    text(55,234,"01    SANCTI PETRI    /    2026 TIDE TABLES",18,TEAL,True)
    text(55,280,"How often is the sea falling?",27,INK,True)
    text(55,320,"65 dates within two calendar days of a full moon.",19,SOFT)
    c=doc["timing"]["stations"]["petri"]["clockHours"]
    for i,h in enumerate([0,3,6,9,12,15,18]):
        y=365+i*45
        row=c[str(h)]["phases"]["llena"]
        n=row["phase"].get("ebb",0)
        text(55,y+6,f"{h:02d}:00",18)
        box(137,y-9,392,17,SEA)
        box(137,y-9,392*n/65,17,TEAL)
        text(550,y+7,f"{n} / 65",18,INK,True)
    text(55,692,"Local mean solar time. Falling does not mean low.",18,SOFT)
    text(750,234,"02    SAN SEVERIANO    /    WELLS 3 AND 4",18,TEAL,True)
    text(750,280,"How much falls before 347 BCE?",27,INK,True)
    text(750,320,"Each point uses one assumed marine carbon share.",19,SOFT)
    dates=doc["dates"]
    sims=[r for r in dates["marineStress"] if r["offset"]==-216 and r["curveCorrelation"]==0]
    for x,f in zip([923,1047,1171,1295],[0,.1,.25,.5]):
        text(x,379,f"{f:.0%}",17,SOFT,True,"middle")
    for j,(key,age) in enumerate([("CNA-5022.1.1",2330),("Beta-591067",2320),("Beta-591064",2280)]):
        y=436+74*j
        text(750,y+7,f"{age} BP",20,INK,True)
        values=[dates["air"]["IntCal20"][key]["pre347"]]+[r["pre347ByLabAge"][str(age)] for r in sims]
        for x,v in zip([923,1047,1171,1295],values):
            box(x-53,y-23,106,47,SEA)
            box(x-53,y+19,106*v,5,RED)
            text(x,y+6,f"{v:.1%}",20,INK,True,"middle")
    text(750,653,"The two 2280 ± 30 BP animals have identical results.",18,SOFT)
    text(750,685,"No diet measured here. Regional offset: −216 ± 38 years.",18,SOFT)
    line(chart,55,735,1392,735,INK)
    text(55,782,"Neither a clock coincidence nor a bone date identifies a drowned city.",26,INK,True)
    text(55,824,"Left: predictions, not ancient observations. Right: probability for dated carbon under each model, not the age of well construction.",18,SOFT)
    text(55,878,"IHM and IGN 2026    /    Niveau-de-Villedary et al., Memoria pp. 29, 74–77    /    IntCal20 + Marine20    /    Soares and Valério 2025",16,TEAL,True)
    return ET.tostring(chart)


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
