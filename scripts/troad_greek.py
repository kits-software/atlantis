"""Contrast exact Homeric strings with short clusters in the frozen 255-edition panel."""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path
from xml.etree import ElementTree as ET

from helike_event import PHASE, encode
import helike_names as hn
from source_archive import CACHE, read_index, validate
from sybaris import STRABO, fingerprint
import kerne_text as k

DESIGN = PHASE/"troad-design.json"
OUT = PHASE/"troad-greek.json"


ANCHORS = {
    "tlg0059.tlg004":{"110a":["αμμος και πηλος"],"111a":["περιρρειν τον αερα προς τη ηπειρω"],
                      "111d":["υπο γην","θερμων υδατων και ψυχρων","υγρου πηλου"],
                      "111e":["εν σικελια"],"114d":["ου πρεπει νουν εχοντι ανδρι"]},
    "tlg0059.tlg012":{"245a":["ποιησις","σωφρονουντος ηφανισθη"]},
    "tlg0059.tlg022":{"340a":["τον σκαμανδρον","τον σιμοεντα","σχωμεν","σιμωνιδην εκπερση"]},
    "tlg0059.tlg027":{"539b":["επι τειχομαχια"]},
    "tlg0059.tlg030":{"391b":["προς τον ποταμον","μαχεσθαι"]},
    "tlg0059.tlg031":{"22d":["εν τοις ορεσιν","νομης"],"23a":["γραμμασι","αγραμματους"],
                      "24e":["λιβυης","ασιας"],"25d":["ατλαντις νησος","δυσα ηφανισθη","πηλου"]},
    "tlg0059.tlg032":{"108e":["λιβυης και ασιας","απορον πηλον"],
                      "109d":["ονοματα σεσωται","εργα","ηφανισθη","ορειον και αγραμματον"],
                      "113e":["υδατα μεν διττα","θερμον ψυχρον"]},
    "tlg0059.tlg034":{"677b":["ορειοι","νομης"],"677c":["πεδιοις πολεις","προς θαλαττη"],
                      "682b":["ιλιον","ποταμους πολλους","κατακλυσμον"],
                      "706d":["οδυσσευς","αγαμεμνονα"],"707b":["σαλαμινα"],"707c":["μαραθωνι","πλαταιαις","αρτεμισιον"]}}


def roster(root):
    folder = hn.passage.greek.DEFAULT_CORPUS
    corpus = [p for _,p in hn.passage.greek.greek_files(folder)]
    corpus += list((CACHE/"syracuse/data").rglob("*.perseus-grc*.xml"))
    corpus.append(folder/"data/tlg0032/tlg001/tlg0032.tlg001.perseus-grc2.xml")
    for name,spec in read_index().items():
        if name.startswith("syracuse/data/") or name==STRABO:
            validate(root/name,spec)
            if name!=STRABO and CACHE/name not in corpus:
                corpus.append(root/name)
    pins = json.loads((PHASE/"sybaris-inputs.json").read_bytes())["corpus"]
    if (len(corpus)!=255 or len({hn.title_id(p) for p in corpus})!=255
            or fingerprint(corpus)!=pins["panelSha256"] or fingerprint([root/STRABO])!=pins["straboSha256"]):
        raise ValueError("Check Greek roster")
    return sorted(corpus,key=lambda p:p.name),pins


def events(words,probes):
    hits = []
    for key in "PIT":
        first,second,limit = probes[key]
        for i,t in enumerate(words):
            if not t.startswith(first):
                continue
            for j in range(max(0,i-limit),min(len(words),i+limit+1)):
                if not words[j].startswith(second):
                    continue
                a,b = sorted((i,j))
                hits.append((a,b,key))
                if key=="T":
                    for w in range(max(0,b-15),min(len(words),a+16)):
                        if words[w].startswith(tuple(probes["W"])):
                            hits.append((min(a,w),max(b,w),"H"))
    for key in "GM":
        hits.extend((i,i,key) for i,t in enumerate(words) if t in probes[key])
    return sorted(set(hits))


def span(hits,keys):
    # For each possible left edge the earliest end per required group minimizes width.
    stops, best = {}, None
    for start,end,k in reversed(hits):
        if k not in keys:
            continue
        stops[k] = min(end,stops.get(k,end))
        if len(stops)==len(keys):
            stop = max(stops.values())
            cand = (stop-start+1,start,stop)
            if best is None or cand<best:
                best = cand
    return best


def runs(words,refs,work,epic,verses,index):
    for i in range(len(words)-3):
        for j in index.get(tuple(words[i:i+4]),[]):
            if i and j and words[i-1]==epic[j-1]:
                continue
            n = 4
            while i+n<len(words) and j+n<len(epic) and words[i+n]==epic[j+n]:
                n += 1
            yield [work,refs[i],refs[i+n-1],verses[j],verses[j+n-1],n,i,j]


def later(path):
    doc = ET.parse(path)
    results = {}
    for b,c,n,phrases in [
        (2,3,6,["περὶ ἧς ἐκεῖνος","ὁ πλάσας αὐτὴν ἠφάνισεν","ὡς ὁ ποιητὴς τὸ τῶν Ἀχαιῶν τεῖχος"]),
        (13,1,36,["οὐδʼ ἐγένετο","ὁ δὲ πλάσας ποιητὴς ἠφάνισεν","ὡς Ἀριστοτέλης φησίν"])]:
        text = k.body(k.section(doc,("book",b),("chapter",c),("section",n)))
        results[f"{b}.{c}.{n}"] = {**k.check(text,phrases),"aristotleStem":sum(t.startswith("αριστοτελ") for t in k.tokens(text))}
    return results


