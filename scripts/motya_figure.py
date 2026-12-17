"""Display public positions and reported depths; do not infer ancient water from colour."""
import argparse
import base64
from hashlib import sha256
import json
import subprocess
from xml.etree import ElementTree as ET

from kerne_plate import label, line, node, INK, SOFT, SEA, RED, TEAL, PAPER, SAND
from motya import OUT, ROOT, INPUT, BASE

PNG = ROOT/"plates/motya/lagoon.png"


def picture(doc):
    chart = ET.Element("svg", {"xmlns":"http://www.w3.org/2000/svg","width":"1450","height":"1050",
                              "font-family":"Helvetica Neue, Arial, sans-serif"})
    node(chart,"title").text = "Motya: what do the cores date?"
    def text(x,y,s,size=18,color=INK,bold=False,anchor="start"):
        label(chart,x,y,s,size,color,bold,anchor)
    def box(x,y,w,h,fill):
        node(chart,"rect",x=x,y=y,width=w,height=h,fill=fill)
    box(0,0,1450,1050,PAPER)
    text(48,46,"WESTERN SICILY     /     THE STAGNONE LAGOON",17,TEAL,True)
    text(48,103,"Motya: what do the cores date?",43,INK,True)
    text(48,147,"The samples date shells and plant fibres. None is a direct date for a road, a siege or a blocked harbour.",22,SOFT)
    picture = node(chart,"image",x=48,y=190,width=500,height=704,preserveAspectRatio="none")
    picture.set("{http://www.w3.org/1999/xlink}href","data:image/png;base64,"+
                base64.b64encode((BASE/"summer.png").read_bytes()).decode())
    scene = doc["satellite"]["S2A_32SQH_20240822_0_L2A"]
    for key,(x,y,_,_) in scene["cores"].items():
        px,py = 48+(x+.5)*500/400,190+(y+.5)*704/563
        hue = "#ffb27b" if key in ("ST2","ST8","ST12") else "#e2ffff"
        node(chart,"circle",cx=px,cy=py,r=6,stroke=INK,stroke_width=2,fill=hue)
        dx,dy = {"ST7":(10,-16),"ST1":(-57,-6),"ST8":(9,-13),"ST12":(-62,0),
                 "ST9":(10,-3),"ST6":(10,6),"ST13":(9,8)}.get(key,(11,4))
        box(px+dx-4,py+dy-14,50,21,INK)
        text(px+dx,py+dy+2,key,14,hue,True)
    col,row = scene["islandControl"][:2]
    x,y = 48+(col+.5)*500/400,190+(row+.5)*704/563
    node(chart,"circle",cx=x,cy=y,r=6,stroke=INK,stroke_width=2,fill=PAPER)
    line(chart,x,y,x-30,y+27,PAPER,2)
    box(x-108,y+17,80,24,INK)
    text(x-103,y+35,"MOTYA",15,PAPER,True)
    text(63,215,"22 AUG 2024",16,PAPER,True)
    box(60,853,130,29,INK)
    line(chart,69,869,131.5,869,PAPER,3)
    text(143,874,"1 km",14,PAPER,True)
    text(604,210,"01    AGE AND DEPTH    /    ST2",17,TEAL,True)
    text(604,257,"Which layer held the dated shell?",28,INK,True)
    text(604,294,"The paper gives both a sample interval and an average rate.",19,SOFT)
    x0 = 626
    for v in range(0,81,10):
        line(chart,x0+9*v,342,x0+9*v,456,SAND,1)
        text(x0+9*v,330,str(v),16,SOFT,False,"middle")
    box(x0+9*43,355,54,30,TEAL)
    text(x0+9*43-16,378,"Table 2   •   43–49 cm",19,INK,True,"end")
    implied = doc["rates"]["2"]["nominalCm"]
    x = x0+implied*9
    line(chart,x,408,x,450,RED,4)
    text(x-12,437,f"5,910 years × 1.25 cm per century   •   {implied:.1f} cm",19,RED,True,"end")
    text(604,489,"Depth in core, cm. The two readings cannot both describe the same",18,SOFT)
    text(604,514,"constant-rate column. The recovery was 77 cm.",18,SOFT)
    line(chart,604,542,1392,542,SAND,2)
    text(604,583,"02    SOUTH GATE    /    TWO TRANSECTS",17,TEAL,True)
    text(604,629,"A 40 cm discrepancy in the east",28,INK,True)
    profiles = doc["waterways"]["profiles"]
    rows = [("Western profile",int(profiles["west"]["waterPlusAccumulationCm"][3])),
            ("Eastern profile",int(profiles["east"]["waterPlusAccumulationCm"][3])),
            ("Eastern prose",json.loads(INPUT.read_bytes())["channel"]["east"]["printed"][0])]
    for i,(tag,value) in enumerate(rows):
        y = 677+i*63
        color = RED if i==2 else TEAL
        text(604,y+14,tag,18,INK,True)
        box(798,y-3,2.1*value,20,color)
        text(815+2.1*value,y+14,str(value)+" cm",18,color,True)
    text(604,864,"Only 168 − 50 reproduces the reported 118 cm. Both profiles use",18,SOFT)
    text(604,890,"the column one metre north of centre. This is a proposed reading.",18,SOFT)
    line(chart,48,922,1392,922,INK)
    text(48,958,"Contains modified Copernicus Sentinel data (2024). Sentinel-2 L2A, 32SQH, 10 m colour, UTM 32N. Grid north up.",17,INK,True)
    text(48,991,"Circles: published positions, rounded to the centre of each 20 m class cell. Basso et al. (2008), tables 1–2. Peukert et al., pp. 15, 21.",16,SOFT)
    text(48,1019,"Orange labels mark the three cores examined for the timing of environmental change. Colour does not measure ancient water depth.",16,SOFT)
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
