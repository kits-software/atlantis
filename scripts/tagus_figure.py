"""Paired views of CEMS observations and two derived connection tests."""
import argparse
from io import BytesIO
from hashlib import sha256
import json

import numpy as np
from PIL import Image,ImageDraw,ImageFont
from scipy import ndimage as ndi

from tagus import layers,perturbed,ROOT,OUT,PHASE

PNG = ROOT/"plates/tagus/flood.png"
PAPER,INK,SOFT = "#fbfaf6","#133540","#3b5961"
BLUE,TEAL,RED,GOLD = "#69b8c5","#146986","#a34321","#eda854"


def render():
    z,occ,events = layers()
    result = json.loads(OUT.read_bytes())
    if [sha256(x.tobytes()).hexdigest() for x in (z,occ,*events)]!=result["arraysSha256"]:
        raise ValueError("Check rendered grids")
    img = Image.new("RGB",(1560,1510),PAPER)
    pen = ImageDraw.Draw(img)
    def text(x,y,msg,size=20,color=INK,bold=False,anchor="la"):
        path = "/System/Library/Fonts/Supplemental/Arial"+(" Bold" if bold else "")+".ttf"
        pen.text((x,y),msg,font=ImageFont.truetype(path,size),fill=color,anchor=anchor)
    text(50,32,"PORTUGAL   /   LOWER TAGUS                                 WATER TEST     03",20,TEAL,True)
    text(48,79,"Tapada: when does a flood make an island?",49,INK,True)
    text(50,151,"Same 15 × 12 km window, north up. The top row shows mapped flooding alone. The river is added below.",24,SOFT)
    def frame(i,shift=None):
        mask = events[i]
        rgb = np.full((*mask.shape,3),[234,227,208],dtype=np.uint8)
        wet = mask==1
        if shift is not None:
            wet = perturbed(wet,shift)
            normal = occ>=50
            rgb[normal] = [20,105,134]
            land = ndi.binary_propagation(seed,mask=(~(wet|normal)) & (mask!=2))
            rgb[land] = [237,168,84]
        rgb[wet] = [105,184,197]
        rgb[mask==2] = [195,199,196]
        return Image.fromarray(rgb)
    seed = np.zeros_like(occ,bool)
    seed[tuple(result["seed"])] = True
    def mark(x,y):
        pen.ellipse((x-8,y-8,x+8,y+8),fill=PAPER,outline=INK,width=2)
        pen.ellipse((x-4,y-4,x+4,y+4),fill=RED)
    for i,day in enumerate(("06 Feb   23:08   /   ICEYE","07 Feb   18:35   /   Sentinel-1","08 Feb   06:35   /   Sentinel-1")):
        x = 50+494*i
        text(x,209,day,22,INK,True)
        img.paste(frame(i).resize((470,376),Image.Resampling.BOX),(x,250))
        mark(x+235,437)
        text(x,639,f"{result['maskCounts'][i][1]/10000:.1f} km² mapped flood",20,TEAL,True)
    text(50,697,"07 Feb  /  River added",24,INK,True)
    text(802,697,"07 Feb  /  Flood edge contracted by 10 m",24,INK,True)
    for x,shift in ((50,0),(802,-1)):
        img.paste(frame(1,shift).resize((705,564),Image.Resampling.BOX),(x,740))
        mark(x+353,1020)
        pen.line((x+18,1279,x+112,1279),fill=INK,width=4)
        text(x+122,1266,"2 km",17,INK,True)
    text(50,1315,"4.40 km² enclosed   •   4.96 × 2.65 km bounding box",21,RED,True)
    text(802,1315,"Open to the edge of the full analysis frame",21,RED,True)
    for x,col,cap in [(50,BLUE,"Mapped flood"),(259,TEAL,"River proxy ≥50%"),(513,GOLD,"Unmarked patch at Tapada"),
                      (866,"#eae3d0","Other unmarked"),(1124,"#c3c7c4","No coverage"),(1349,RED,"Tapada")]:
        pen.rectangle((x,1372,x+23,1392),fill=col)
        text(x+33,1371,cap,18)
    text(50,1417,"Modified Copernicus Emergency Management Service (© 2026 European Union), [EMSR864] Salvaterra de Magos (AOI03): delineation maps.",18,SOFT)
    text(50,1451,"Source: EC JRC/Google • GSW 1984–2024. Times UTC, 2026. PT-TM06, 10 m grid. Unmarked is not confirmed dry. No ancient shoreline inferred.",18,SOFT)
    out = BytesIO()
    img.save(out,format="PNG")
    return out.getvalue()


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check",action="store_true")
    data = render()
    if parser.parse_args().check:
        if data!=PNG.read_bytes():
            raise SystemExit("Tagus plate mismatch")
    else:
        PNG.parent.mkdir(exist_ok=True,parents=True)
        PNG.write_bytes(data)
