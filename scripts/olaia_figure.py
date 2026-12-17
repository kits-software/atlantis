"""Plot controlled eastern crossing estimates, with unannotated source frames above."""
import argparse
import base64
from hashlib import sha256
import json
import subprocess
from xml.etree import ElementTree as ET

from kerne_plate import label, line, node, INK, SOFT, SEA, RED, TEAL, PAPER, SAND
from olaia import OUT, ROOT, INPUT, BASE

PNG = ROOT/"plates/olaia/crossings.png"


def picture(doc):
    chart = ET.Element("svg", {"xmlns":"http://www.w3.org/2000/svg","width":"1450","height":"1330",
                              "font-family":"Helvetica Neue, Arial, sans-serif"})
    node(chart,"title").text = "Santa Olaia and the eastern crossing"
    def text(x,y,s,size=18,color=INK,bold=False,anchor="start"):
        label(chart,x,y,s,size,color,bold,anchor)
    def box(x,y,w,h,fill):
        node(chart,"rect",x=x,y=y,width=w,height=h,fill=fill)
    box(0,0,1450,1330,PAPER)
    links = doc["links"]
    text(44,40,"LOWER MONDEGO    /    PORTUGAL                                      HISTORICAL MAP TEST",17,TEAL,True)
    text(44,100,"Santa Olaia: the road and the missing waterway",43,INK,True)
    text(44,143,"Two dated views of the same 800 × 500 m. The highway already exists in the older image. Grid north is up.",21,SOFT)
    def photo(src,x,y,w,h):
        view = node(chart,"image",x=x,y=y,width=w,height=h)
        view.set("{http://www.w3.org/1999/xlink}href","data:image/png;base64,"+
                 base64.b64encode((BASE/(src+".png")).read_bytes()).decode())
    for i,(name,subtitle) in enumerate((("old","1995    /    false colour"),("new","2025    /    visible colour"))):
        x = 44+694*i
        text(x,191,subtitle,22,INK,True)
        photo(name,x,210,664,415)
    text(44,676,"1969 drawing transferred onto 2025 imagery",23,INK,True)
    photo("landmarks",44,704,750,540)
    def pos(xy):
        return 44+(xy[0]+50200)*1.5,704+(56140-xy[1])*1.5
    x,y = pos([links["modelBox"][0],links["modelBox"][3]])
    node(chart,"rect",x=x,y=y,width=1.5*(links["modelBox"][2]-links["modelBox"][0]),
         height=1.5*(links["modelBox"][3]-links["modelBox"][1]),fill="none",
         stroke="#ffdf91",stroke_width=2.5,stroke_dasharray="8 5")
    def mark(p,word,dx,dy):
        x,y = pos(p)
        node(chart,"circle",cx=x,cy=y,r=6,stroke=INK,stroke_width=2,fill="#ffe9ad")
        line(chart,x+5,y,x+dx,y+dy,"white",1.5)
        box(x+dx-5,y+dy-15,len(word)*10+12,26,INK)
        text(x+dx,y+dy+4,word,16,PAPER,True)
    for k,word,dy in (("axis","1",0),("upper","2",6),("lower","3",16)):
        mark(links["crossings"][k]["tm06"],word,69,dy)
    mark(links["chapel"],"Chapel",19,48)
    mark(links["bend"],"Bend",21,50)
    for p in json.loads(INPUT.read_bytes())["stream"]["pts"]:
        x,y = pos(p)
        node(chart,"rect",x=x-6,y=y-6,width=12,height=12,fill="#51d9eb",stroke=INK,stroke_width=2)
    box(68,1184,163,36,INK)
    line(chart,83,1202,158,1202,"white",3)
    text(173,1207,"50 m",16,PAPER,True)
    text(832,739,"What the drawing shows",25,INK,True)
    for i,(tag,details) in enumerate((("1    Proposed road alignment","11.5 m from the unmasked terrain cell."),
             ("2    Broad crossing","22.6 m from the proposed alignment."),
             ("3    Southern return","10.7 m from the road-exclusion cell."))):
        y = 790+90*i
        text(832,y,tag,21,TEAL,True)
        text(832,y+32,details,19,SOFT)
    line(chart,832,1029,1408,1029,SAND,2)
    for i,word in enumerate(("Gold points: estimates, not surviving bridges.",
                 "Dashed box: range of 405 trial placements.",
                 "Blue squares: modern model cells, 10 m grid.",
                 "Two landmarks and a curve set the scale.",
                 "Changing the fit moves the points by up to 20 m.")):
        text(832,1069+36*i,word,19,INK,i==0)
    text(44,1283,"Imagery: Direção-Geral do Território (1995, 2025). ETRS89 / Portugal TM06. Top: 1 m requests. Detail: 0.5 m request.",17,SOFT)
    text(44,1311,"Graphic transfer: Silva et al. (2021), figs. 3, 5; Martins & Cardoso (2023), fig. 2. Colours differ by sensor. No ancient shoreline inferred.",16,SOFT)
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
