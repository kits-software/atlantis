"""A constraint plot in ancient units, deliberately not a terrestrial map."""
from __future__ import annotations

import json
import subprocess
from xml.etree import ElementTree as ET

from atlas_grid import OUT
from kerne_plate import ROOT, INK, SOFT, TEAL, RED, PAPER, node, label, line, check_maps

FOLDER = ROOT / "plates/atlas"
LAYOUT = {
    "M68": ("Paina", 14, -4), "M69": ("Erythia", 14, -5),
    "L94": ("Kerne · reference", 14, -8), "L95": ("Hera / Autolala", 16, -5),
    "L96": ("Aprositos", -12, -32), "L97": ("Hera", 16, -42),
    "L98": ("Pluvialia", 58, -46), "L99": ("Kaspeira", -12, 39),
    "L100": ("Canaria", -16, 68), "L101": ("Centuria", 16, 9),
}


def plot(data):
    sheet = ET.Element("svg", {"xmlns": "http://www.w3.org/2000/svg", "width": "1570",
                              "height": "1010", "font-family": "Helvetica Neue, Arial, sans-serif"})
    node(sheet, "title").text = "Ptolemy's island positions against two clues in Pliny"
    node(sheet, "rect", x=0, y=0, width=1570, height=1010, fill=PAPER)
    label(sheet, 60, 49, "HISTORICAL GEOGRAPHY     /     PLINY 6.199     +     PTOLEMY 4.1 AND 4.6", 17, TEAL, True)
    label(sheet, 58, 112, "The two distance limits do not meet", 49, INK, True)
    label(sheet, 60, 158, "On this reading of the ancient grid, Greater Atlas and the Western Horn are 9,550 stadia apart. The allowances add to 9,320.", 22, SOFT)
    left, top, bottom = 115, 245, 797
    def x(v):
        return left+v/10000*832
    def y(v):
        return bottom-(v-4500)/9000*(bottom-top)
    limit = data["screen"]["one"]["trials"][1]["radius"]
    reach = 6500
    separation = data["screen"]["one"]["trials"][1]["triangleLowerBound"]+limit
    corner = [(left, bottom), (left, y(separation)), (x(separation-4500), bottom)]
    node(sheet, "polygon", points=" ".join("%.1f,%.1f" % p for p in corner), fill="#ebdfd4")
    node(sheet, "rect", x=left, y=y(reach), width=x(limit)-left, height=bottom-y(reach), fill="#f3c7b1")
    line(sheet, left, y(separation), x(separation-4500), bottom, "#854a37", 1.8)
    label(sheet, left, 211, "Distance to the Western Horn  ·  stadia", 19, INK, True)
    for tick in range(5000, 13001, 1000):
        line(sheet, left, y(tick), x(10000), y(tick), "#cedad9", 1)
        label(sheet, left-14, y(tick)+6, f"{tick:,}", 16, SOFT, False, "end")
    for tick in range(0, 10001, 2000):
        line(sheet, x(tick), top, x(tick), bottom, "#cad9d7", 1)
        label(sheet, x(tick), bottom+27, f"{tick:,}", 16, SOFT, False, "middle")
    line(sheet, left, bottom, x(10000), bottom, SOFT)
    line(sheet, left, top, left, bottom, SOFT)
    label(sheet, left, bottom+67, "Distance to Greater Atlas  ·  stadia", 19, INK, True)
    line(sheet, x(limit), top, x(limit), bottom, TEAL, 2.2, stroke_dasharray="8,5")
    label(sheet, x(limit)+11, top+15, "2,820", 18, TEAL, True)
    line(sheet, left, y(reach), x(10000), y(reach), RED, 2.2, stroke_dasharray="8,5")
    label(sheet, left+11, y(reach)-11, "6,500", 18, RED, True)
    label(sheet, left+16, bottom-72, "Required corner", 21, INK, True)
    label(sheet, left+16, bottom-43, "Impossible here", 18, INK)
    label(sheet, left+16, bottom-18, "Gap: 230 stadia", 17, INK)
    for k, item in data["screen"]["one"]["islands"].items():
        px, py = x(item["M24"]), y(item["L23"])
        name, dx, dy = LAYOUT[k]
        color = TEAL if k == "L95" else SOFT if k == "L94" else INK
        if abs(dy) > 20:
            line(sheet, px, py, px+dx, py+dy+(-12 if dy>0 else 6), color)
        node(sheet, "circle", cx=px, cy=py, r=7.6 if k == "L95" else 6.3,
             stroke=PAPER if k != "L94" else SOFT, stroke_width=2.2, fill=color if k != "L94" else PAPER)
        label(sheet, px+dx, py+dy, name, 17, color, k=="L95", "start" if dx>0 else "end",
              stroke=PAPER, stroke_width=3, paint_order="stroke")
    line(sheet, 990, 225, 990, 861, "#bed0ce")
    col = 1028
    for start, color, heading, body in [
        (260, TEAL, "1   Opposite Atlas",
         ["Allow twice the distance from Kerne to", "Greater Atlas. Two other entries qualify:", "Hera / Autolala and Erythia."]),
        (430, RED, "2   Five days to the cape",
         ["At 1,300 stadia per day, Kaspeira, Canaria", "and Centuria lie within range. All three are", "farther from Atlas than the comparison allows."]),
        (600, INK, "3   Nearest shortfall",
         ["Hera / Autolala lies 8,271 stadia from the", "cape. It misses even this generous travel", "allowance by about 1,771 stadia."])]:
        label(sheet, col, start, heading, 25, color, True)
        for i, t in enumerate(body):
            label(sheet, col, start+39+i*28, t, 19, SOFT)
    label(sheet, col, 777, "The diagonal marks the shortest total.", 20, INK, True)
    label(sheet, col, 809, "No point can lie below it on this sphere.", 18, SOFT)
    label(sheet, col, 839, "An inland Atlas proxy changes this test.", 18, SOFT)
    line(sheet, 60, 900, 1510, 900, "#baccc9")
    label(sheet, 60, 936, "Ancient angular separations at 500 stadia per degree. All six Fortunate Islands at 1° longitude in this reading. Not modern coordinates.", 18, SOFT)
    label(sheet, 60, 969, "Comparison only. Pliny does not supply these thresholds. Sources: Marx (2016), Tables 1–4; Ptolemy, Geography; Pliny, Natural History.", 17, SOFT)
    ET.indent(sheet)
    return ET.tostring(sheet, encoding="unicode")+"\n"


def verify_handoff(restore=False):
    source = json.loads((OUT.parent/"atlas-controls.geojson").read_bytes())
    if {r["id"] for r in source["features"]} != {"lobos", "graciosa", "lanzarote", "cameroon"}:
        raise ValueError("Only modern comparison points belong in the Atlas handoff")
    check_maps(source, restore, dest=ROOT/"spatial/phase2/atlas", points=4, areas=0)


if __name__ == "__main__":
    verify_handoff(restore=True)
    FOLDER.mkdir(exist_ok=True, parents=True)
    (FOLDER/"clues.svg").write_text(plot(json.loads(OUT.read_bytes())), encoding="utf-8")
    subprocess.run(["rsvg-convert", "clues.svg", "-o", "clues.png"], check=True, cwd=FOLDER)
