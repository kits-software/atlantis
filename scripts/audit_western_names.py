"""Reproduce the exploratory name comparison against the two pinned Greek editions."""

import argparse
import hashlib
import json
import re
import subprocess
import xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path

import freeze_plato_target as target
import scan_preplatonic_greek_concordance as greek

ROOT = Path(__file__).resolve().parents[1]
PHASE = ROOT / "research/phase2"
OUTPUT = PHASE / "western-name-audit.json"
CACHE = ROOT / "sources/cache/open-data"
DCLP = "https://raw.githubusercontent.com/papyri/idp.data/d9387868bbe30de24f4674805b28ae1070029e1b/DCLP/"
HMT = "https://raw.githubusercontent.com/homermultitext/hmt-archive/847a854ca323d346a2609eb6c39ad545f76b11ef/archive/"
RECORDS = {
    "dclp-59974.xml": (DCLP + "59/59974.xml", "260c4dd06a9da34214d42fdc6b8aa8620ecd24c7986e092cf56c83bd12af8b8b"),
    "dclp-60109.xml": (DCLP + "60/60109.xml", "67d152b6be5b795086882bd7cab319368c6e5e7d58c3cfa209ec3a29cf63f1a6"),
    "hmt-venetus18.xml": (HMT + "tei-editions/scholia/VenetusA-Scholia-18.xml", "bf114fb367c45df613c804e6eceb8b3d96473cacbccc82bcbac2b7bf1b8f9e8a"),
    "hmt-venetus18.cex": (HMT + "dse-data/dse-va-scholia18.cex", "cf260af241908ab3a8b007b063352460cfebce8a0c52968edc4faea60224edff"),
}
PATTERNS = {
    "atlas": r"ατλασ|ατλαν\w*|ατλαγεν\w*",
    "gadeira": r"γαδ(?:ει|η|ι)ρ\w*",
    "eumelos": r"ευμηλ\w*",
}
MATCH = re.compile(r"\b(?:" + "|".join(f"(?P<{key}>{v})" for key, v in PATTERNS.items()) + r")\b")


def verified(path, expected):
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != expected:
        raise ValueError(f"Source digest mismatch: {path.name}")
    return data


def require(condition, message):
    if not condition:
        raise ValueError(message)


def papyrus_segments(node):
    # Share the diplomatic branch between the reading and the line audit.
    tag = node.tag.rsplit("}", 1)[-1]
    if tag in {"head", "note", "reg", "corr", "g", "milestone"}:
        return
    if tag in {"supplied", "gap", "unclear", "lb"}:
        yield node
        return
    if node.text:
        yield node.text
    for child in node:
        yield from papyrus_segments(child)
        if child.tail:
            yield child.tail


def papyrus_reading(node):
    text = []
    for part in papyrus_segments(node):
        if isinstance(part, str):
            text.append(part)
        elif part.tag.rsplit("}", 1)[-1] == "lb":
            text.append("" if part.get("break") == "no" else " ")
        else:
            text.append(" […] ")
    return "".join(text)


def supplied_only_line_labels(column):
    # Audit each line occurrence: repeated labels may include a gap-only line.
    labels = []
    label = None
    supplied = surviving = False

    def finish_line():
        if label is not None and supplied and not surviving:
            labels.append(label)

    for part in papyrus_segments(column):
        if isinstance(part, str):
            surviving = surviving or any(char.isalnum() for char in part)
            continue
        tag = part.tag.rsplit("}", 1)[-1]
        if tag == "lb":
            finish_line()
            label = part.get("n")
            supplied = surviving = False
        elif tag == "supplied":
            supplied = supplied or any(char.isalnum() for t in part.itertext() for char in t)
    finish_line()
    return labels


def witnesses():
    files = {f: verified(CACHE / f, sha) for f, (_, sha) in RECORDS.items()}
    records = []
    for key in ("59974", "60109"):
        root = ET.fromstring(files[f"dclp-{key}.xml"])
        date = root.find(".//{*}origDate")
        require(root.findtext(".//{*}idno[@type='dclp']") == key and date is not None, "DCLP record drift")
        records.append({
            "dclp": key, "inventory": root.findtext(".//{*}idno[@type='invNo']"),
            "copyCE": [int(date.attrib[k]) for k in ("notBefore", "notAfter")],
        })
    root = ET.fromstring(files["dclp-59974.xml"])
    columns = root.findall(".//{*}div[@type='edition']/{*}div[@subtype='column']/{*}ab")
    require(len(columns) == 2, "Unexpected 1084 column count")
    text = " ".join(papyrus_reading(c) for c in columns)
    text = re.sub(r"‐\s*", "", " ".join(text.split()))
    require(all(s in text for s in ("Ποσειδέων", "Λύκος", "μακάρων νήσοις")), "1084 positive anchors missing")
    records[0]["bodyNameHits"] = hits(text)
    records[0]["column2SuppliedLineLabels"] = supplied_only_line_labels(columns[1])
    root = ET.fromstring(files["hmt-venetus18.xml"])
    scholion = root.find(".//{*}div[@type='scholion'][@n='167']")
    require(scholion is not None, "Scholion 167 missing")
    reading = " ".join("".join(scholion.itertext()).split())
    credit = reading.split("Ἑλλανικος")[-1].split("Ὑάδες")[0]
    require("18.486" in reading and "Ἑλλανικος" in reading, "Scholion attribution drift")
    require(all(w in credit for w in ("Ἀτλαντικῶν", "Κελαινω", "Ποσειδῶνι", "Λύκων")), "Recheck HMT readings")
    urn = "urn:cts:greekLit:tlg5026.msA.hmt:18.167"
    rows = [r for r in files["hmt-venetus18.cex"].decode().splitlines() if r.startswith(urn + "|")]
    require(len(rows) == 1 and rows[0].endswith(":248v"), "HMT folio drift")
    return {"documents": records, "scholion": urn, "folio": "248v", "reference": "Iliad 18.486",
            "creditedTitleForm": "Ἀτλαντικῶν", "papyrusForm": "Λύκος", "hmtForm": "Λύκων",
            "attribution": "plausible through indirect testimony, direct copying unresolved",
            "sources": {name: {"url": url, "sha256": sha} for name, (url, sha) in RECORDS.items()}}


