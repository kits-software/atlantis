"""Create spatial and visual evidence for agreement, not a feature inventory."""
import json
import subprocess
import sys
from pathlib import Path
from agreement_atlas import ART, DIR, SITES, COLORS, centre, imagepath, load_panel, poly, read, run, sha, transform
from agreement_inputs import CACHE
from base64 import b64encode

AIR=read(DIR/"aerials.json")

def uri(path):
    kind="png" if path.suffix==".png" else "jpeg"
    return "data:image/"+kind+";base64,"+b64encode(path.read_bytes()).decode()


def media(key):
    path=CACHE/key
    if sha(path)!=AIR["files"][key]["sha256"]:
        raise ValueError("Check aerial source: "+key)
    return path


def sheet(code, tag, title, caption, files, footer, rect):
    x,y,w,h=rect
    width=492
    height=width*h/w
    total=round(295+height)
    svg=f"""<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink"
    width="1608" height="{total}" font-family="Arial" fill="#173c39">
    <rect width="1608" height="{total}" fill="#f6f4ec"/>
    <text x="46" y="52" font-size="21" font-weight="bold" letter-spacing="3" fill="#964724">{tag}</text>
    <text x="1560" y="52" text-anchor="end" font-size="20">GRID NORTH ↑     ·     500 m</text>
    <path d="M{1560-50*width/w} 64v6H1560v-6" fill="none" stroke="#173c39" stroke-width="3"/>
    <text x="45" y="120" font-family="Georgia" font-size="51">{title}</text>"""
    for j,(path,label,x1,y1,w1,h1) in enumerate(files):
        left=46+(width+20)*j
        svg+=f"""<text x="{left}" y="168" font-size="24" font-weight="bold">{label}</text>
        <svg x="{left}" y="188" width="{width}" height="{height}" viewBox="{x} {y} {w} {h}" overflow="hidden">
        <image x="{x1}" y="{y1}" width="{w1}" height="{h1}" xlink:href="{uri(path)}"/>"""
        svg+="</svg>"
    svg+=f"""<text x="46" y="{226+height}" font-size="23" font-weight="bold">{caption}</text>
    <text x="46" y="{265+height}" font-size="19">{footer}</text></svg>"""
    subprocess.run(["rsvg-convert","-o",str(ART/(code+"-comparison.png"))],input=svg.encode(),check=True)


def sheets():
    credit="Contains modified Copernicus Sentinel data 2025 · 10 m  /  IGN Spain, CC BY 4.0 scne.es"
    sheet("G","RANDOM CONTROL   /   SANTANDER BAY","Five readers, one line across the bay",
          "The same diagonal returns in August. The aerial view shows a fixed structure ending offshore.",
          [(imagepath("G"),"25 April 2025  ·  first view",0,0,520,420),
           (imagepath("G",2),"23 August 2025  ·  held back",0,0,520,420),
           (media("GPNOA2023.jpg"),"2023  ·  aerial check",100,0,200,150)],
          credit+" · 1 m aerial display · UTM 30N", [100,0,200,150])
    sheet("B","PRIOR AREA   /   MESAS DE ASTA","A straight band across the fields",
          "The unusually straight strip predates the 2025 crop contrast. The photographs alone do not tell us its purpose.",
          [(media("BAMS_1956-1957.jpg"),"1956–57  ·  AMS",10,120,260,90),
           (media("BPNOA2022.jpg"),"2022  ·  PNOA",10,120,260,90),
           (imagepath("B"),"22 May 2025  ·  first view",0,0,520,420)],
          credit+" · 2 m aerial display · UTM 29N",[10,120,260,90])


def export(skill):
    rows=run()["rows"]
    panel=load_panel()
    locators=[]
    windows=[]
    for k,row in rows.items():
        props=SITES[k]
        entry=props["dates"][0]
        area=read(DIR/f"{k}-review.geojson")["features"][0]
        windows.append(area)
        bounds=row["best"]["representative"]
        x,y=centre(bounds)
        lon,lat=transform(k,[(x,y)])[0]
        locators.append(dict(type="Feature",id="match-"+k,geometry=dict(type="Point",coordinates=[lon,lat]),
          properties=dict(featureRole="image-point",name=k+" · "+props["name"]+f" · {row['box20']}/5",
             googleMapsLink=f"https://www.google.com/maps/search/?api=1&query={lat:.6f}%2C{lon:.6f}",
             precision="Median box centre / approximate 10 m pixels, not a feature perimeter",
             imageSourceId=k+"-first",imagePath=f"plates/reader-agreement/{k}-marks.png",
             sensitivity="public",locationClass="ordinary")))
        if k in AIR:
            (w,s,e,n),_=AIR[k]
            a,_,_,b=props["box"]
            focus=poly([(w-a)/10,(b-n)/10,(e-a)/10,(b-s)/10])
            frame=json.loads(json.dumps(area))
            frame.update(id=k+"-aerial",geometry=dict(type="Polygon",coordinates=[transform(k,focus)]))
            frame["properties"].update(name=k+" · aerial context",imageSourceId=k+"-aerial",imagePath="research/reader-agreement/aerials.json")
            frame["properties"].pop("googleMapsLink",None)
            windows.append(frame)
        t=read(skill/"assets/annotation-template.json")
        t.update(title=k+"   /   "+props["name"],coordinateSpace="pixel")
        t["source"].update(sourceId=k+"-first",provider="Copernicus via Earth Search",product="Sentinel-2 C1",
          sensor="MSI",acquiredAt=entry["at"][:10],resolution="10 m",license="Copernicus Sentinel Data Legal Notice",
          attribution="Contains modified Copernicus Sentinel data 2025",locator=entry["url"],publicLocator=entry["url"])
        t["frame"].update(orientation="Grid north",locationLabel=f"{props['name']} · EPSG:{props['epsg']}",
                            processing=["L2A RGB fixed stretch; grey = excluded. Median boxes show location agreement, not features."])
        boxes=[row["best"]]+([row["allMajorities"][1]] if k=="B" else [])
        t["annotations"]=[]
        for i,g in enumerate(boxes):
            x1,y1,x2,y2=g["representative"]
            t["annotations"].append(dict(id=str(i+1),kind="rectangle",points=[[int(x1),int(y1)],[min(519,int(x2)),min(419,int(y2))]],
                label=f"{len(g['ids'])} of 5 readers",observation=panel[k][g["ids"][0]][1],
                status="derived",sensitivity="public",color=COLORS[i]))
        spec=DIR/f"{k}-marks.json"
        spec.write_text(json.dumps(t,indent=2,ensure_ascii=False)+"\n")
        if not (ART/f"{k}-marks.png").exists():
            subprocess.run([sys.executable,str(skill/"scripts/annotate_evidence.py"),"--image",str(imagepath(k)),
               "--annotations",str(spec),"--out",str(ART/f"{k}-marks.png"),"--manifest-out",str(ART/f"{k}-marks.manifest.json")],check=True)
    (DIR/"agreement.geojson").write_text(json.dumps(dict(type="FeatureCollection",features=locators+windows),ensure_ascii=False)+"\n")


if __name__=="__main__":
    sheets()
    export(Path(sys.argv[1]))
