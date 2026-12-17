"""Show dating clues and the unresolved passage between two occupation records."""
import argparse
from hashlib import sha256
import json
import subprocess
from xml.etree import ElementTree as ET

from kerne_plate import label, line, node, INK, SOFT, SEA, RED, TEAL, PAPER, SAND
from velez import OUT, ROOT, INPUT

PNG = ROOT/"plates/velez/landing.png"


def picture(doc):
    chart = ET.Element("svg", {"xmlns":"http://www.w3.org/2000/svg","width":"1450","height":"925",
                              "font-family":"Helvetica Neue, Arial, sans-serif"})
    node(chart,"title").text = "Lower Vélez: ceramics from opposite banks, not a date of closure"
    def text(x,y,s,size=18,color=INK,bold=False,anchor="start"):
        label(chart,x,y,s,size,color,bold,anchor)
    def box(x,y,w,h,fill):
        node(chart,"rect",x=x,y=y,width=w,height=h,fill=fill)
    box(0,0,1450,925,PAPER)
    text(55,50,"LOWER VÉLEZ     /     TWO BANKS, TWO EXCAVATIONS",17,TEAL,True)
    text(53,110,"When the landing fell out of use, did trade stop?",43,INK,True)
    text(55,151,"The finds date the pottery. They do not tell us when sediment sealed the paving or when a ship last crossed the bar.",21,SOFT)
    line(chart,55,184,1390,184,INK)
    x = lambda year: 490+2.55*(650-year)
    for year in range(650,299,-50):
        text(x(year),226,str(year),18,SOFT,True,"middle")
        line(chart,x(year),244,x(year),655,"#d4d7cc",1)
    text(55,226,"OBJECT DATES  /  BCE",16,SOFT,True)
    text(55,282,"Toscanos   ·   west",25,INK,True)
    text(55,319,"Trench 44, last platform phase",19,SOFT)
    text(55,349,"Chian jar, Attic jar, Corinthian cup",18,SOFT)
    text(55,376,"CIG 2683 / 2684 / 2685",16,TEAL,True)
    dots = doc["catalogue"]
    def bar(bank,ident,y,colour):
        span, = [k for k,ids in dots[bank]["BCE"].items() if ident in ids]
        a,b = map(int,span.split("-"))
        box(x(a),y-13,x(b)-x(a),26,colour)
        text(x(b)+12,y+6,span.replace("-","–"),17,colour,True)
    bar("west",2683,339,TEAL)
    line(chart,55,409,1388,409,"#a4b8b2",1)
    text(55,453,"Cerro del Mar   ·   east",25,INK,True)
    text(55,486,"Cuts 9–10, later of two early phases",19,SOFT)
    text(55,542,"Mixing bowl wall   /   CIG 1985",19,SOFT)
    text(55,615,"Drinking cup base   /   CIG 1984",19,SOFT)
    bar("east",1985,536,RED)
    bar("east",1984,609,RED)
    text(55,710,"The two east-bank ranges meet at 400 BCE. That is not a date for the deposit.",25,INK,True)
    text(55,749,"Different vessels can be discarded together long after manufacture. Overland delivery or a new berth could also explain the finds.",20,SOFT)
    box(55,783,1332,66,SEA)
    text(78,824,"Still missing: a dated section across the entrance, with water level and vessel draft on the same scale.",21,TEAL,True)
    text(55,887,"Iberia Graeca, records above   •   Arteaga, pp. 124, 145–146, figs. 4–5   •   Sarmentero Ortiz, p. 65, fig. 3.1.9   •   See velez.md for limits.",16,SOFT)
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
