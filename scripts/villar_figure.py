"""Compare reported sand depths with the independent calibration replay."""
import argparse
from hashlib import sha256
import json
import subprocess
from xml.etree import ElementTree as ET

from kerne_plate import label, line, node, INK, SOFT, SEA, RED, TEAL, PAPER, SAND
from villar import OUT, ROOT, INPUT, PHASE

PNG = ROOT/"plates/villar/cores.png"


def picture(doc):
    chart = ET.Element("svg", {"xmlns":"http://www.w3.org/2000/svg","width":"1450","height":"925",
                              "font-family":"Helvetica Neue, Arial, sans-serif"})
    node(chart,"title").text = "Cerro del Villar: two holes and two clocks"
    def text(x,y,s,size=18,color=INK,bold=False,anchor="start"):
        label(chart,x,y,s,size,color,bold,anchor)
    def box(x,y,w,h,fill):
        node(chart,"rect",x=x,y=y,width=w,height=h,fill=fill)
    box(0,0,1450,925,PAPER)
    text(55,51,"GUADALHORCE ESTUARY    /    MALAGA     •     2019 CORES",17,TEAL,True)
    text(55,110,"The sand and the dates come from different holes",44,INK,True)
    text(55,153,"The two collars are about 20 m apart. Depth below one ground surface is not an elevation at the other.",21,SOFT)
    line(chart,55,190,1390,190,INK)
    text(55,235,"01    MAL-CV-1   /   PROPOSED E1",19,TEAL,True)
    text(660,235,"02    MAL-CV-2   /   TWO CHARCOAL SAMPLES",19,TEAL,True)
    line(chart,610,215,610,725,SOFT,1)
    box(147,297,100,392,SEA)
    for z in range(50,106,10):
        y=297+6*(z-45)
        text(127,y+6,str(z),16,SOFT,False,"end")
        line(chart,137,y,147,y,INK)
    text(147,281,"Depth (cm)",16,SOFT)
    for lo,hi in doc["core"]["intervalsCm"]:
        box(147,297+6*(lo-45),100,6*(hi-lo),SAND)
    for z,y,title in [(54,305,"Brick fragment · 54 cm"),(55,345,"Glass · 55 cm")]:
        pos=297+6*(z-45)
        node(chart,"circle",cx=205,cy=pos,r=3,fill=RED)
        line(chart,210,pos,302,y-4,RED,1)
        text(315,y,title,18,RED,True)
    text(285,390,"Upper sand: 53–58 cm",18,INK,True)
    text(285,426,"7 cm between packages",17,SOFT)
    text(285,521,"Lower package: 65–102 cm",18,INK,True)
    text(285,552,"Includes finer interbeds.",17,SOFT)
    text(285,625,"No direct age for E1.",20,TEAL,True)
    text(285,654,"No secure object association.",17,SOFT)
    text(660,280,"Calibrated years before 1950   ·   Older to the right   →",17,SOFT)
    for index,(code,row) in enumerate(doc["dates"].items()):
        res=row["runs"][0]
        y=377+index*202
        top,base=row["cm"]
        title="Charcoal" if index==0 else "Wood / charcoal"
        text(660,y-52,f"{code}    {title}    ·    {top}–{base} cm depth",20,INK,True)
        floor=(3975,6200)[index]
        scale=(3.53,5.75)[index]
        for offset,intervals,color in [(0,res["hpdCalBP"],TEAL),(41,[row["printedCalBP"]],RED)]:
            for lo,hi in intervals:
                x=678+(lo-floor)*scale
                box(x,y+offset,(hi-lo)*scale,10,color)
                text(x+(hi-lo)*scale/2,y+offset-8,f"{lo:.0f}–{hi:.0f}",16,color,True,"middle")
        text(660,y+85,f'Printed window covers {res["printedMass"]:.1%} of the replay distribution.',18,SOFT)
    text(660,705,"IntCal20 replay · 95.45% set",18,TEAL,True)
    text(1050,705,"Published interval",18,RED,True)
    line(chart,55,743,1390,743,INK)
    text(55,788,"The additional ranges change the dating of the samples. They do not date the flood.",25,INK,True)
    text(55,829,"Separate calendar scales. Boundaries rounded to years. Neither sample is from the excavated marine layer in Corte 5.",18,SOFT)
    text(55,880,"Álvarez-Martí-Aguilar et al. 2022, pp. 190–195    /    IntCal20 terrestrial curve    /    Recalculation and interpretation: villar.md",16,TEAL,True)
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
