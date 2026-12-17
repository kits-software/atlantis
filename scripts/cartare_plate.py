"""Plot modern relief and shell-date alternatives without reconstructing sea level."""
import base64
import hashlib
import json
import struct
import subprocess
import zlib
from xml.etree import ElementTree as ET

from cartare_map import proj, terrain, PHASE, ROOT, EXT
from kerne_plate import node, label, line, check_maps, PAPER, INK, SOFT, TEAL, RED
import numpy as np

OUT = ROOT/"plates/cartare"
DEST = ROOT/"spatial/phase2/cartare"
SRC = PHASE/"cartare-controls.geojson"
PALETTE = ("#d5e4e6", "#b3cfc8", "#87b8ac", "#5d9788", "#42796a", "#325957")


def image():
    # Keep the source on the projected grid. Whole-metre ties cannot
    # discriminate centimetre-scale shorelines or clarify terrain age.
    z = terrain().reshape(550,4,400,4).mean(axis=(1,3))
    lut = np.array([list(bytes.fromhex(c[1:])) for c in PALETTE],dtype="uint8")
    raw = b"".join(b"\0"+row.tobytes() for row in lut[np.digitize(z, [.5,1.5,2.5,3.5,5.5])])
    def chunk(tag, data):
        return struct.pack(">I",len(data))+tag+data+struct.pack(">I",zlib.crc32(tag+data))
    png = (b"\x89PNG\r\n\x1a\n"+chunk(b"IHDR",struct.pack(">IIBBBBB",400,550,8,2,0,0,0))+
           chunk(b"IDAT", zlib.compress(raw))+chunk(b"IEND",b""))
    return "data:image/png;base64,"+base64.b64encode(png).decode()


