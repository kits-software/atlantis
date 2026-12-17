"""Evidence plate for two independent limitations: size and dating."""
import json
import subprocess
from xml.etree import ElementTree as ET

from kerne_plate import INK, SOFT, SEA, PAPER, RED, TEAL, node, label, line, check_maps
from kerne_routes import ROOT, PHASE
from helike_event import encode

OUT = ROOT / "plates/marcellus"
DEST = ROOT / "spatial/phase2/marcellus"
SOURCE = PHASE/"marcellus-controls.geojson"


def chart(sizes, dates):
    sheet = ET.Element("svg", {"xmlns": "http://www.w3.org/2000/svg", "width": "1480",
                               "height": "930", "font-family": "Helvetica Neue, Arial, sans-serif"})
    node(sheet, "title").text = "The size of the reporting island and the date of the evidence"
    node(sheet, "rect", width=1480, height=930, fill=PAPER)
    label(sheet, 48, 47, "THE MARCELLUS REPORT     /     PROCLUS  I.177", 17, TEAL, True, letter_spacing=1)
    label(sheet, 48, 100, "Who remembered Atlantis?", 44, INK, True)
    label(sheet, 48, 143, "The 1,000 stades describe the inhabitants’ island. They do not measure Atlantis.", 23, SOFT)
    line(sheet, 48, 173, 1432, 173, INK)
    label(sheet, 48, 223, "01   Which island fits?", 26, INK, True)
    label(sheet, 48, 259, "At 185 m per stade, the shaded band is 185 km ± 10%.", 19, SOFT)
    label(sheet, 48, 286, "Modern lengths in km. Same islands, different measures.", 18, SOFT)
    rows = sizes["islands"]
    x = lambda km: 222+km*1.35
    for v in (0, 100, 185, 250, 350):
        label(sheet, x(v), 336, str(v), 16, SOFT, True, "middle")
        line(sheet, x(v), 350, x(v), 647, "#c8d2cd", 1)
    node(sheet, "rect", x=x(166.5), y=348, width=37*1.35, height=300, fill="#d5e7db")
    line(sheet, x(185), 349, x(185), 648, TEAL, 1, stroke_dasharray="4 5")
    for j, (field, name) in enumerate(zip(("span", "hull", "intermediate", "high", "full", "survey"),
                                          ("Span", "Outer circuit", "Intermediate", "High", "Full", "1:5,000 survey"),
                                          strict=True)):
        y = 371+j*51
        label(sheet, 48, y+6, name, 18)
        for i, key in enumerate(("246", "368")):
            item = rows[key]
            m = sizes["canaries"]["governmentKm"][item["name"]] if field == "survey" else item[field]
            h = y-10+20*i
            color = (TEAL, RED)[i]
            node(sheet, "circle", cx=x(m), cy=h, r=5, fill=color)
            label(sheet, x(m)+11, h+5, f"{m:.1f}", 16, color, True)
    for x0, lab, color in [(55, "Gran Canaria", TEAL), (252, "Lanzarote", RED)]:
        node(sheet, "circle", cx=x0, cy=690, r=6, fill=color)
        label(sheet, x0+16, 696, lab, 18, color, True)
    line(sheet, 751, 203, 751, 786, "#c8d2cd")
    label(sheet, 791, 223, "02   Could a sample predate 440 CE?", 26, INK, True)
    label(sheet, 791, 259, "Gran Canaria · share of each sample’s calibrated date", 19, SOFT)
    label(sheet, 791, 286, "distribution at or before 440 CE, by marine carbon share.", 18, SOFT)
    for i, y in enumerate((0, 25, 50, 75, 100)):
        h = 644-y*2.99
        label(sheet, 849, h+5, str(y)+"%", 16, SOFT, False, "end")
        line(sheet, 866, h, 1418, h, "#c8d2cd", 1)
    last = {}
    for pct in [0, 3, 13, 23, 33]:
        x0 = 877+pct*15.9
        label(sheet, x0, 674, f"{pct}%", 16, SOFT, True, "middle")
        value = dates["screen"][f"mixed{pct}"]["thresholds"]["440"]
        if value["highest"] != "Beta-571823":
            raise ValueError("Check top sample")
        for field, color in (("mass", TEAL), ("nextMass", RED)):
            h = 644-value[field]*299
            if field in last:
                line(sheet, *last[field], x0, h, color, 3)
            node(sheet, "circle", cx=x0, cy=h, r=6, fill=color)
            if pct == 13:
                label(sheet, x0, h-16, f"{100*value[field]:.1f}%", 18, color, True, "middle")
            last[field] = (x0, h)
    label(sheet, 806, 717, "Beta-571823", 18, TEAL, True)
    label(sheet, 994, 717, "Highest remaining mixed sample", 18, RED, True)
    label(sheet, 48, 770, "Neither island fits on the finer government survey.", 20, INK, True)
    label(sheet, 791, 770, "These curves date material, not arrival or testimony.", 20, INK, True)
    line(sheet, 48, 809, 1432, 809, INK)
    label(sheet, 48, 848, "Sizes: GSHHG 2.3.7, Wessel & Smith; Gobierno de Canarias, 2011. Outer circuit: convex envelope, not a measured sailing route.", 17, SOFT)
    label(sheet, 48, 881, "Dates: Santana et al. (2024), Dataset 1, 141 mixed samples. Separate fixed diets, IntCal20 + Marine20. Lines connect scenarios only.", 17, SOFT)
    return ET.tostring(sheet, encoding="utf-8")


if __name__ == "__main__":
    src = json.loads(SOURCE.read_bytes())
    check_maps(src, restore=True, dest=DEST, points=44, areas=0)
    for path in (DEST/"map-handoff.geojson", DEST/"map-handoff.manifest.json"):
        doc = json.loads(path.read_bytes())
        text = ",\n".join("  "+json.dumps(k)+": "+encode(v, 3) for k, v in doc.items())
        path.write_text("{\n"+text+"\n}\n", encoding="utf-8")
    OUT.mkdir(parents=True, exist_ok=True)
    data = [json.loads((PHASE/f"marcellus-{k}.json").read_bytes()) for k in ("sizes", "dates")]
    (OUT/"measures.svg").write_bytes(chart(*data))
    subprocess.run(["rsvg-convert", str(OUT/"measures.svg"), "-o", str(OUT/"measures.png")], check=True)
