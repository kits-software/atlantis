"""Derived distance and sample-depth checks, not a reconstruction of terrain."""
import argparse
import json
import subprocess
from xml.etree import ElementTree as ET

from kerne_plate import label, line, node, INK, SOFT, SEA, RED, TEAL, PAPER, SAND
from olaia import ROOT
from olaia_profile import BASE

PNG = ROOT/"plates/olaia/profiles.png"


def picture(doc):
    sheet = ET.Element("svg",{"xmlns":"http://www.w3.org/2000/svg","width":"1420","height":"960",
                              "font-family":"Helvetica Neue, Arial, sans-serif"})
    node(sheet,"title").text = "Santa Olaia | scale and depth checks"
    def text(x,y,s,size=18,color=INK,bold=False,anchor="start"):
        label(sheet,x,y,s,size,color,bold,anchor)
    def rect(x,y,w,h,fill):
        node(sheet,"rect",x=x,y=y,width=w,height=h,fill=fill)
    rect(0,0,1420,960,PAPER)
    text(55,47,"SANTA OLAIA    /    LOWER MONDEGO                                        GEOLOGICAL CHECK     02",17,TEAL,True)
    text(53,110,"How far was the sand from the dated shell?",45,INK,True)
    text(55,153,"Two checks on the same published survey. Neither drawing is an independent observation.",23,SOFT)
    line(sheet,55,183,1365,183,INK)
    text(55,234,"01   /   Distances on the drawings",27,INK,True)
    text(788,234,"02   /   A gap in the sequence",27,INK,True)
    text(55,273,"From centre marks and each drawing’s own scale",19,SOFT)
    text(788,273,"SO-06  •  metres below the surface",19,SOFT)
    line(sheet,748,217,748,776,SAND,2)
    for i,(title,c) in enumerate([("Map",TEAL),("Section",RED)]):
        rect(55+123*i,307,22,10,c)
        text(86+123*i,318,title,18,c,True)
    for k in range(0,61,10):
        x = 225+7*k
        line(sheet,x,358,x,762,SAND,1.3)
        text(x,350,str(k),16,SOFT,False,"middle")
    text(678,350,"m",16,SOFT)
    for i,(key,title) in enumerate([("06-edge","06 to sand edge"),("06-04","06 to 04"),
                                   ("01-02","01 to 02"),("03-02","03 to 02")]):
        y = 389+104*i
        row = doc["distance"]["8"][key]
        text(55,y+17,title,18,INK,True)
        text(55,y+41,["North","North","South","South"][i],16,SOFT)
        for j,c in enumerate([TEAL,RED]):
            d = row[["mapM","sectionM"][j]][1]
            rect(225,y+30*j,7*d,14,c)
            text(235+7*d,y+14+30*j,f"{d:.1f}",18,c,True)
    y0 = 327
    step = 50
    for k in range(9):
        y = y0+step*k
        text(815,y+6,str(k),17,SOFT,False,"end")
        line(sheet,826,y,1359,y,SEA,1.8)
    rect(841,y0,85,step*8,"#e6e8df")
    rect(841,y0+2*step,85,step,SAND)
    text(970,448,"Gravelly sand   /   2–3 m",21,INK,True)
    text(970,474,"Possible beach or sand bar",18,SOFT)
    text(970,349,"Rice-field surface",18,SOFT)
    line(sheet,943,477,943,542,RED,2)
    for y in (477,542):
        line(sheet,936,y,950,y,RED,2)
    text(970,517,"1.3 m below the reported band",18,RED,True)
    for lab,rec in doc["depth"]["cores06"].items():
        y = y0+step*rec["tableM"]
        a,b = rec["reportedCalBP"][0]
        line(sheet,840,y,954,y,TEAL,3)
        node(sheet,"circle",cx=884,cy=y,r=8,fill=TEAL)
        text(970,y+19,f"Shell   /   {rec['tableM']:.1f} m   /   Beta-{lab}",20,TEAL,True)
        text(970,y+45,f"{a}–{b} cal BP",19,SOFT)
    text(970,641,"Sample depths from table 3.",18,SOFT)
    text(970,666,"The upper mark in fig. 6 appears",18,SOFT)
    text(970,691,"shallower. Both readings miss the sand.",18,SOFT)
    line(sheet,55,803,1365,803,INK)
    text(55,846,"The north agrees within drawing precision. The south does not reliably transfer to the same scale.",23,INK,True)
    text(55,891,"Source: Wachsmann et al. (2009), figs. 4–6, p. 231 and table 3. Derived comparison • metres, not surveyed positions.",18,SOFT)
    text(55,922,"Published calibration ranges. BP counts back from 1950. Depth below ground is not water depth. No vessel use inferred.",18,SOFT)
    return ET.tostring(sheet)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    render = subprocess.run(["rsvg-convert"],input=picture(json.loads(BASE.read_bytes())),
                            capture_output=True,check=True).stdout
    if args.check:
        if PNG.read_bytes()!=render:
            raise SystemExit("Section graphic mismatch")
    else:
        PNG.write_bytes(render)
