"""Observed sand and published sample limits, with gaps on both axes retained."""
import argparse
import json
import subprocess
from xml.etree import ElementTree as ET

from kerne_plate import label, line, node, INK, SOFT, SEA, RED, TEAL, PAPER, SAND
import tahaddart as t

PNG = t.ROOT/"plates/tahaddart/section.png"


def picture(rows,dates,charcoal):
    chart = ET.Element("svg", {"xmlns":"http://www.w3.org/2000/svg","width":"1450","height":"945",
                              "font-family":"Helvetica Neue, Arial, sans-serif"})
    node(chart,"title").text = "What the Tahaddart shells can and cannot date"
    def text(x,y,s,size=18,color=INK,bold=False,anchor="start"):
        label(chart,x,y,s,size,color,bold,anchor)
    def box(x,y,w,h,fill):
        node(chart,"rect",x=x,y=y,width=w,height=h,fill=fill)
    box(0,0,1450,945,PAPER)
    text(51,48,"ATLANTIC MOROCCO     /     TAHADDART                                    WATER    •    CHRONOLOGY",17,TEAL,True)
    text(50,108,"The shell must already exist when the wave arrives",43,INK,True)
    text(51,149,"A shell too young for a proposed event counts against it. An older shell can wash into a later deposit.",23,SOFT)
    line(chart,50,180,1400,180,INK)
    text(50,225,"01    /    Sediment in core TAH17-1",24,INK,True)
    text(705,225,"02    /    Sample ages, not dates of destruction",24,INK,True)
    y = lambda d: 310+(d-140)*2.85
    for x1,x2,title in [(161,351,"Sand  (%)"),(410,600,"Zr / Rb")]:
        text((x1+x2)/2,264,title,17,SOFT,True,"middle")
        for i in range(3):
            x = x1+(x2-x1)*i/2
            line(chart,x,304,x,y(300),"#c1d5d4",1)
            text(x,292,str(i*(50 if x1==161 else 110)),15,SOFT,False,"middle")
    text(51,292,"Depth",16,SOFT)
    for d in range(140,301,20):
        text(51,y(d)+5,f"{d} cm",16,SOFT)
        line(chart,128,y(d),615,y(d),"#d5e0dc",1)
    for d,s,z,r in rows[140:301]:
        if s is not None:
            box(161,y(d)-1.4,s*1.9,2.85,TEAL)
        if z is not None and r:
            box(410,y(d)-1.4,z/r*190/220,2.85,INK)
    box(147,y(174.5),465,25*2.85,SAND)
    text(380,y(188),"175–199 cm   /   no measurements",18,INK,True,"middle")
    for d in (214,225,251,264):
        node(chart,"circle",cx=634,cy=y(d),r=5,fill=RED)
    line(chart,666,210,666,783,"#b7c8c4",1)
    text(50,806,"Dots mark the four shell samples. No gap is interpolated.",17,SOFT)
    x = lambda bp: 899+(3500-bp)*.401
    for yr in (3400,3200,3000,2800,2600,2400):
        line(chart,x(yr),300,x(yr),705,"#c1d5d4",1)
        text(x(yr),288,str(yr),16,SOFT,False,"middle")
    text(705,288,"Older → younger",16,SOFT)
    box(x(3203),302,x(3073)-x(3203),401,SEA)
    def span(y,a,b,c):
        box(x(a),y-6,x(b)-x(a),12,c)
        for bp in (a,b):
            line(chart,x(bp),y-11,x(bp),y+11,c,2)
    span(330,3203,3073,INK)
    text(705,325,"Spain   /   Event C",18,INK,True)
    text(705,348,"4 ranges overlap",16,SOFT)
    text(1090,336,"3203–3073 cal BP",17,INK,True)
    for i,r in enumerate(dates):
        a,b = r[7]
        top = 402+i*65
        text(705,top+5,f"{r[2]} cm",18,RED,True)
        text(788,top+5,r[1].split()[1],17,SOFT)
        span(top,a,b,TEAL)
        text(x(b)+10,top+5,f"{a}–{b}",16,SOFT)
    _,old,young,pct = charcoal[1]
    span(680,old+1949,young+1949,RED)
    text(705,673,"El Brayech   /   FC1",18,RED,True)
    text(705,696,"US 6a charcoal",16,SOFT)
    text(926,669,f"{old}–{young} BCE",18,RED,True)
    text(926,695,f"{pct}% component only",16,SOFT)
    text(705,755,"Axis in calibrated years before 1950. Blue shading shows only the",17,SOFT)
    text(705,781,"Spanish overlap, not a measured wave date. Lab codes: SacA.",17,SOFT)
    line(chart,50,836,1400,836,INK)
    text(50,875,"The 214 cm shell falls entirely after the Spanish overlap at the published limits. Local reservoir effects remain uncertain.",20,INK,True)
    text(50,914,"Khalfaoui et al. (2023), Appendices 1 & 4   /   Rodríguez-Ramírez et al. (2015), Table 2   /   El Khayari, VESAM VIII, p. 417",17,SOFT)
    return ET.tostring(chart,encoding="utf-8")


def render(check):
    data = t.packet()
    ages = t.dates(json.loads(t.ASSAYS.read_bytes()))
    svg = picture(t.profile(t.workbooks()[4]),ages,data["reportedCharcoal"])
    png = subprocess.run(["rsvg-convert"],input=svg,capture_output=True,check=True).stdout
    if check:
        if PNG.read_bytes()!=png:
            raise ValueError("Check rendered image")
    else:
        PNG.parent.mkdir(exist_ok=True,parents=True)
        PNG.write_bytes(png)


if __name__=="__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--check",action="store_true")
    render(parser.parse_args().check)