def later_markers(words,refs,name):
    # Post-hoc control: keep personal and civic freedom apart in the manual reading.
    count,prior = Counter(),[]
    forms = {("υστερω",p,"χρονω") for p in ("δε","δ")}
    forms.update(("χρονω",p,x) for p in ("δε","δ") for x in ("υστερω","υστερον"))
    for i,t in enumerate(words):
        if t not in {"υστερον","χρονω","υστερω"}:
            continue
        chunk = tuple(words[i:i+3])
        if chunk in forms:
            kind = " ".join(chunk)
        elif t=="υστερον" and len(chunk)>=2 and chunk[1] in ("δε","δ"):
            kind = "υστερον δε/δ"
        else:
            continue
        count[kind] += 1
        for j in range(i-1,max(-1,i-101),-1):
            if "λευθερ" in words[j]:
                prior.append([name,refs[i],kind,refs[j],words[j],i-j])
                break
    return count,prior


def build(root):
    design = json.loads(DESIGN.read_bytes())
    digest = sha256(DESIGN.read_bytes()).hexdigest()
    if digest!="e4e4d63c2bfcff965fa7d7203c7b926de81b2eacc4877584f38eb982f1173245":
        raise ValueError("Check screen definition")
    corpus,pins = roster(root)
    il = next(p for p in corpus if hn.title_id(p)=="tlg0012.tlg001")
    epic,verses = hn.read_text(hn.get_text(il))
    index = defaultdict(list)
    for i in range(len(epic)-3):
        index[tuple(epic[i:i+4])].append(i)
    salience = {"φιτρων και λαων":[verses[i] for i,t in enumerate(epic) if epic[i:i+3]==["φιτρων","και","λαων"]]}
    groups = design["sets"]
    pilots = {key:[] for key in groups}
    all_runs,details,excerpts = [],{},{}
    secondary,context,transition = [],{},{}
    variants,prior = Counter(),[]
    total,plato,works = 0,0,0
    for p in corpus:
        name = hn.title_id(p)
        words,refs = hn.read_text(hn.get_text(p))
        total += len(words)
        counts,recent = later_markers(words,refs,name)
        variants.update(counts)
        prior.extend(recent)
        transitions = [i for i in range(len(words)-2) if words[i]=="υστερω" and words[i+1:i+3]==["δε","χρονω"]]
        if transitions:
            transition[name] = len(transitions)
        if name.startswith("tlg0059."):
            works += 1
            plato += len(words)
            all_runs.extend(runs(words,refs,name,epic,verses,index))
        for i,t in enumerate(words):
            if t=="ηφανισθη":
                fragment = " ".join(words[max(0,i-15):i+8])
                starts = [i-j for j in transitions if 0<i-j<=50]
                secondary.append([name,refs[i],i,min(starts) if starts else None,sha256(fragment.encode()).hexdigest()])
        # These anchors are post-screen reading checks, not discovery criteria.
        for locus,fragments in ANCHORS.get(name,{}).items():
            part = " ".join(x for x,r in zip(words,refs,strict=True) if r==locus)
            context[name+":"+locus] = k.check(part,fragments)
        hits = events(words,design["probes"])
        if name in {"tlg0059.tlg004","tlg0059.tlg031","tlg0059.tlg032"}:
            details[name] = [[key,a,b,refs[a],refs[b],words[a],words[b]] for a,b,key in hits]
        for key in groups:
            best = span(hits,key)
            if best and best[0]<=max(design["windows"]):
                n,a,b = best
                pilots[key].append([name,n,a,b,refs[a],refs[b]])
        if name.startswith("tlg0059."):
            for i,t in enumerate(words):
                if t.startswith("εκπερσ"):
                    excerpts[f"{name}:{refs[i]}"] = [t,i]
    if (total,works,plato)!=(2629309,36,574550):
        raise ValueError(f"Check totals {total} {works} {plato}")
    sensitivity = {key:[sum(row[1]<=n for row in rows) for n in design["windows"]] for key,rows in pilots.items()}
    return {"panelSha256":pins["panelSha256"],"designSha256":digest,"editions":len(corpus),"tokens":total,
            "worksUnderPlato":works,"platoTokens":plato,"iliadTokens":len(epic),
            "afterScreenVariantCounts":dict(variants),"freedomWithin100Before":prior,
            "afterScreenLaterCounts":transition,"disappearedColumns":"work; section; offset; preceding later-marker distance within 50 tokens or null; context SHA-256",
            "afterScreenExactDisappeared":secondary,"afterScreenContext":context,
            "strabo":later(root/STRABO),"sackStemPlato":excerpts,"sharedIliadFormula":salience,
            "runCounts":{str(n):sum(row[5]>=n for row in all_runs) for n in (4,5,6,8,12)},
            "runsFormat":"work; Plato start/end; Iliad start/end; token count; both start offsets from zero",
            "alignedRuns":all_runs,"windows":design["windows"],"qualifyingEditions":sensitivity,
            "spanColumns":"work; inclusive length; start and end offsets; start and end references; at most 4000",
            "spans":pilots,"eventColumns":"key, start and end offsets, references and tokens","events":details}


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--restored",type=Path,required=True)
    parser.add_argument("--check",action="store_true")
    args = parser.parse_args()
    output = encode(build(args.restored))+"\n"
    if args.check:
        if OUT.read_text()!=output:
            raise SystemExit("Greek screen mismatch")
    else:
        OUT.write_text(output)
