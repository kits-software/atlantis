"""Build the standalone blinded viewer from the scored marks. No remote imagery calls."""
from pathlib import Path
import base64
import json
import subprocess
from agreement_inputs import DIR,ART,CODES,READERS,SITES,sha,imagepath
from agreement_score import load_panel,run,read,centre

COLORS=["#ffdd60","#54e2fa","#ff9877","#c7f781","#eeabff"]


def transform(code,points):
    area=SITES[code]
    w,_,_,n=area["box"]
    # Approximate pixel edges in the display frame, not surveyed monument boundaries.
    text="".join(f"{w+10*x} {n-10*y}\n" for x,y in points)
    resp=subprocess.check_output(["gdaltransform","-s_srs",f"EPSG:{area['epsg']}","-t_srs","EPSG:4326"],
                                 input=text,text=True)
    locs=[list(map(float,row.split()[:2])) for row in resp.splitlines()]
    if len(locs)!=len(points) or any(not(-180<=x<=180 and -90<=y<=90) for x,y in locs):
        raise ValueError("Coordinate transform failed")
    return locs


def poly(bounds):
    x,y,r,b=bounds
    return [[x,y],[r,y],[r,b],[x,b],[x,y]]


def geometry(k,marks):
    points=poly([0,0,520,420])
    for bounds,*_ in marks.values():
        points.extend([centre(bounds),*poly(bounds)])
    locs=transform(k,points)
    links={}
    def add(key,name,role,xy):
        p=len(xy)==1
        x,y=xy[0] if p else [(a+b)/2 for a,b in zip(xy[0],xy[2])]
        link=f"https://www.google.com/maps/search/?api=1&query={y:.6f}%2C{x:.6f}"
        links[key]=link
        prop=dict(name=name,featureRole=role,sensitivity="public",locationClass="ordinary",
                  googleMapsLink=link,imageSourceId=k+"-first",imagePath="plates/reader-agreement/explorer.html",
                  imageCaption="Original first view with optional reader overlays; not a ground survey.",
                  precision="Hand box at 10 m image sampling. Review position, not a feature perimeter.",
                  fieldwork_authorized=False)
        return dict(type="Feature",id=key,geometry=dict(type="Point" if p else "Polygon",
                    coordinates=xy[0] if p else [xy]),properties=prop)
    features=[add(k,k+" · "+SITES[k]["name"],"image-footprint",locs[:5])]
    for i,ident in enumerate(marks):
        n=5+6*i
        key=k+"-"+ident
        features.extend([add(key,key+" · reader centre","image-point",locs[n:n+1]),
                         add(key+"-box",key+" · review window","research-aoi",locs[n+1:n+6])])
    return links,features


def panels():
    records=load_panel()
    scores=run()
    if json.loads(json.dumps(scores))!=read(DIR/"scores.json"):
        raise ValueError("Score file is stale")
    output=[]
    for k in CODES:
        item=SITES[k]
        links,features=geometry(k,records[k])
        (DIR/(k+"-review.geojson")).write_text(json.dumps(dict(type="FeatureCollection",features=features),
                                                       ensure_ascii=False)+"\n")
        urls=["data:image/png;base64,"+base64.b64encode(imagepath(k,i).read_bytes()).decode() for i in (1,2)]
        output.append(dict(code=k,name=item["name"],comment=read(DIR/"review.json")[k],dates=[v["at"][:10] for v in item["dates"]],
                           images=urls,votes=records[k],result=scores["rows"][k],links=links))
    return output

if __name__=="__main__":
    data=panels()
    template=DIR/"viewer.html"
    if template.exists():
        (ART/"explorer.html").write_text(template.read_text().replace("/*DATA*/[]",json.dumps(data,ensure_ascii=False)))
