"""Agreement is a clique of distinct readers, not a chain or a vote on age."""
from collections import Counter
import itertools
import json
from math import dist
import sys
from pathlib import Path
from statistics import median
from agreement_inputs import DIR, READERS, CODES, design, sha, imagepath

KEY="0f2cd839fa09d9e6f3c23221226a20c15dc4ae5d3c0cd0266366da9ab4850c48"
PROTOCOL="e27eabae38cc21e1235f01cec20ae58463d865ba39940fd7596b11104d036ab8"


def unique(pairs):
    if len(dict(pairs))!=len(pairs):
        raise ValueError("Duplicate response key")
    return dict(pairs)


def read(path):
    return json.loads(path.read_text(),object_pairs_hook=unique)


def validate(data):
    if not isinstance(data,dict) or set(data)!={f"{i:02}" for i in range(1,11)}:
        raise ValueError("Missing or repeated frame")
    for choices in data.values():
        if not isinstance(choices,list) or len(choices)>2:
            raise ValueError("Too many choices")
        for item in choices:
            if not isinstance(item,list) or len(item)!=4 or not all(isinstance(s,str) and s.strip() for s in item[1:]):
                raise ValueError("Missing description, alternative or prediction")
            b=item[0]
            if not isinstance(b,list) or len(b)!=4 or not all(type(v) in (float,int) for v in b):
                raise ValueError("Invalid bounds")
            if not (0<=b[0]<b[2]<=520 and 0<=b[1]<b[3]<=420):
                raise ValueError(f"Outside image: {b}")


def load_panel():
    if sha(DIR/"key.json")!=KEY or sha(DIR/"design.json")!=PROTOCOL:
        raise ValueError("Inputs changed")
    key=read(DIR/"key.json")
    if key["orders"]!=design():
        raise ValueError("Shuffle mismatch")
    for c in CODES:
        if sha(imagepath(c))!=key["firstSha256"][c]:
            raise ValueError("Image changed")
    panel={c:{} for c in CODES}
    for r,seq in key["orders"].items():
        data=read(DIR/f"reader-{r}.json")
        validate(data)
        for i,k in enumerate(seq,1):
            for rank,row in enumerate(data[f"{i:02}"],1):
                panel[k][r+"."+str(rank)]=row
    return panel


def centre(b):
    return [(b[0]+b[2])/2,(b[1]+b[3])/2]


def iou(a,b):
    def area(r):
        return (r[2]-r[0])*(r[3]-r[1])
    inside=max(0,min(a[2],b[2])-max(a[0],b[0]))*max(0,min(a[3],b[3])-max(a[1],b[1]))
    return inside/(area(a)+area(b)-inside)


def groups(records,threshold=.2,first=False,near=False):
    items=sorted(k for k in records if not first or k.endswith(".1"))
    qualified=[]
    for n in range(5,0,-1):
        for ids in itertools.combinations(items,n):
            if len({v.split(".")[0] for v in ids})!=n:
                continue
            if any(set(ids).issubset(hit["ids"]) for hit in qualified):
                continue
            windows=[records[k][0] for k in ids]
            pair=list(itertools.combinations(windows,2))
            overlaps=[iou(a,b) for a,b in pair]
            if not (all(dist(centre(a),centre(b))<=25 for a,b in pair) if near else
                    all(value>=threshold for value in overlaps)):
                continue
            qualified.append(dict(ids=ids,score=sum(overlaps),minimum=min(overlaps,default=None),
                                  representative=[median(v) for v in zip(*windows)]))
    return sorted(qualified,key=lambda row:(-len(row["ids"]),-row["score"],row["ids"]))


def top(hits):
    return len(hits[0]["ids"]) if hits else 0


def run():
    panel=load_panel()
    rows={}
    for c,marks in panel.items():
        main=groups(marks)
        rows[c]={"total":len(marks),"box20":top(main),"box10":top(groups(marks,.1)),
                 "box35":top(groups(marks,.35)),"first":top(groups(marks,first=True)),
                 "centre":top(groups(marks,near=True)),
                 "allMajorities":[g for g in main if len(g["ids"])>=3],
                 "best":main[0] if main else None}
    report={"key":KEY,"design":PROTOCOL,"readers":{r:sha(DIR/f"reader-{r}.json") for r in READERS},
            "rows":rows,"counts":{k:{m:sum(rows[c][m]>=3 for c in set_) for m in
                                    ("box20","box10","box35","first","centre")}
                               for k,set_ in [("prior","ABCDE"),("control","FGHIJ")]}}
    return report


if __name__=="__main__":
    report=run()
    dest=DIR/"scores.json"
    serial=json.dumps(report,indent=2)+"\n"
    if dest.exists() and dest.read_text()!=serial:
        raise ValueError("Check prior result")
    if not dest.exists():
        dest.write_text(serial)
    for k,row in report["rows"].items():
        print(k,row["total"],*(row[m] for m in ("box20","box10","box35","first","centre")),
              [g["ids"] for g in row["allMajorities"]])
    print(report["counts"])
