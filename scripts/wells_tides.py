"""Read the six IHM tables as printed; test fixed hours, not ancient water levels."""
from __future__ import annotations

import bisect
import calendar
from collections import Counter
import datetime as dt
from hashlib import sha256
import math
from pathlib import Path
import re
import subprocess
from xml.etree import ElementTree as ET

YEAR = 2026
MONTHS = "Ene Feb Mar Abr May Jun Jul Ago Set Oct Nov Dic".split()
START = dt.date(YEAR,1,1)
DAY = 1440
STATIONS = {"petri":(["petri.pdf","petri2.pdf","petri3.pdf"],6+12.5/60),
            "cadiz":(["cadiz1.pdf","cadiz2.pdf","cadiz.pdf"],6+17.2/60)}


def extract(path,part):
    # The PDF text stream interleaves months and dates. Pair clock and height by physical row.
    raw = subprocess.check_output(["pdftotext","-q","-bbox",path,"-"])
    page = ET.fromstring(raw.replace(b"\x08",b"")).find(".//{*}page")
    if page is None or abs(float(page.get("width"))-595.276)>.01:
        raise ValueError(f"{path}: unknown table layout")
    grid,dates = {},{}
    for word in page.findall("{*}word"):
        x,y = float(word.get("xMin")),float(word.get("yMin"))
        s = word.text
        if not (114<y<760):
            continue
        col = round((x-86)/59.55)
        row = math.floor((y-114)/40)
        day = row+1+15*(col%2)
        month = part*4+col//2+1
        if not 0<=col<8 or day>calendar.monthrange(YEAR,month)[1]:
            raise ValueError(f"{path}: bad cell {x} {y} {s}")
        date = dt.date(YEAR,month,day)
        if re.fullmatch(r"[0-9]{1,2}",s):
            if day!=int(s) or date in dates:
                raise ValueError(f"{path}: unexpected row label {date}, {s}")
            dates[date]=True
            continue
        if s in "LMXJVSD":
            if s!="LMXJVSD"[date.weekday()]:
                raise ValueError(f"{path}: check weekday {date}, {s}")
            continue
        cell = grid.setdefault(date,({},{}))
        if re.fullmatch(r"(?:[01][0-9]|2[0-3]):[0-5][0-9]",s):
            items = cell[0]
            value = 60*int(s[:2])+int(s[-2:])
        elif re.fullmatch(r"-?[0-9],[0-9]{2}",s):
            items = cell[1]
            value = int(s.replace(",",""))
        else:
            raise ValueError(f"{path}: bad entry {s} at {date} {x} {y}")
        if y in items:
            raise ValueError(f"{path}: duplicate cell")
        items[y]=value
    if len(dates)!=sum(calendar.monthrange(YEAR,m)[1] for m in range(1+part*4,5+part*4)) or dates.keys()!=grid.keys():
        raise ValueError(f"{path}: dates missing")
    result=[]
    for date in sorted(grid):
        times,heights=grid[date]
        if len(times)!=len(heights) or len(times) not in (3,4):
            raise ValueError(f"{date}: ambiguous events")
        for t,h in zip(sorted(times),sorted(heights)):
            if abs(t-h)>.5:
                raise ValueError(f"{date}: check baseline {t} and {h}")
            result.append(((date-START).days*DAY+times[t],heights[h]))
    return result


def events(base,station):
    pairs = [p for i,name in enumerate(STATIONS[station][0]) for p in extract(base/name,i)]
    ts,z = zip(*pairs)
    if any(not 250<=b-a<=495 for a,b in zip(ts,ts[1:])):
        raise ValueError("Check time interval and ordering")
    sign = [b>a for a,b in zip(z,z[1:])]
    if any(a==b for a,b in zip(sign,sign[1:])) or any(abs(a-b)<45 for a,b in zip(z,z[1:])):
        raise ValueError("Check tide alternation and height")
    return pairs


def phase_days(base):
    txt=subprocess.check_output(["pdftotext","-q","-layout",base/"ign.pdf","-"],encoding="utf-8")
    fields=re.findall(r"Luna\s+(llena|nueva)\s+(\w{3})\s+(\d+)\s+\d+\s+\d+",txt)
    groups={"llena":[],"nueva":[]}
    for typ,month,day in fields:
        groups[typ].append((dt.date(YEAR,MONTHS.index(month)+1,int(day))-START).days)
    if list(map(len,groups.values()))!=[13,12] or groups["llena"][6]!=180:
        raise ValueError("Check phase calendar")
    return groups


def classify(pairs,times,minute):
    i=bisect.bisect_left(times,minute)
    if i<len(times) and times[i]==minute:
        neighbour=pairs[i-1 if i else 1][1]
        return "turn","low" if neighbour>pairs[i][1] else "high"
    if i==0 or i==len(times):
        return "missing","missing"
    a,b=pairs[i-1],pairs[i]
    ebb=a[1]>b[1]
    near="neither"
    if min(minute-a[0],b[0]-minute)<=60:
        near="low" if ((minute-a[0]>b[0]-minute)==ebb) else "high"
    return ("ebb" if ebb else "flood"),near


def windows(states,n):
    valid=[states[i:i+n] for i in range(len(states)-n+1) if "missing" not in states[i:i+n]]
    hits=[v.count("ebb") for v in valid]
    return {"n":n,"windows":len(valid),"onlyEbb":hits.count(n),"onlyFlood":sum(v.count("flood")==n for v in valid),
            "minEbb":min(hits),"maxEbb":max(hits)}


def counts(rows):
    return {"phase":dict(Counter(a for a,b in rows)),"withinHour":dict(Counter(b for a,b in rows))}


def station_check(base,station,groups):
    pairs=events(base,station)
    times,z=zip(*pairs)
    delay=round(4*STATIONS[station][1])
    def at(day,hour):
        return classify(pairs,times,day*DAY+delay+60*hour)
    def visit(h):
        rows=[at(day,h) for day in range(365)]
        return {**counts(rows),"phases":{k:counts([rows[d+j] for d in days for j in range(-2,3)])
                                         for k,days in groups.items()}}
    night=[at(day,0)[0] for day in range(365)]
    marked={}
    for k,days in groups.items():
        marked[k]=[{"date":(START+dt.timedelta(days=d)).isoformat(),
                    "midnights":[night[d+j] for j in range(-2,3)]} for d in days]
    return {"events":len(times),"heightRangeCm":[min(z),max(z)],"maxSuccessiveCm":max(abs(a-b) for a,b in zip(z,z[1:])),
            "delayMinutes":delay,"first":pairs[0],"last":pairs[-1],
            "eventHash":sha256(str(pairs).encode()).hexdigest(),
            "clockHours":{str(h):visit(h) for h in range(-6,19,3)},
            "runs":[windows(night,n) for n in (3,5,15,30)],"lunarWindows":marked,
            "midnight": "".join(a[0].upper() for a in night)}
