"""Distinguish textual co-occurrence from the measured thermal contrast."""
import argparse
from hashlib import sha256
import json
import subprocess
from xml.etree import ElementTree as ET

from kerne_plate import label, line, node, INK, SOFT, SEA, RED, TEAL, PAPER, SAND
from troad import OUT, ROOT, INPUT, PHASE

PNG = ROOT/"plates/troad/currents.png"


def picture(doc):
    chart = ET.Element("svg", {"xmlns":"http://www.w3.org/2000/svg","width":"1450","height":"925",
                              "font-family":"Helvetica Neue, Arial, sans-serif"})
    node(chart,"title").text = "Do the same waters connect these accounts?"
    def text(x,y,s,size=18,color=INK,bold=False,anchor="start"):
        label(chart,x,y,s,size,color,bold,anchor)
    def box(x,y,w,h,fill):
        node(chart,"rect",x=x,y=y,width=w,height=h,fill=fill)
    box(0,0,1450,925,PAPER)
    text(55,51,"PLATO   /   THE TROJAN PLAIN      •      TEXT AND WATER",17,TEAL,True)
    text(55,109,"What survives when we separate the sources?",41,INK,True)
    text(55,152,"A cluster of words recurs in another story. A large temperature contrast does not recur in the later surveys.",21,SOFT)
    line(chart,55,184,1392,184,INK)
    line(chart,714,214,714,705,SOFT,1)
    text(55,229,"01    WORDS    /    255 GREEK EDITIONS",18,TEAL,True)
    text(55,277,"One text contains all five cues",28,INK,True)
    text(55,318,"Within 1,000 tokens in a single work",20,SOFT)
    raw = (PHASE/"troad-greek.json").read_bytes()
    if doc["greekSha256"]!=sha256(raw).hexdigest():
        raise ValueError("Check Greek replay")
    gr = json.loads(raw)
    for i,(work,name) in enumerate([("004","Phaedo"),("031","Timaeus"),("032","Critias")]):
        x = 340+i*128
        text(x,370,name,18,INK,True,"middle")
        events = gr["events"]["tlg0059.tlg"+work]
        for j,(k,desc) in enumerate([("P","Pillars of Heracles"),("I","Island + mainland"),("H","Hot + cold + water"),("G","Grove"),("M","Mud")]):
            y = 410+48*j
            if i==0:
                text(55,y+6,desc,20,INK,True)
            box(x-58,y-17,116,34,SEA)
            at = next(((e[3] if e[3]==e[4] else e[3]+"–"+e[4]) for e in events if e[0]==k and (work!="004" or e[1]>19000)),None)
            if at:
                box(x-58,y-17,116,34,TEAL)
            text(x,y+6,at or "—",17,PAPER if at else SOFT,True,"middle")
    text(55,658,"First relevant passage shown. The Atlantis sequence",18,SOFT)
    text(55,684,"crosses two dialogues; the Phaedo islands sit in air.",18,SOFT)
    text(763,229,"02    TEMPERATURE    /    PINARBAŞI",18,TEAL,True)
    text(763,277,"One striking winter report",28,INK,True)
    text(763,318,"Published water readings converted to °C",20,SOFT)
    for t in (10,15,20,25,30):
        x = 913+(t-10)*21
        text(x,370,str(t)+"°",17,INK,True,"middle")
        line(chart,x,385,x,615,SAND,2)
    for j,(date,values) in enumerate(doc["water"]["pinarC"].items()):
        tone = RED if j==0 else TEAL
        y = 410+82*j
        text(763,y+6,date,20,INK,True)
        x1 = 913+(min(values)-10)*21
        x2 = 913+(max(values)-10)*21
        line(chart,x1,y,x2,y,tone,6)
        for x in (x1,x2):
            node(chart,"circle",cx=x,cy=y,r=8,fill=tone)
        annotation = (f"{min(values):g} to {max(values):g} °C" if x2!=x1 else "Both 16.7 °C")
        text((x1+x2)/2,y+32,annotation,18,tone,True,"middle")
    text(763,658,"These springs are not at Troy. At the city, one of three",18,SOFT)
    text(763,684,"outlets was dry on all three summer visits in 2001–03.",18,SOFT)
    box(55,719,1337,112,INK)
    text(81,764,"The evidence supports a comparison, not a location.",25,PAPER,True)
    text(81,803,"The word groups were chosen after reading Plato. Different observers may have measured different outlets.",20,PAPER)
    text(55,878,"Phaedo 109b–111d    /    Timaeus 24e–25d    /    Critias 108e–117b     •     Choiseul-Gouffier II, 269    /    Clarke 67–68    /    Virchow 16",16,TEAL,True)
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
