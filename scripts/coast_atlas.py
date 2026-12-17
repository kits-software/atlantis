"""Create the anonymous-first viewer, review markers and image register from sealed selections."""
import base64
import sys
import json
import subprocess
from pathlib import Path
from coast_frames import SRC, OUT, PLATES, CONFIG, sha
from coast_review import BATCH, convert

PICKS=json.loads(BATCH.read_text())
FLIGHTS=json.loads((OUT/"independent.json").read_text())["files"]
READ=json.loads((OUT/"readings.json").read_text())
LABELS={"AMS_1956-1957":"1956–57","inter":"1973–86","2004":"2004","PNOA2022":"2022"}
CREDIT="Contains modified Copernicus Sentinel data"
IGN="AMS / IGN Spain · CC BY 4.0 scne.es"
FEATS=[]


def feature(code,key,name,role,geometry):
    shape="Point" if len(geometry)==1 else "Polygon"
    points=convert(code,geometry)
    geo={"type":shape,"coordinates":points[0] if shape=="Point" else [points]}
    x,y=points[0] if shape=="Point" else npcentre(points[:-1])
    link=f"https://www.google.com/maps/search/?api=1&query={y:.6f}%2C{x:.6f}"
    prop=dict(name=name,featureRole=role,sensitivity="public",locationClass="ordinary",
              googleMapsLink=link,imageSourceId=code+"1",imagePath=f"plates/blind-coasts/{code}-pair.png",
              imageCaption="May 2025 reader window. A box marks where to look, not a feature perimeter.",
              precision="10 m raster; hand selections approximate, not a survey.",fieldwork_authorized=False)
    FEATS.append(dict(type="Feature",id=key,geometry=geo,properties=prop))
    return link


def npcentre(points):
    return [sum(c)/len(c) for c in zip(*points)]


def box(b):
    l,t,r,d=b
    return [[l,t],[r,t],[r,d],[l,d],[l,t]]


def uri(path):
    kind="png" if path.suffix==".png" else "jpeg"
    return "data:image/"+kind+";base64,"+base64.b64encode(path.read_bytes()).decode()


def site(code, skill):
    ctx=CONFIG[code]
    window=feature(code,code,ctx["name"]+" · full window","image-footprint",box([0,0,520,420]))
    items,frames,marks=[],[],[]
    entry=ctx["dates"][0]
    for i,rec in enumerate([*ctx["dates"]]+([earlier[code]] if code in earlier else []),1):
        path=PLATES/f"{code}{i}.png"
        digest=sha(path)
        if i==1 and digest!=PICKS["firstSha256"][code]:
            raise ValueError(f"{code}: discovery frame mismatch")
        frames.append([rec["at"][:10],CREDIT+" "+rec["at"][:4]+" · MSI L2A · 10 m",uri(path)])
    for tag,label in LABELS.items():
        name=code+tag+".jpg"
        if name in FLIGHTS:
            if sha(SRC/name)!=FLIGHTS[name]["sha256"]:
                raise ValueError(name)
            frames.append([label,IGN+" · aerial · 4 m display",uri(SRC/name)])
    for i,((x,y),bounds,title,prediction) in enumerate(PICKS["picks"][code],1):
        ident=code+str(i)
        link=feature(code,ident,ident+" · "+title,"candidate-point",[[x+.5,y+.5]])
        study=feature(code,ident+"-window",ident+" · review only","research-aoi",box(bounds))
        items.append(dict(id=ident,centre=[x,y],bounds=bounds,title=title,initial=prediction,
                          link=link,area=study,reading=READ[code][i-1]))
        marks.append(dict(id=str(i),kind="rectangle",points=[bounds[:2],bounds[2:]],label=title,
                          observation="Reader window, not a site boundary.",status="observed",
                          sensitivity="public",color=("#ffdb62" if i==1 else "#6ee9fc")))
    template=json.loads((skill/"assets/annotation-template.json").read_text())
    template.update(title="Window "+code+"   /   "+ctx["name"],coordinateSpace="pixel",annotations=marks)
    template["source"].update(sourceId="Sentinel-"+code,provider="Copernicus via Earth Search",
          product="Sentinel-2 C1",sensor="MSI",acquiredAt=entry["at"][:10],resolution="10 m",
          license="Copernicus Sentinel Data Legal Notice",attribution=CREDIT+" 2025",
          locator=entry["url"],publicLocator=entry["url"])
    template["frame"].update(orientation="Grid north",locationLabel=f"{ctx['name']} · EPSG:{ctx['epsg']}",
                            processing=["L2A RGB fixed stretch; grey = excluded."])
    meta=OUT/f"{code}-marks.json"
    meta.write_text(json.dumps(template,indent=2,ensure_ascii=False)+"\n")
    target=PLATES/f"{code}-pair.png"
    if not target.exists():
        subprocess.run([sys.executable,str(skill/"scripts/annotate_evidence.py"),"--image",str(PLATES/(code+"1.png")),
                        "--annotations",str(meta),"--out",str(target),"--manifest-out",
                        str(PLATES/f"{code}-pair.manifest.json")],check=True)
    return dict(code=code,area=window,name=ctx["name"],frames=frames,items=items)


if __name__=="__main__":
    if sha(BATCH)!="fac20d29742545b2e070177ac5256a6d9ff86b5fe6052c0d636ce0d9d792dc34":
        raise ValueError("Check frozen selections")
    earlier=json.loads((OUT/"archive.json").read_text())
    sites=[site(k,Path(sys.argv[1])) for k in CONFIG]
    feature("D","D-control","Older striped cells · southwest","control",[[268,380]])
    feature("D","D-comparison","Barbate comparison crop","image-footprint",box([172,192,424,420]))
    feature("C","C-comparison","Loukkos comparison crop","image-footprint",box([65,35,265,235]))
    (OUT/"places.geojson").write_text(json.dumps(dict(type="FeatureCollection",features=FEATS),
                                          ensure_ascii=False)+"\n")
    for x in sites:
        print(x['code'],[(i['id'],i['link'].split('query=')[1]) for i in x['items']])
    view=OUT/"viewer.html"
    if view.exists():
        (PLATES/"fieldbook.html").write_text(view.read_text().replace("/*DATA*/[]",json.dumps(sites,ensure_ascii=False)))
