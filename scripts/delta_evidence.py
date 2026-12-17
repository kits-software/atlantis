"""Distinguish a shipping register from its later text and partial translation."""
from collections import Counter
from hashlib import sha256
import argparse
import json
from pathlib import Path
import re
from xml.etree import ElementTree as ET

from helike_event import ROOT, PHASE, encode
from source_archive import read_index, validate

BASE = ROOT/"sources/cache/open-data/delta"
INPUT = PHASE/"delta-inputs.json"
OUT = PHASE/"delta-papyrus.json"


def inputs():
    meta = json.loads(INPUT.read_bytes())
    index = read_index()
    if meta["caseId"] != "delta" or len(meta["files"]) != 15:
        raise ValueError("Check source set")
    for name, row in meta["files"].items():
        if Path(name).name != name or not row["url"].startswith("https://"):
            raise ValueError("Check source name or URL")
        spec = row["bytes"], row["sha256"]
        if spec[0] > 1048576 and index.get("delta/"+name) != spec:
            raise ValueError("Archive index changed")
        if spec[0] <= 1048576 or (BASE/name).exists():
            validate(BASE/name, spec)
    return meta


def groups(root, kind):
    div, = root.findall(f".//{{*}}div[@type='{kind}']")
    pages = []
    for ab in div.findall(".//{*}ab"):
        page = None
        for child in ab:
            tag = child.tag.rsplit("}", 1)[-1]
            if tag == "pb":
                page = []
                pages.append((child.attrib["n"], page))
            elif tag == "lb" and page is not None:
                page.append([child.attrib["n"], child.tail or ""])
            elif page:
                if tag != "note":
                    page[-1][1] += "".join(child.itertext())
                page[-1][1] += child.tail or ""
            elif tag not in {"note", "head"}:
                raise ValueError("No line context for "+tag)
    return pages


def profile(label, rows):
    counts = Counter(k for k, s in rows)
    return {"label": label, "lines": len(rows), "distinctLabels": len(counts),
            "alphabeticLines": sum(bool(re.search("[א-תa-zA-Z]", s)) for k, s in rows),
            "labelsSha256": sha256("\n".join(k for k, s in rows).encode()).hexdigest()}


def common(a, b):
    return sum((Counter(k for k, s in a) & Counter(k for k, s in b)).values())


def line(rows, label):
    item, = (s for k, s in rows if k == label)
    return item.strip()


def aramaic(rows):
    # A line filter, not readings of damaged signs or a census of vessels.
    def terms(values):
        return {word: sum(bool(re.search(r"(?<![א-ת�])"+word+r"(?![א-ת�])", s)) for s in values)
                for word in ("למצרינ", "לימא", "נתרא", "יוני")}
    values = [re.sub("[\u0300-\u036f⸢⸣]", "", s) for _, s in rows]
    return {"includingSquareBrackets": terms([s.replace("[", "").replace("]", "") for s in values]),
            "squareContentMasked": terms([re.sub(r"\[[^\]]*(?:\]|$)", "�", s) for s in values]),
            "excludingBracketBearingLines": terms([s for s in values if not re.search(r"[\[\]]", s)])}


def build():
    meta = inputs()
    for name in ("berlin-e.xml", "berlin.xml"):
        summary, = ET.parse(BASE/name).findall(".//{*}summary")
        if "See ID 306611" not in summary.text:
            raise ValueError("Check catalogue cross-reference")
    root = ET.parse(BASE/"berlin-series.xml")
    ed, tr = (groups(root, kind) for kind in ("edition", "translation"))
    if ([a for a, _ in ed] != ["Recto", "Verso", "Recto Palimpsest", "Verso Palimpsest"]
            or [a for a, _ in tr] != ["Recto", "Verso", "Verso"]):
        raise ValueError("Check block labels and order")
    r, v, t = ed[2][1], ed[3][1], tr[2][1]
    if not ("[יו]ני" in line(r, "Bpal i09") and line(v, "Bpal i09") == "[...]"
            and "[Io]nian" in line(t, "Bpal i09") and "יוני [פסל" in line(r, "Cpal ii04")
            and "Ionian of [PSL" in line(t, "Cpal ii04")
            and "למצרינ" in line(r, "Dpal i11") and "נתרא" in line(v, "Epal i12")):
        raise ValueError("Recheck side, direction and restored qualifiers")
    return {"edition": "Moore and Lepper, Berlin P. 13446, TEI 306611, CC BY-SA 3.0. Line counts are calculated.",
            "fileSha256": meta["files"]["berlin-series.xml"]["sha256"],
            "transcription": [profile(*row) for row in ed], "translation": [profile(*row) for row in tr],
            "labelOverlapMultiset": {"lastTranslationWithRectoPal": common(r, t),
                                     "lastTranslationWithVersoPal": common(v, t),
                                     "rectoPalWithVersoPal": common(r, v)},
            "literalLineProbes": {"rectoPal": aramaic(r), "versoPal": aramaic(v)},
            "qualifications": "Literal words after removing damage corners and combining marks. Brackets may supply signs. Blank and duplicate lines retained. No side assignment by label alone; not a vessel count."}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    result = encode(build())+"\n"
    if parser.parse_args().check:
        if result != OUT.read_text():
            raise SystemExit("Check papyrus replay")
    else:
        OUT.write_text(result)
