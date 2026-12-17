"""Audit the Sibari date lineage, channel wording and restored treaty heading."""
from __future__ import annotations

import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import re
from xml.etree import ElementTree as ET

import atlas_offsets as o
import helike_names as hn
from helike_event import PHASE, ROOT, encode
from source_archive import CACHE, read_index, validate

BASE = CACHE/"sybaris"
INPUT = PHASE/"sybaris-inputs.json"
OUT = PHASE/"sybaris-check.json"
TEXT = PHASE/"sybaris-greek.json"
STRABO = "gades/data/tlg0099/tlg001/tlg0099.tlg001.perseus-grc2.xml"


def packet(originals=None):
    data = json.loads(INPUT.read_bytes())
    if data["caseId"]!="sybaris" or len(data["files"])!=19:
        raise ValueError("Check dossier")
    index = read_index()
    for name,row in data["files"].items():
        if (not re.fullmatch(r"[a-z0-9-]+\.(pdf|html|xml)",name) or not row["url"].startswith("https://")
                or not re.fullmatch("[0-9a-f]{64}",row["sha256"]) or not 0<row["bytes"]<200_000_000):
            raise ValueError("Check file identity")
        spec = row["bytes"],row["sha256"]
        if spec[0] > 1048576 and index.get("sybaris/"+name)!=spec:
            raise ValueError("Check private archive entry for "+name)
        if spec[0]<=1048576 or (BASE/name).exists():
            validate(BASE/name,spec)
        if originals and spec[0]>1048576:
            validate(originals/name,spec)
    return data


def rates(data):
    rows = data["rates"]
    if ([r[0] for r in rows]!=list(range(22,31)) or
            [(r[0],r[6]) for r in rows if r[6] is not None]!=[(24,1325),(29,2670)]):
        raise ValueError("Expected full Table 2 and two explicit substitutions")
    report = []
    for key,material,bp,sd,cal,spread,replacement,move,given in rows:
        if not (material and 0<sd<bp<5000 and 0<spread<cal<5000 and -10<move<10 and -5<given<5):
            raise ValueError("Bad Table 2 units")
        used = cal if replacement is None else replacement
        # Allow ±0.005 m, half a year and half of the last reported rate decimal.
        ratios = [1000*(move+dz)/(used+dt) for dz in (-.005,.005) for dt in (-.5,.5)]
        ok = min(ratios)<=given+.005 and max(ratios)>=given-.005
        report.append({"n":key,"calBPSummary":cal,"ageForRate":used,"derivedMmPerYr":round(1000*move/used,4),
                       "printed":given,"agreesAllowingRounding":ok})
    return report


def match(data):
    if [r[0] for r in data["lyon"]]!=["Ly-878","Ly-879"]:
        raise ValueError("Check laboratory sequence")
    matches = {}
    for lab,kind,bp,sd,label in data["lyon"]:
        if not kind or 1950-bp!=label or not 0<sd<bp:
            raise ValueError("Check printed age")
        ids = [row[0] for row in data["rates"] if row[1]=="Casa Bianca "+kind and row[2:4]==[bp,sd]]
        if len(ids)!=1:
            raise ValueError("Unresolved site, age, material or uncertainty")
        matches[lab] = ids[0]
    return matches


def ages(data):
    curves,pins = o._curves(o.c.CACHE)
    rows = data["rates"]
    # No atmospheric calibration of the lagoon shell; no invented local reservoir.
    def one(row):
        age,sigma = row[2:4]
        curve = curves["IntCal20"]
        d = o.c.calibrate(curve,o.TERRESTRIAL,.25,age,sigma)
        annual = o.c.calibrate(curve,o.TERRESTRIAL,1,age,sigma)
        bounds,mass = d.hpd(o.c.HPD_LEVEL)
        assert mass>=o.c.HPD_LEVEL
        tests = {}
        for year in (720,510,444,347):
            at = o._older_than_cutoff(year)
            value = d.interval_mass(at,55000)
            error = abs(value-annual.interval_mass(at,55000))
            assert error < .0001
            tests[str(year)] = [round(value,6),float(f"{error:.3g}")]
        return {"hpd95_45Signed":o.g._hpd_signed_years(bounds),"calBPEdges":bounds,
                "olderThanBCEMassAndGridDelta":tests}
    return {"IntCal20":pins["IntCal20"],"condition":"Printed carbon age used as conventional ±1 SD; "
            "unknown normalization, wood age and context. Flat calendar grid 0.25 yr; BCE negative. "
            "Older means before the entire named year. Material-age sensitivity only.",
            "D3_29_wood":one(rows[7]),"D1_22_charcoal":one(rows[0])}


def heading(path):
    doc = ET.parse(path)
    ns = hn.passage.greek.TEI
    body = doc.find('.//tei:div[@type="edition"]/tei:ab',ns)
    if body is None or [lb.get("n") for lb in body.findall("tei:lb",ns)]!=list(map(str,range(1,12))):
        raise ValueError("Check Greek edition and eleven lines")
    # These line openings have no internal styling. Do not silently drop inline spans.
    lines = [*body]
    if [node.tag.split("}")[-1] for node in lines[:5]]!=["lb","hi","lb","lb","lb"]:
        raise ValueError("Review inline markup")
    heading = [(lb.tail or "").strip() for lb in lines[2:4]]
    if any(not re.fullmatch(r"\[[^\[\]]+\][^\[\]]+\[[^\[\]]+\]‒",s) for s in heading):
        raise ValueError("Lost editorial brackets")
    surviving = [re.sub(r"\[[^\[\]]+\]|‒","",s).strip() for s in heading]
    norm = hn.passage.greek.normalize_greek
    if list(map(norm,surviving))!=["εναιον","ναι αθε"] or "μυτιλ" not in norm(heading[0]):
        raise ValueError("Recheck letters and supplied name")
    return {"edition":"IG I³ 67, 2–3","outsideBrackets":surviving,"mytileneSupplied":True,
            "partnerIdentifiedBySurvivingHeading":False}


