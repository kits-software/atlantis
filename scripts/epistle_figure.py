"""Display independent digitization beside the conflicting printed percentages."""
import argparse
from hashlib import sha256
import json
import subprocess
from xml.etree import ElementTree as ET

from kerne_plate import label, line, node, INK, SOFT, RED, TEAL, PAPER, SAND
from epistle import OUT, ROOT, INPUT, PHASE

PNG = ROOT/"plates/epistle/letters.png"


def picture(doc):
    chart = ET.Element("svg", {"xmlns":"http://www.w3.org/2000/svg","width":"1450","height":"925",
                              "font-family":"Helvetica Neue, Arial, sans-serif"})
    node(chart,"title").text = "What was in the deposit with the lead letter?"
    def text(x,y,s,size=18,color=INK,bold=False,anchor="start"):
        label(chart,x,y,s,size,color,bold,anchor)
    def box(x,y,w,h,fill):
        node(chart,"rect",x=x,y=y,width=w,height=h,fill=fill)
    box(0,0,1450,925,PAPER)
    text(55,51,"EMPÚRIES   /   NORTHERN NEAPOLIS     •     CERAMICS    •    FIGURES 5 AND 9b",17,TEAL,True)
    text(55,109,"What was in the deposit with the lead letter?",41,INK,True)
    text(55,152,"A letter in Greek survived beside pottery from several traditions. The deposit need not be the cargo of its author.",21,SOFT)
    line(chart,55,184,1392,184,INK)
    line(chart,704,214,704,709,SOFT,1)
    text(55,230,"01    N-1086    /    44 MINIMUM INDIVIDUALS",18,TEAL,True)
    text(55,277,"Two classified as Punic",29,INK,True)
    text(55,316,"Rim counts inferred from the plotted shares",19,SOFT)
    read = doc["chart"]
    cats = json.loads(INPUT.read_bytes())["categories"]
    row = read["series"]["N-1086"]
    for i,(category,n) in enumerate(zip(cats,row["nearest"],strict=True)):
        y = 365+i*48
        tone = RED if category=="Punic" else TEAL if i==0 else INK
        text(55,y,category,20,tone,True)
        box(262,y-15,350,16,SAND)
        box(262,y-15,350*n/row["n"],16,tone)
        text(648,y,str(n),20,tone,True,"end")
    text(752,230,"02    IBERIAN SHARE    /    THREE DEPOSITS",18,TEAL,True)
    text(752,277,"Two percentages trade places",29,INK,True)
    text(752,316,"The chart and text agree only on the first row.",19,SOFT)
    for x,s in [(752,"DEPOSIT"),(1015,"RIMS"),(1170,"CHART"),(1312,"TEXT")]:
        text(x,369,s,16,SOFT,True)
    prose = json.loads(INPUT.read_bytes())["proseP90"]
    for i,k in enumerate(["N-1033/1090","N-1086","N-1095"]):
        y = 425+i*66
        row = read["series"][k]
        line(chart,752,y-36,1380,y-36,SOFT,1)
        text(752,y,k,22,INK,True)
        text(1015,y,str(row["nearest"][0])+" / "+str(row["n"]),22,INK)
        text(1170,y,str(read["roundedFig9b"][k])+"%",22,TEAL,True)
        text(1312,y,str(prose[k])+"%",22,RED if i else TEAL,True)
    text(752,623,"No whole number out of 44 rounds to 72%.",21,INK,True)
    text(752,660,"No whole number out of 47 rounds to 75%.",21,INK,True)
    box(55,719,1337,112,INK)
    text(81,764,"Nine of ten groups fit whole counts. One pooled layer gives 100 against a listed 99.",24,PAPER,True)
    text(81,804,"These are readings of a published graphic. Neither a Cádiz workshop nor a voyage follows from a Punic classification.",20,PAPER)
    text(55,881,"Delgado Hervás, Ferrer and Santos   /   Zephyrus 85 (2020)   /   pp. 86–87, 90, 93   •   chart digitized at native resolution",17,TEAL,True)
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