def hits(text):
    return [[i, m.lastgroup, m.group()] for i, word in enumerate(greek.normalize_greek(text).split())
            for m in MATCH.finditer(word)]


def span(items, required):
    # Shortest inclusive interval in whitespace tokens, independent of fixed window alignment.
    if not required <= {kind for _, kind, _ in items}:
        return None
    return min(items[j][0] - items[i][0] + 1
               for i in range(len(items)) for j in range(i, len(items))
               if required <= {kind for _, kind, _ in items[i:j+1]})


def scan():
    corpus = greek.DEFAULT_CORPUS
    baseline = json.loads(greek.DEFAULT_OUTPUT.read_text())["corpus"]
    commit = greek.corpus_commit(corpus)
    require(commit == baseline["commit"], "Wrong Greek corpus commit")
    files = greek.greek_files(corpus)
    paths = [str(p.relative_to(corpus)) for _, p in files]
    tracked = subprocess.check_output(["git", "-C", str(corpus), "ls-tree", "-r", commit, "--", *paths], text=True)
    blobs = {line.split("\t")[1]: line.split()[2] for line in tracked.splitlines()}
    require(len(blobs) == len(files) == baseline["work_count"], "Greek inventory drift")
    counts = Counter()
    total = 0
    found = {}
    for (_, path), relative in zip(files, paths, strict=True):
        data = path.read_bytes()
        blob = hashlib.sha1(f"blob {len(data)}\0".encode() + data).hexdigest()
        require(blob == blobs[relative], f"Edition drift: {relative}")
        _, text = greek.title_and_text(path)
        total += len(text.split())
        matches = hits(text)
        if matches:
            counts.update(kind for _, kind, _ in matches)
            found[path.name] = matches
    require(total == baseline["word_count"], "Greek token drift")
    seal = json.loads(target.OUTPUT.read_text())
    work = next(w for w in seal["works"] if w["work"] == "critias")
    edition = next(e for e in work["editions"] if e["language"] == "greek")
    source = target.CORPUS / edition["path"]
    verified(source, edition["fileSha256"])
    sections = target.section_texts(source)
    positive = hits(sections["114b"])
    require({h[1] for h in positive} == set(PATTERNS), "Critias control failed")
    require(any(h[2] == "ατλαντισ" for h in found["tlg0020.tlg001.perseus-grc2.xml"]), "Maia control failed")
    return {
        "commit": commit, "workCount": len(files), "tokenCount": total, "patterns": PATTERNS,
        "inventorySha256": hashlib.sha256(tracked.encode()).hexdigest(),
        "hitSchema": ["zero-based whitespace token", "query family", "normalized form"],
        "totals": dict(counts), "hits": found,
        "worksContainingGadeira": {
            name: {"atlasGadeiraSpan": span(items, {"atlas", "gadeira"}),
                   "eumelosGadeiraSpan": span(items, {"eumelos", "gadeira"}),
                   "threeWaySpan": span(items, set(PATTERNS))}
            for name, items in found.items() if any(h[1] == "gadeira" for h in items)
        },
        "positiveControl": {"passage": "Critias 114b", "sha256": edition["fileSha256"],
                            "hits": positive, "threeWaySpan": span(positive, set(PATTERNS))},
    }


def build():
    return {"asOf": "2026-12-12", "selection": "exploratory, after reading the target",
            "papyrusAudit": witnesses(), "nameScan": scan(),
            "limit": "Stem hits include homonyms and adjectives. The control demonstrates retrieval only. No lost source, borrowing or historical identity is inferred."}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    result = build()
    if args.check:
        require(result == json.loads(OUTPUT.read_text()), "Stored name audit differs from replay")
    else:
        OUTPUT.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n")
    print(result["nameScan"]["totals"], result["nameScan"]["worksContainingGadeira"])