def audit(data):
    concord = (BASE/"concord.html").read_text()
    treaty = (BASE/"treaty.html").read_text()
    if not ("IG I² 53" in concord and ">IG I³ 67</a>" in concord and "B 4750" in treaty
            and "Συβαρῖ-" in treaty and "σύνμαχοι" in treaty):
        raise ValueError("Recheck public catalogues")
    return {"inputSha256":sha256(INPUT.read_bytes()).hexdigest(),"crosswalk":match(data),
            "identityLimit":"Matching published fields, not independent samples or a verified custody chain.",
            "rateTest":rates(data),"ages":ages(data),"athenianHeading":heading(BASE/"ig67.xml"),
            "eventDated":False,"diversionDemonstrated":False,"transmissionProven":False}


def fingerprint(paths):
    rows = (p.name+" "+sha256(p.read_bytes()).hexdigest()+"\n" for p in sorted(paths,key=lambda p:p.name))
    return sha256("".join(rows).encode()).hexdigest()


def nearby(words,refs,left,right,limit):
    if not 0<limit<=250 or not words or len(words)!=len(refs):
        raise ValueError("Check window and token references")
    indexes = [i for i,t in enumerate(words) if right.search(t)]
    return [[i,refs[i],t,j,refs[j],words[j]] for i,t in enumerate(words) if left.search(t)
            for j in indexes if abs(j-i)<=limit]


def greek(data,archive):
    folder = hn.passage.greek.DEFAULT_CORPUS
    corpus = [p for _,p in hn.passage.greek.greek_files(folder)]
    corpus += list((CACHE/"syracuse/data").rglob("*.perseus-grc*.xml"))
    corpus.append(folder/"data/tlg0032/tlg001/tlg0032.tlg001.perseus-grc2.xml")
    index = read_index()
    for name in index:
        if name.startswith("syracuse/data/"):
            src = archive/name
            validate(src,index[name])
            if CACHE/name not in corpus:
                corpus.append(src)
    late = archive/STRABO
    validate(late,index[STRABO])
    cfg = data["corpus"]
    if (len(corpus)!=255 or len(set(hn.title_id(p) for p in corpus))!=255 or
            fingerprint(corpus)!=cfg["panelSha256"] or fingerprint([late])!=cfg["straboSha256"]):
        raise ValueError("Check Greek roster against frozen sources")
    hits,sections,total = [],{},0
    islands,ships,places = {},{},{}
    probes = [(islands,r"^(νησιωτ|νησωτ)",r"^ηπειρωτ",24),
              (places,r"^(αθων|αθωσ|αθω|αθου)$",r"^ελλησποντ",26),
              (ships,r"δι[ωο]ρυ[χγξ]",r"τριηρ",250)]
    for p in sorted(corpus,key=lambda p:p.name)+[late]:
        name = hn.title_id(p)
        words,refs = hn.read_text(hn.get_text(p))
        if p!=late:
            total += len(words)
            for result,left,right,limit in probes:
                found = nearby(words,refs,re.compile(left),re.compile(right),limit)
                if found:
                    result[name] = found
            hits += [[name,i,refs[i],w] for i,w in enumerate(words) if w.startswith(tuple(cfg["prefixes"]))]
        if name in cfg["sections"]:
            sections[name] = hn.passage.inspect(words,refs,cfg["sections"][name])
    if set(sections)!=set(cfg["sections"]) or total!=2629309:
        raise ValueError("Changed Greek sections or token denominator")
    return {"inputSha256":sha256(INPUT.read_bytes()).hexdigest(),"panelEditions":len(corpus),
            "normalizedTokens":total,"mode":"Case, diacritic and final sigma folding. Notes and bibliography "
            "excluded. Stems are not named-entity resolution. Strabo checked separately, not counted.",
            "columns":["work","token0","location","form"],"stemHits":hits,
            "nearbyColumns":["left0","leftSection","leftForm","right0","rightSection","rightForm"],
            "athosHellespont26":places,
            "islandMainland24":islands,"digTrireme250":ships,
            "triremeWindowCounts":{radius:sum(abs(r[0]-r[3])<=int(radius) for rows in ships.values() for r in rows)
                           for radius in ("12","25","75","250")},
            "hitCounts":dict(Counter(r[0] for r in hits)),"sectionSHA256":sections}


def output(path,doc,check):
    body = encode(doc)+"\n"
    if check:
        if path.read_text()!=body:
            raise ValueError("Mismatch: "+path.name)
    else:
        path.write_text(body)


if __name__=="__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--check",action="store_true")
    p.add_argument("--originals",type=Path,help="Verify all large Sybaris PDFs here")
    p.add_argument("--text-root",type=Path,help="Run the Greek inventory too, using restored syracuse/data and Greek Strabo")
    args = p.parse_args()
    meta = packet(args.originals)
    output(OUT,audit(meta),args.check)
    if args.text_root:
        output(TEXT,greek(meta,args.text_root),args.check)