def plate(src, grid, ages):
    p = ET.Element("svg", {"xmlns":"http://www.w3.org/2000/svg","width":"1420","height":"930",
                            "font-family":"Helvetica Neue, Arial, sans-serif"})
    node(p,"title").text = "La Algaida: boreholes, original study area and Q1 shell-date comparisons"
    node(p,"rect",width=1420,height=930,fill=PAPER)
    label(p,42,45,"LOWER GUADALQUIVIR    /    LA ALGAIDA",17,TEAL,True,letter_spacing=1)
    label(p,42,94,"The island, the shrine and the missing date",39,INK,True)
    label(p,42,131,"Two cores fall outside the original box. None of the four dates the destruction of a settlement.",21,SOFT)
    line(p,42,153,1378,153,INK)
    project = proj(4326,25830)
    def xy(pt):
        x,y = project(*pt)
        return 42+(x-EXT[0])*.055,183+(EXT[3]-y)*.055
    node(p,"image",x=42,y=183,width=440,height=605,href=image())
    shapes = {f["id"]: f["geometry"] for f in src["features"]}
    for k,color,dash in (("expanded",INK,"0"),("old",RED,"9 5")):
        coords = shapes[k]["coordinates"][0]
        if k == "old" and coords != grid["area"]:
            raise ValueError("Check original study area")
        node(p,"polygon",points=" ".join("%.1f,%.1f"%xy(a) for a in coords),
             fill="none",stroke=color,stroke_width=2.7,stroke_dasharray=dash)
    for k,v in grid["references"].items():
        x,y = xy(v["lonLat"])
        dx,dy = {"T5": (25,18), "A2": (28,15), "A3": (22,-10),"A4": (-56,13),"A1": (-55,-15)}[k]
        node(p,"circle",cx=x,cy=y,r=6,fill=RED if not v["inside"] else INK,stroke=PAPER,stroke_width=2)
        line(p,x,y,x+dx*.7,y+dy*.7,INK)
        label(p,x+dx,y+dy+5,k,18,INK,True,stroke=PAPER,stroke_width=4,paint_order="stroke")
    node(p,"rect",x=53,y=198,width=62,height=55,fill=PAPER)
    label(p,66,220,"N ↑",17,INK,True)
    label(p,68,244,"1 km",14)
    line(p,56,228,111,228,INK,3)
    for i,c in enumerate(PALETTE):
        node(p,"rect",x=43+46*i,y=797,width=46,height=13,fill=c)
    label(p,44,833,"0 m",15)
    label(p,276,833,"≥6 m",15)
    label(p,339,808,"Modern terrain",16,SOFT)
    label(p,525,215,"01    What the cores cover",24,INK,True)
    line(p,526,255,577,255,RED,3,stroke_dasharray="8 5")
    label(p,590,261,"Original box",18,INK,True)
    line(p,810,255,861,255,INK,3)
    label(p,874,261,"Expanded comparison",18,INK,True)
    for j,(k,msg) in enumerate([("A1","Three shell dates. Youngest near the Roman period."),
                               ("A2","Five shell dates. The shallowest predates 600 BCE in the table."),
                               ("A3","Geotechnical log east of the barrier. No date in Table 1."),
                               ("A4","Southern connection. No direct age for the reported change."),
                               ("T5","Approximate model reference, not the excavated sanctuary.")]):
        label(p,527,308+j*34,k,18,RED if k in ("A2","A3") else TEAL,True)
        label(p,582,308+j*34,msg,18)
    line(p,526,474,1378,474,SOFT)
    label(p,525,518,"02    Q1: one beach-ridge shell, different calibrations",24,INK,True)
    x = lambda bp: 839+(2700-bp)*.51
    node(p,"rect",x=x(2549.5),y=566,width=51,height=192,fill="#f7dbc4")
    label(p,x(2499.5),553,"6th c. BCE",15,RED,True,"middle")
    for bp,lab in [(2649,"700 BCE"),(2449,"500"),(2249,"300"),(2049,"100"),(1850,"100 CE")]:
        line(p,x(bp),569,x(bp),755,"#a9b5b2",1)
        label(p,x(bp),779,lab,15,SOFT,False,"middle")
    for i,(tag,title) in enumerate([(None,"Published envelope"),("regional","All pairs  (−216 ± 38)"),
                                     ("regionalLow","Lower offset  (−270 ± 43)"),
                                     ("regionalHigh","Higher offset  (−23 ± 81)")]):
        y=594+i*45
        label(p,526,y+6,title,17)
        spans = [[2484,2057]] if not tag else ages["results"]["Q1@-0.6"]["models"]["Marine20_"+tag]["HPDcalBP"]
        for a,b in spans:
            line(p,x(a),y,x(b),y,INK if not tag else TEAL,12)
    label(p,526,823,"Marine20 · 95.45% sets · regional offsets in radiocarbon years",17,SOFT)
    line(p,42,853,1378,853,INK)
    label(p,42,885,"IGN MDT05 · CC BY 4.0 scne.es · 5 m grid averaged to 20 m, EPSG:25830. Modern heights do not locate the ancient shoreline.",16,SOFT)
    label(p,42,911,"Sources: Rodríguez-Ramírez et al. (2023), Figures 2–3 and Table 1; Abril et al. (2013), Figure 2; Soares & Valério (2025), Table 1.",16,SOFT)
    return ET.tostring(p,encoding="utf-8")


if __name__ == "__main__":
    src = json.loads(SRC.read_bytes())
    check_maps(src, restore=True, dest=DEST, points=5, areas=2)
    OUT.mkdir(parents=True, exist_ok=True)
    data = [json.loads((PHASE/f"cartare-{k}.json").read_bytes()) for k in ("map","dates")]
    (OUT/"landscape.svg").write_bytes(plate(src,*data))
    subprocess.run(["rsvg-convert",str(OUT/"landscape.svg"),"-o",str(OUT/"landscape.png")],check=True)
    pins = {f.name: hashlib.sha256(f.read_bytes()).hexdigest() for f in
            (OUT/"landscape.svg",OUT/"landscape.png",SRC,PHASE/"cartare-inputs.json",PHASE/"cartare-map.json",PHASE/"cartare-dates.json")}
    (OUT/"render.json").write_text(json.dumps({"sha256":pins,"method":"librsvg; modern grid, north up; see cartare_plate.py",
                                               "terrain":"IGN MDT05 CC BY 4.0 scne.es"}, indent=2)+"\n")
