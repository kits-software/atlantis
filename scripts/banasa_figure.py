"""Plot the flood comparison without filling cloud or radar gaps."""
import argparse
import base64
from hashlib import sha256
import json
import subprocess
from xml.etree import ElementTree as ET

from kerne_plate import label, line, node, INK, SOFT, SEA, RED, TEAL, PAPER, SAND
from banasa import OUT, ROOT, INPUT, BASE

PNG = ROOT/"plates/banasa/flood.png"


def picture(doc):
    chart = ET.Element("svg", {"xmlns":"http://www.w3.org/2000/svg","width":"1450","height":"1000",
                              "font-family":"Helvetica Neue, Arial, sans-serif"})
    node(chart,"title").text = "Banasa: where did we actually see water?"
    def text(x,y,s,size=18,color=INK,bold=False,anchor="start"):
        label(chart,x,y,s,size,color,bold,anchor)
    def box(x,y,w,h,fill):
        node(chart,"rect",x=x,y=y,width=w,height=h,fill=fill)
    box(0,0,1450,1000,PAPER)
    water = doc["water"]
    text(44,42,"MOROCCO     /     LOWER SEBOU                                      12 × 10 KM     /     GRID NORTH UP",17,TEAL,True)
    text(44,98,"Banasa: river water is not water in the workshop",42,INK,True)
    text(44,140,"Same view on three dates. The ring marks the public town reference. The middle image partly hides the river bend.",21,SOFT)
    for i,(name,when) in enumerate(zip(("dry","wet","last"),("8 August 2025","14 February 2026","24 February 2026"))):
        x = 44+i*460
        text(x,191,when,24,INK,True)
        view = node(chart,"image",x=x,y=209,width=441.6,height=368)
        view.set("{http://www.w3.org/1999/xlink}href","data:image/png;base64,"+
                 base64.b64encode((BASE/(name+".png")).read_bytes()).decode())
        col,row = water["references"]["city"]["pixel"]
        for color,thick in ((INK,4),("white",2)):
            node(chart,"circle",cx=x+(col+.5)*.736,cy=209+(row+.5)*.736,r=15,
                 stroke=color,stroke_width=thick,fill="none")
        box(x+12,534,104,31,INK)
        line(chart,x+21,550,x+57.8,550,PAPER,3)
        text(x+66,555,"1 km",15,PAPER,True)
        cells = water["scenes"][name]["cells"]
        text(x,612,"Water cells / usable cells within 100 m",18,TEAL,True)
        for j,(k,title) in enumerate((("BAN","Riverbank"),("BANQS","Southern core"),("control","River control"))):
            total,valid,wet = cells[k+"-100"][:3]
            y = 654+40*j
            text(x,y,title,19,INK)
            text(x+255,y,f"{wet} / {valid}" if valid else "no view",20,INK if valid else RED,True,"end")
            text(x+434,y,f"{total-valid} excluded",17,SOFT,False,"end")
            line(chart,x,y+12,x+436,y+12,SAND)
    box(44,781,1362,103,SEA)
    text(63,820,"Independent radar check  /  early February",22,INK,True)
    text(63,857,"The published mask ends just north of the southern core. It covers 71 of 77 cells there and none at the riverbank.",20,INK)
    text(44,922,"Contains modified Copernicus Sentinel data (2025, 2026). Sentinel-2C 29SQU: 10 m colour, 20 m scene classes, UTM 29N.",17,SOFT)
    text(44,951,"Counts use class 6 among classes 4–6. Radar: Kzadri et al., Zone 4, doi:10.5281/zenodo.22964153. Positions: Castanet et al.; ToposText.",16,SOFT)
    text(44,980,"Modern observations only. An excluded cell cannot tell us whether water was present; a clear later view cannot exclude a brief flood.",16,SOFT)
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
