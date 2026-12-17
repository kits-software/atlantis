"""Replay ordered Greek anchors and D004. This checks readings, not literary dependence."""
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
PHASE = ROOT / "research/phase2"
CANON = "perseus-canonical-greekLit"
TARGET = "perseus-plato-target"
READINGS = [
    (CANON, "0010", "011", "Panegyricus 68–71", 558, 583,
     ["Εὐμόλπου τοῦ Ποσειδῶνος", "Ἀμαζόνων", "οὐ κατὰ τὸν αὐτὸν χρόνον",
      "μίαν", "ἁπασῶν", "μόνους", "Δαρεῖον", "Ξέρξην"]),
    (CANON, "0010", "011", "Panegyricus 93–97", 733, 769,
     ["ἔρημοι συμμάχων", "μόνοι διαναυμαχεῖν ἐμέλλησαν", "οὐ μὴν εἰάθησαν",
      "Πελοποννήσιοι", "ἠναγκάσθησαν μετασχεῖν"]),
    ("open-data/syracuse", "0059", "028", "Menexenus 239b–d; 240c", 167, 170,
     ["Εὐμόλπου", "Ἀμαζόνων", "ποιηταί", "Πέρσας ἡγουμένους", "ἐβοήθησεν", "πλὴν Λακεδαιμονίων"]),
    (CANON, "0003", "001", "Thucydides 2.15.1", 4039, 4039,
     ["Ἐλευσίνιοι", "Εὐμόλπου", "Ἐρεχθέα"]),
    (CANON, "0006", "010", "Ion 277–282", 518, 533,
     ["Ἐρεχθεὺς", "χάσμα", "χθονός", "τριαίνης", "ἀπώλεσαν"]),
    (TARGET, "0059", "032", "Critias 110a–b", 120, 121,
     ["ὀνόματα ἄνευ τῶν ἔργων", "Ἐρεχθέως", "Ἐριχθονίου", "ἱερέας", "πόλεμον"]),
    (TARGET, "0059", "032", "Critias 113c–114a", 134, 137,
     ["Ποσειδῶν", "Ἀτλαντίδα", "ἐκγόνους", "διδύμους"]),
    (TARGET, "0059", "031", "Timaeus 25b–d", 197, 197,
     ["μονωθεῖσα", "ἀποστάντων", "τρόπαιον", "ὑστέρῳ δὲ χρόνῳ", "μάχιμον πᾶν",
      "κατὰ γῆς", "Ἀτλαντὶς", "θαλάττης", "ἄπορον", "πηλοῦ"]),
]


def draw_result():
    raw = (PHASE / "discovery-004-pool.json").read_bytes()
    pool = json.loads(raw)
    draw = json.loads((PHASE / "discovery-004-draw.json").read_text())
    digest = sha256(raw).hexdigest()
    if not (digest == draw["sha256"] == "940a220409072bbbf4e258b4c740bb58af7eb7fb43f944cfa1d097c8252064a2"
            and pool["id"] == draw["id"] == "D004" and len(set(pool["pool"])) == 8
            and draw["seed"] == "38649c02a97622e0"):
        raise ValueError("Pool, seed or draw changed")
    index = int(draw["seed"], 16) % len(pool["pool"])
    if index != draw["index"] or draw["selected"] != pool["pool"][index]:
        raise ValueError("Cannot reproduce draw")
    return draw


def replay():
    results = []
    for edition, author, work, passage, low, high, anchors in READINGS:
        name = f"tlg{author}.tlg{work}.perseus-grc2.xml"
        path = ROOT / f"sources/cache/{edition}/data/tlg{author}/tlg{work}" / name
        raw = path.read_bytes()
        ET.fromstring(raw)
        excerpt = " ".join(raw.decode().splitlines()[low - 1:high])
        # These are physical line locators in the hashed editions, not complete TEI subtrees.
        text = " ".join(re.sub("<[^>]+>", "", excerpt).split())
        start = 0
        for anchor in anchors:
            pos = text.find(anchor, start)
            if pos == -1:
                raise ValueError(f"{passage}: cannot verify {anchor} in order")
            start = pos + len(anchor)
        results.append({"passage": passage, "source": str(path.relative_to(ROOT)),
                        "sha256": sha256(raw).hexdigest(), "lines": [low, high], "anchors": anchors})
    return {"readings": results, "draw": draw_result(), "directBorrowing": "unknown",
            "harbourClosure": {"Huelva": "unknown", "Pyrgi": "unknown"},
            "identity": "not-supported", "exploratory": True}


if __name__ == "__main__":
    result = replay()
    target = PHASE / "repertoire-check.json"
    if sys.argv[1:] == ["--write"]:
        target.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n")
    elif sys.argv[1:] or json.loads(target.read_text()) != result:
        raise SystemExit("Unexpected arguments or changed evidence. Review before --write.")
    print("Verified 8 ordered passage selections and D004; not a test of dependence.")
