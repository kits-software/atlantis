"""Show closed-set assignments and the out-of-region control."""
import argparse
from hashlib import sha256
import json
import subprocess
from xml.etree import ElementTree as ET

from kerne_plate import label, line, node, INK, SOFT, SEA, RED, TEAL, PAPER, SAND
from attica import OUT, ROOT, INPUT, PHASE

PNG = ROOT/"plates/attica/jars.png"


def picture(doc):
    chart = ET.Element("svg", {"xmlns":"http://www.w3.org/2000/svg","width":"1450","height":"925",
                              "font-family":"Helvetica Neue, Arial, sans-serif"})
    node(chart,"title").text = "Five early Corinth samples and the two-region test"
    def text(x,y,s,size=18,color=INK,bold=False,anchor="start"):
        label(chart,x,y,s,size,color,bold,anchor)
    def box(x,y,w,h,fill):
        node(chart,"rect",x=x,y=y,width=w,height=h,fill=fill)
    box(0,0,1450,925,PAPER)
    text(55,51,"CORINTH    /    EARLY PHASE, ABOUT 470–460 BCE     •     CERAMIC COMPOSITION",17,TEAL,True)
    text(55,110,"What if the right workshop is missing?",44,INK,True)
    text(55,151,"A forced choice between Cádiz Bay and Málaga gets 36 of 37 reference samples right with each production site held out.",21,SOFT)
    text(55,183,"It also gives a Cádiz answer for a jar assigned to western Sicily. No Athens find is in this measurement set.",21,SOFT)
    line(chart,55,212,1392,212,INK)
    text(55,260,"SAMPLE  /  PUBLISHED GROUP",16,SOFT,True)
    text(555,260,"CLOSER TO CÁDIZ",16,TEAL,True,"middle")
    text(927,260,"CLOSER TO MÁLAGA",16,SOFT,True,"middle")
    text(1277,260,"CÁDIZ VOTES",16,SOFT,True,"middle")
    text(1277,284,"leave out one site",15,SOFT,False,"middle")
    data = json.loads((PHASE/"attica-chemistry.json").read_bytes())
    for i,ident in enumerate(["PAB 18/43","PAB 18/44","PAB 18/149","PAB 18/157","CPA-31"]):
        y = 329+75*i
        _,cad,mal = data["simpleLog"]["comparisons"][ident]
        delta=cad-mal
        v=data["withoutOneWorkshop"]["nearerCadiz"][ident]
        fg=data["publishedFabric"][ident]
        colour=RED if ident.endswith("157") else TEAL if delta<0 else SOFT
        if ident.endswith("157"):
            box(49,y-31,1345,63,"#f8e9df")
            fg += " · W. Sicily"
        text(55,y+7,ident,21,INK,True)
        text(202,y+6,fg,17,colour)
        dest=740+delta*216
        box(min(740,dest),y-9,max(abs(delta)*216,2),18,colour)
        text(dest+(-11 if delta<0 else 11),y+6,f"{abs(delta):.3f}",17,colour,True,"end" if delta<0 else "start")
        text(1277,y+6,f"{v} / 13",20,colour,True,"middle")
    line(chart,740,280,740,672,INK,1)
    line(chart,55,698,1392,698,INK)
    text(55,744,"The Sicilian control is nearly tied. Its result flips when particular workshops are withheld.",24,INK,True)
    text(55,787,"Bars: difference between the two log-chemistry distances, in the direction of the nearer reference. Votes are sensitivity checks,",18,SOFT)
    text(55,816,"not probabilities. The study also used thin sections and broader comparisons. This test does not replace its classifications.",18,SOFT)
    text(55,879,"Fantuzzi et al. 2020, electronic supplements 1–2 and first-phase discussion   /   20 analytes   /   See attica.md",16,TEAL,True)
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
