"""Compare shell calibration inputs and preserve the historical cutoff."""
import argparse
from hashlib import sha256
import json
import subprocess
from xml.etree import ElementTree as ET

from kerne_plate import label, line, node, INK, SOFT, SEA, RED, TEAL, PAPER, SAND
from guadalete import OUT, ROOT, INPUT

PNG = ROOT/"plates/guadalete/shell.png"


def picture(doc):
    chart = ET.Element("svg", {"xmlns":"http://www.w3.org/2000/svg","width":"1450","height":"925",
                              "font-family":"Helvetica Neue, Arial, sans-serif"})
    node(chart,"title").text = "PSM108/6 — three input ages for the same shell"
    def text(x,y,s,size=18,color=INK,bold=False,anchor="start"):
        label(chart,x,y,s,size,color,bold,anchor)
    def box(x,y,w,h,fill):
        node(chart,"rect",x=x,y=y,width=w,height=h,fill=fill)
    box(0,0,1450,925,PAPER)
    text(55,50,"BAY OF CÁDIZ     /     GUADALETE     /     PSM108/6     •     GX-21805",17,TEAL,True)
    text(53,110,"One shell sample, three different ages",44,INK,True)
    text(55,153,"The same marine calibration applied to each recorded input. The first and last ranges fall on opposite sides of Plato.",21,SOFT)
    line(chart,55,184,1392,184,INK)
    x = lambda year: 441+(year+1000)*.492
    text(55,233,"INPUT  /  RADIOCARBON YEARS BP",16,SOFT,True)
    for year in range(-1000,801,200):
        text(x(year),233,f"{abs(year)} BCE" if year<0 else (f"{year} CE" if year else "1 CE"),15,SOFT,False,"middle")
        line(chart,x(year),255,x(year),622,"#c6d3cf",1)
    line(chart,x(-347),256,x(-347),650,INK,2)
    text(x(-347),677,"347 BCE",17,INK,True,"middle")
    series = doc["calibration"]["mapReplay"]["PSM108_6"]["diagnostics"]
    for i,(tag,title,col) in enumerate([
        ("raw","Thesis · original column",TEAL),
        ("printed","Thesis · corrected column",SOFT),
        ("database","SeaProxy · corrected age",RED)]):
        y=310+i*127
        values=series[tag]
        age,sigma=values["input"]
        (older,younger), = values["signed"]
        def date(a):
            return f"{abs(a)} BCE" if a<0 else f"{a} CE"
        text(55,y-7,title,20,INK,True)
        text(55,y+25,f"{age:,} ± {sigma}",25,col,True)
        box(x(older),y-6,x(younger)-x(older),24,col)
        text(x(older)+120*(i==1),y-19,date(older)+" – "+date(younger),17,col,True)
    line(chart,55,705,1392,705,INK)
    text(55,751,"The repeated 440-year shift is in the input, before calibration.",27,INK,True)
    text(55,792,"Diagnostic replay only: Marine20, ΔR −108 ± 31 as reported in 2024. The value predates this curve. See the regional sensitivity tests.",18,SOFT)
    text(55,825,"Bars show 95.45% highest-density intervals for carbon formation. Neither the shell nor this plot dates the end of navigation.",18,SOFT)
    text(55,884,"Lario 1996, table 4.4   /   Dabrio et al. 2000, table 1   /   SeaProxy 589   /   Caporizzo et al. 2024, §3.1    •    See guadalete.md",16,TEAL,True)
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
