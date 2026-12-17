"""Replay the catalogue keys, Greek inventory, Latin source claims and date bounds."""
import argparse
from hashlib import sha256
from html import unescape
import json
from pathlib import Path
import re
from xml.etree import ElementTree as ET

from helike_event import PHASE, ROOT, encode
from kerne_text import check, tokens
from source_archive import read_index, validate

BASE = ROOT/"sources/cache/open-data/samos"
INPUT = PHASE/"samos-inputs.json"
OUT = PHASE/"samos-check.json"


def sources():
    data = json.loads(INPUT.read_bytes())
    if data["caseId"] != "samos" or len(data["files"]) != 22:
        raise ValueError("Check Samian packet")
    index = read_index()
    for name, row in data["files"].items():
        if Path(name).name != name or not row["url"].startswith("https://"):
            raise ValueError("Bad record")
        spec = row["bytes"], row["sha256"]
        if spec[0] > 1048576 and index.get("samos/"+name) != spec:
            raise ValueError("Check remote receipt for "+name)
        if spec[0] <= 1048576 or (BASE/name).exists():
            validate(BASE/name, spec)
    return data


def keys(rows):
    if (len(rows)!=5 or any(len(row)!=11 for row in rows)
            or len({row[0] for row in rows})!=5):
        raise ValueError("Check inventory keys, not illustration numbers")
    early = [r for r in rows if r[2] is not None]
    if (len(early)!=4 or {r[2] for r in early}!={f"S.{n}" for n in range(1,5)}
            or {r[3] for r in early}!={f"S{n}" for n in range(1,5)}):
        raise ValueError("Check catalogue join")
    book = {str(r[4]):r[0] for r in early if r[4]}
    if book != {"26":"E 89","27":"E 62","28":"E 90"}:
        raise ValueError("Check Freyer book attribution")
    return {"recordCount":len(rows), "bookCrosswalk":book, "inAubetButNotKeyedBook":[r[0] for r in early if not r[4]],
            "inWellG":[r[0] for r in rows if r[8]=="Well G"],
            "motifConflict":[r[0] for r in early if r[9]!=r[10]],
            "claimLimit":"Only the keyed rows compared. Descriptions transcribed manually. Neither a census nor a count of voyages."}


def edition(number):
    doc = ET.parse(BASE/f"ig{number}.xml")
    sign, = doc.findall(".//{*}idno[@type='signature']")
    part = 1 if number<300 else 2
    if sign.text != f"IG XII 6, {part}, {number}":
        raise ValueError("Wrong inscription")
    ab, = doc.findall(".//{*}div[@type='edition']/{*}ab")
    return ab


def inventory_lines(ab):
    result = []
    for el in ab:
        kind = el.tag.rsplit("}",1)[-1]
        if kind == "lb":
            n = el.get("n")
            if n is None and len(result) not in {0,79}:
                raise ValueError("Unexpected unnumbered line")
            if n is not None and n != str(len(result)+1):
                raise ValueError("Check sequential inventory lines")
            result.append("")
        elif kind != "hi":
            raise ValueError("Check inline markup: "+kind)
        if result:
            result[-1] += el.tail or ""
    if len(result) != 80:
        raise ValueError("Expected 79 numbered or implied lines and a terminal break")
    return result


def inventory():
    lines = inventory_lines(edition(261))
    def clean(first,last):
        # Keep the incomplete final line separate. Brackets supply editorial letters.
        return re.sub(r"–\s*", "", "".join(lines[first-1:last])).translate(str.maketrans("","","[]<>"))
    checks = [
        (13,14,["Διογένης"]),
        (38,41,["βιβλίου τοῦ σεσημασμένου","Πελύσιος","σκάφης χαλκῆς","θεσμοθέτας","ἀνδριαντίσκοι","ἱππίσκος χαλκοῦς"]),
        (48,50,["κλιντηρίσκος ἐλέφαντι ποικίλος οὐκ ἦν","Μαιάνδριος Χάροπος","δίφρος","Ἡρόδοτος Ζήνωνος Ἥρηι"]),
        (54,55,["πρόχοι χαλκαῖ","βουλήν","κύκλος χαλκοῦς"])]
    found = {f"{a}–{b}":check(clean(a,b),anchors) for a,b,anchors in checks}
    def patronymic(n, word):
        return check(" ".join(edition(n).itertext()),[word,"Ὑβλησίο"])
    probes = {stem:[tok for tok in tokens(clean(1,79)) if tok.startswith(stem)]
              for stem in ("κωλαι","κολαι","ταρτησσ","γρυπ","αμασι","ηροδοτ","μαιανδρ","ελεφαντ")}
    return {"edition":"BBAW IG XII 6,1 261. Edition text only; line 1 implied. Restored letters admitted; superscripts excluded.",
            "inventory":found,"stemHits":probes,
            "otherHyblesiosPatronymics":{"895":patronymic(895,"Ἀστυάνακτος"),"659":patronymic(659,"Ἡγησαγόρηι")}}


def latins():
    html = (BASE/"pliny.html").read_bytes().decode("utf-8")
    passage, = re.findall(r'<A NAME="7">(.*?)</TR>',html,re.S)
    latin = " ".join(unescape(re.sub("<[^>]+>"," ",passage)).split())
    pliny = "Carteia, Tartesos a Graecis dicta, mons Calpe"
    code, = re.findall(r"^const D=(.*?);const LN=", (BASE/"mela.html").read_text(), re.M)
    work, = json.loads(code)
    mela, = [v for k,v in work["lang"]["lat"]["sections"] if k=="2.85"]
    phrase = "Carteia, ut quidam putant aliquando Tartesos"
    if pliny not in latin or phrase not in mela:
        raise ValueError("Check attribution in Latin witnesses")
    return {"Pliny NH 3.7":pliny,"Mela, Latin Library extraction 2.85":phrase}


def lags(earliest, latest, intervals=(640,630,620)):
    if earliest < latest:
        raise ValueError("BCE order")
    return [{"lastFillScenarioBCE":x,"yearsBeforeFill":[latest-x,earliest-x]} for x in intervals]


def build():
    meta = sources()
    return {"inputSha256":sha256(INPUT.read_bytes()).hexdigest(),"combKeys":keys(meta["combs"]),
            "ig":inventory(), "latin":latins(),
            "timing":{"conditions":"BCE arithmetic only. Negative = after cutoff. No interpolation or probability.",
                      "fullYearsOnIslandsAndMainland":[2,6],
                      "minimalOffsetMarker":[year+2+6 for year in (631,630)],
                      "minimumOffsetScenario":lags(639,638),"tenYearLiteratureScenario":lags(648,640),
                      "crossCheckB158":lags(670,670,(630,620)),
                      "crossCheckB1127":{"years":[620-540,630-530]}}}


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--check", action="store_true")
    content = encode(build())+"\n"
    if p.parse_args().check:
        if OUT.read_text() != content:
            raise SystemExit("Check inventory replay")
    else:
        OUT.write_text(content)
