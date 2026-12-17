"""Show modern reference frames beside the separate Landsat connectivity test."""
import argparse
import base64
from hashlib import sha256
import json
import subprocess
from xml.etree import ElementTree as ET

from kerne_plate import label, line, node, INK, SOFT, SEA, RED, TEAL, PAPER, SAND
from portugal import OUT, ROOT, INPUT, BASE

PNG = ROOT/"plates/portugal/estuaries.png"


def picture(doc):
    chart = ET.Element("svg", {"xmlns":"http://www.w3.org/2000/svg","width":"1450","height":"1120",
                              "font-family":"Helvetica Neue, Arial, sans-serif"})
    node(chart,"title").text = "Portugal: seven windows on four estuaries and their controls"
    def text(x,y,s,size=18,color=INK,bold=False,anchor="start"):
        label(chart,x,y,s,size,color,bold,anchor)
    def box(x,y,w,h,fill):
        node(chart,"rect",x=x,y=y,width=w,height=h,fill=fill)
    box(0,0,1450,1120,PAPER)
    text(42,44,"PORTUGAL   /   ATLANTIC WATER TESTS                         21 AUGUST 2025    •    SENTINEL-2C",17,TEAL,True)
    text(42,96,"How close is the water that connects to the sea?",40,INK,True)
    text(42,137,"Frames: 5 × 4 km, north up. Rings: public reference points, not ancient shoreline fixes.",21,SOFT)
    names = {"ola":"Santa Olaia","abu":"Abul","roc":"Rocha Branca","cas":"Castro Marim",
             "p5":"Boina core P5","sal":"Salgados lagoon","mol":"Monte Molião"}
    for i,(k,name) in enumerate(names.items()):
        x,y = 42+i%4*347,196+i//4*391
        text(x,y,name,22,INK,True)
        view = node(chart,"image",x=x,y=y+16,width=325,height=260)
        view.set("{http://www.w3.org/1999/xlink}href","data:image/png;base64,"+
                 base64.b64encode((BASE/(k+".png")).read_bytes()).decode())
        col,row = doc["optical"][k]["imagePixel"]
        for color,thick in ((INK,4),("white",2)):
            node(chart,"circle",cx=x+col*.65,cy=y+16+row*.65,r=10,stroke=color,stroke_width=thick,fill="none")
        box(x+10,y+236,119,29,INK)
        line(chart,x+19,y+251,x+84,y+251,PAPER,3)
        text(x+91,y+256,"1 km",13,PAPER,True)
        key = k if k in doc["routes"] else "roc"
        counts = doc["routes"][key]["stations"][k]["runs"]
        near,edge = counts["50/4"][:2]
        diag = counts["50/8"][1]
        text(x,y+308,f"Nearest water   {near[0]:,.0f} m",17,SOFT)
        text(x,y+334,f"Sea link   {edge[0]:,.0f} m  /  {diag[0]:,.0f} m",18,TEAL,True)
    box(1083,603,325,318,SEA)
    text(1102,641,"Reading the distances",20,INK,True)
    for i,phrase in enumerate(["Landsat, 1984–2024. Cells marked","as water at least 50% of the time.",
                              "Nearest: any qualifying cell.","Sea link: nearest cell joined to","an offshore starting point.",
                              "First: shared edges only.","Second: corners also count.","Not a route length or water depth."]):
        text(1102,675+29*i,phrase,17,SOFT)
    line(chart,42,964,1408,964,INK)
    text(42,998,"The images and the numbers come from different sensors. Tidal flats, salt pans, roads and narrow streams can all change these results.",18,INK,True)
    text(42,1034,"Contains modified Copernicus Sentinel data (2025). Colour: 10 m, UTM 29N. Data: EC JRC Global Surface Water v1.5, 0.00025°.",17,SOFT)
    text(42,1065,"Pekel, Cottam, Gorelick & Belward, Nature 540 (2016), doi:10.1038/nature20584. Distances use Portugal TM06, rounded to the nearest metre.",16,SOFT)
    text(42,1094,"Salgados tests a known marine event. Monte Molião is an occupied hill comparison. Modern water cannot identify an ancient collapse.",16,SOFT)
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
