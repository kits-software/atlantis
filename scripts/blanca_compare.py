"""Assemble a portable evidence viewer and two print previews from the same registered windows."""
import base64
import hashlib
import json
from pathlib import Path
import subprocess
from blanca_imagery import SRC, OUT, ROOT, PARAM, sha

dest = ROOT/"plates/blanca17"
items = [
    ("1956–57", "Americano B · 1 m", "AMS_1956-1957.jpg"),
    ("2022", "PNOA · 22 cm", "PNOA2022.jpg"),
    ("1973–86", "Interministerial · 50 cm · grey gaps", "Interministerial_1973-1986.jpg"),
    ("2004", "PNOA · 50 cm", "PNOA2004.jpg"),
    ("1917", "MTN50 · sheet 1062 · generalized", "MTN50.jpg"),
    ("Manuscript", "MinMTN50H1062 · date unverified", "catastrones.jpg"),
    ("May 2025", "Sentinel-2C · 20 May · 10 m", "may.png"),
    ("Aug 2025", "Sentinel-2C · 8 August · 10 m", "aug.png"),
    ("May · NDVI", "Vegetation · brown 0 to teal 0.8", "may-ndvi.png"),
    ("Aug · NDVI", "Vegetation · brown 0 to teal 0.8", "aug-ndvi.png"),
]
data = []
for title, label, file in items:
    path = (SRC if file.endswith("jpg") else dest) / file
    if file in PARAM["files"] and sha(path) != PARAM["files"][file]["sha256"]:
        raise ValueError(file)
    prefix = "data:image/" + ("jpeg" if file.endswith("jpg") else "png") + ";base64,"
    data.append([title, label, prefix + base64.b64encode(path.read_bytes()).decode()])

html = (OUT/"viewer-template.html").read_text()
(dest/"compare.html").write_text(html.replace("/*images*/[]",json.dumps(data,ensure_ascii=False))
                                  .replace("/*trace*/[]",json.dumps(PARAM["guides"]["modern"])))
for is_sat in (False, True):
    top = "How the crops change the picture" if is_sat else "The bend below Doña Blanca"
    sub = ("Vegetation index  /  light brown: sparse   ·   teal: dense     —     10 m pixels"
           if is_sat else "Same ground, six decades apart   /   Follow the arc between the two markers.")
    credit = ("Contains modified Copernicus Sentinel data 2025 · L2A · NDVI · Earth Search · 10 m"
              if is_sat else "AMS Serie B + PNOA · IGN Spain · CC BY 4.0 scne.es · 2 m display · cropped")
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink"
    width="1640" height="862" viewBox="0 0 1640 862" font-family="Arial" fill="#172f30">
    <rect width="1640" height="862" fill="#f7f5ec"/>
    <text x="50" y="52" font-weight="bold" letter-spacing="3.1" font-size="18" fill="#99512e">CÁDIZ    /    GUADALETE ESTUARY</text>
    <text x="1590" y="52" font-size="19" text-anchor="end">GRID NORTH ↑     ·     500 m</text>
    <path d="M1421 68v7h169v-7" stroke="#172f30" stroke-width="3" fill="none"/>
    <text x="47" y="116" font-family="Georgia" font-size="55">{top}</text>
    <text x="50" y="162" font-size="24">{sub}</text>"""
    for j,d in enumerate(([8,9] if is_sat else [0,1])):
        x = 50+780*j
        label = ("20 May 2025" if not j else "8 August 2025") if is_sat else data[d][0]
        svg += f"""<svg x="{x}" y="197" width="760" height="552" viewBox="60 244 1125 817.105" overflow="hidden">
        <image width="1500" height="1200" xlink:href="{data[d][2]}"/>
        </svg><rect x="{x+14}" y="211" width="169" height="44" rx="3" fill="#152d30" />
        <text x="{x+98}" y="241" fill="#fffdf3" font-size="22" text-anchor="middle" font-weight="bold">{label}</text>"""
        for cx,cy in [(402,500),(807,793)]:
            px,py = x+(cx-60)*760/1125,197+(cy-244)*760/1125
            for color,width in (("#172523",7),("#ffda67",4)):
                svg += f'<circle cx="{px}" cy="{py}" r="22" fill="none" stroke="{color}" stroke-width="{width}"/>'
    note = ("Greenness changes with the fields. Neither date measures water depth." if is_sat
            else "Yellow circles mark the bend and the railway crossing, not the limits of an ancient channel.")
    svg += f"""<text x="50" y="793" font-size="23" font-weight="bold">{note}</text>
    <text x="50" y="831" font-size="19">{credit}</text>
    <text x="1590" y="831" font-size="19" text-anchor="end">PUBLIC    /    EPSG:{32630 if is_sat else 25830}</text></svg>"""
    name = "vegetation" if is_sat else "bend"
    subprocess.run(["rsvg-convert","-o",str(SRC/(name+".png"))],input=svg.encode(),check=True)
    subprocess.run(["magick",str(SRC/(name+".png")),"-quality","92",str(dest/(name+".jpg"))],check=True)
