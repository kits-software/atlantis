"""Print comparisons of the held-out imagery. Mark only the nominated windows."""
from coast_frames import SRC, OUT, PLATES, sha
from coast_atlas import uri, FLIGHTS, PICKS
import json
import subprocess

def compare(code, title, caption, files, rect, footer):
    x,y,w,h=rect
    width=496
    height=width*h/w
    marks=PICKS["picks"][code]
    total=round(295+height)
    svg=f"""<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink"
    width="1616" height="{total}" font-family="Arial" fill="#173c39">
    <rect width="1616" height="{total}" fill="#f6f4ec"/>
    <text x="46" y="52" font-size="21" font-weight="bold" letter-spacing="3" fill="#964724">WINDOW {code}    /    INDEPENDENT READINGS</text>
    <text x="1570" y="52" text-anchor="end" font-size="20">GRID NORTH ↑     ·     500 m</text>
    <path d="M{1570-50*width/w} 64v6H1570v-6" fill="none" stroke="#173c39" stroke-width="3"/>
    <text x="45" y="120" font-family="Georgia" font-size="52">{title}</text>"""
    for j,(file,year) in enumerate(files):
        path=(SRC if file.endswith("jpg") else PLATES)/file
        if file in FLIGHTS and FLIGHTS[file]["sha256"]!=sha(path):
            raise ValueError(file)
        left=46+(width+18)*j
        svg+=f"""<text x="{left}" y="168" font-size="24" font-weight="bold">{year}</text>
        <svg x="{left}" y="188" width="{width}" height="{height}" viewBox="{x} {y} {w} {h}" overflow="hidden">
        <image xlink:href="{uri(path)}" width="520" height="420"/>"""
        for i,(_,bounds,_,_) in enumerate(marks):
            l,t,r,d=bounds
            colour="#ffdf61" if i==0 else "#75f2ff"
            for stroke,size in [("#132f2e",2.5),(colour,1.3)]:
                svg+=f'<rect x="{l}" y="{t}" width="{r-l}" height="{d-t}" stroke="{stroke}" stroke-width="{size}" fill="none"/>'
        svg+="</svg>"
    svg+=f"""<text x="46" y="{226+height}" font-size="23" font-weight="bold">{caption}</text>
    <text x="46" y="{265+height}" font-size="19">{footer}</text>
    <text x="1570" y="{265+height}" text-anchor="end" font-size="18">Boxes mark the readers’ search areas</text></svg>"""
    subprocess.run(["rsvg-convert","-o",str(PLATES/(code+"-history.png"))],input=svg.encode(),check=True)


compare("D","Barbate  /  A lasting bend and a changing marsh",
        "Yellow: the channel keeps its bend.   Blue: long compartments replace branching channels, then change layout.",
        [("DAMS_1956-1957.jpg","1956–57"),("D2004.jpg","2004"),("DPNOA2022.jpg","2022")],
        [172,192,252,228],"AMS Serie B + PNOA · IGN Spain, CC BY 4.0 scne.es · 4 m display · EPSG:25830")
compare("C","Loukkos  /  A grid inside the river bend",
        "The block repeats. A regional map places saltworks here, but these pixels cannot date the individual cells.",
        [("C3.png","5 August 2018"),("C1.png","25 May 2025"),("C2.png","2 September 2025")],
        [65,35,200,200],"Contains modified Copernicus Sentinel data 2018, 2025 · 10 m · grey = masked · EPSG:32629")
