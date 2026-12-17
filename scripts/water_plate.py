"""Plot the depth screen and retain separate station and model locators."""
import argparse
import json
import subprocess
from xml.etree import ElementTree as ET

from kerne_plate import ROOT, PHASE, node, line, label, check_maps, PAPER, INK, SOFT, TEAL, RED

OUT = ROOT/"plates/water"
DEST = ROOT/"spatial/phase2/water"
SRC = PHASE/"water-controls.geojson"
SAMPLES = ["-0.50", "0.00", "0.25", "0.50", "0.75", "1.00", "1.50", "2.00"]
COLORS = ["#697c92", TEAL, RED]


def plate(data):
    page = ET.Element("svg", {"xmlns": "http://www.w3.org/2000/svg", "width": "1480",
                              "height": "930", "font-family": "Helvetica Neue, Arial, sans-serif"})
    node(page, "title").text = "La Algaida: tidal wetting versus draft in two hypothetical settings"
    node(page, "rect", width=1480, height=930, fill=PAPER)
    label(page, 52, 48, "LA ALGAIDA     /     LOWER GUADALQUIVIR", 17, TEAL, True, letter_spacing=1.5)
    label(page, 52, 110, "When is the water deep enough?", 45, INK, True)
    label(page, 52, 151, "Share of ten model days at or above each depth. The actual depth of the ancient inlet is unknown.", 23, SOFT)
    for x, name, color in zip([52, 390, 754], ["Water reaches the sill", "0.60 m draft", "1.50 m draft"], COLORS):
        node(page, "circle", cx=x+6, cy=203, r=7, fill=color)
        label(page, x+24, 210, name, 20, color, True)
    for i, (model, title) in enumerate([("2200BP", "2,200 BP"), ("4000BP", "4,000 BP")]):
        x = 52+719*i
        level = data["models"][model]
        label(page, x, 273, title+" model", 26, INK, True)
        label(page, x+644, 273, f'Peak +{level["curves"]["height"]["sampleMax"]:.2f} m', 19, SOFT, False, "end")
        for pct in range(0, 101, 25):
            y = 602-2.8*pct
            line(page, x+58, y, x+648, y, "#c8d5d4")
            label(page, x+48, y+6, str(pct)+"%", 16, SOFT, False, "end")
        for j, sill in enumerate(SAMPLES):
            left = x+76+73*j
            if sill == "0.25":
                node(page, "rect", x=left-8, y=308, width=65, height=320, rx=6, fill="#ecce89", opacity=.28)
            for k, key in enumerate(["0.00 m", "0.60 m", "1.50 m"]):
                pct = level["sillM"][sill][key]["pct"]
                height = 2.8*pct
                node(page, "rect", x=left+17*k, y=602-height, width=14, height=height, fill=COLORS[k])
            label(page, left+24, 626, sill.replace("-", "−"), 16, INK, sill=="0.25", "middle")
        label(page, x+350, 662, "Assumed sill depth below model zero (m)", 18, SOFT, False, "middle")
    line(page, 52, 700, 1428, 700, INK)
    label(page, 52, 747, "At the highlighted 0.25 m sill", 25, INK, True)
    label(page, 52, 786, "Water reaches it 61–64% of the time. The smaller boat has enough depth 28–32% of the time; the larger one never does.", 21, INK)
    label(page, 52, 830, "These are separate model settings, not dated harbour soundings. No allowance for waves, bottom clearance, width or currents.", 18, SOFT)
    label(page, 52, 866, "A negative depth means the sill stands above zero. The plot is not a navigation guide or a reconstruction of a specific year.", 18, SOFT)
    label(page, 52, 903, "Derived from Abril et al. (2013), Fig. 7, beside T5, model days 7–17. Draft comparisons: Casabán (2023), p. 12, and Abril et al., p. 4502.", 16, SOFT)
    return ET.tostring(page, encoding="unicode")


def controls():
    previous = json.loads((PHASE/"cartare-controls.geojson").read_bytes())
    t5, = [f for f in previous["features"] if f["id"] == "T5"]
    source = json.loads((PHASE/"water-inputs.json").read_bytes())["files"]["station.pdf"]["url"]
    station = {"id": "BON", "type": "Feature",
               "geometry": {"type": "Point", "coordinates": [round(-6-20.3/60, 8), round(36+48.1/60, 8)]},
               "properties": {"name": "Bonanza · modern reference", "featureRole": "control",
                              "sensitivity": "public", "locationClass": "ordinary",
                              "precision": "0.1 arcminute station reference; WGS84 assumed, not a benchmark position.",
                              "fieldwork_authorized": False, "sourceRecord": source,
                              "observation": "Modern datum comparison only. Not a source of the plotted curves.",
                              "imageSourceId": "station-sheet", "imagePath": source,
                              "imageCaption": "IHM 2026 p. 1 station reference, not an ancient water level."}}
    # Table 8.1 prints a stray prime on the second latitude. Both sets use DMS.
    cores = []
    for i, (lat, west) in enumerate([(12.651, 54.882), (12.128, 54.436)], 1):
        name = f"MAL-CV-{i}"
        lonlat = [round(-4-27/60-west/3600, 8), round(36+40/60+lat/3600, 8)]
        chapter = json.loads((PHASE/"water-inputs.json").read_bytes())["files"]["villar.pdf"]["url"]
        cores.append({"id": name, "type": "Feature", "geometry": {"type": "Point", "coordinates": lonlat},
                      "properties": {"name": name+" · off-site geological core", "featureRole": "control",
                                     "sensitivity": "public", "locationClass": "ordinary",
                                     "precision": "Table 8.1 GPS, WGS84 assumed; digits are not stated accuracy.",
                                     "fieldwork_authorized": False, "sourceRecord": chapter,
                                     "observation": "E1 reported." if i == 1 else "Source of the two published core dates.",
                                     "imageSourceId": "villar-core-logs", "imagePath": chapter,
                                     "imageCaption": "Published core comparison, Fig. 8.8 (PDF p. 14). Not an excavation locator."}})
    return {"type": "FeatureCollection", "features": [t5, station, *cores]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--finish-handoff", action="store_true")
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    svg = plate(json.loads((PHASE/"water-tides.json").read_bytes()))
    source = controls()
    if args.check or args.finish_handoff:
        if svg != (OUT/"depth.svg").read_text() or source != json.loads(SRC.read_bytes()):
            raise ValueError("Stale depth chart or controls")
        check_maps(source, restore=args.finish_handoff, dest=DEST, points=4, areas=0)
    else:
        OUT.mkdir(exist_ok=True, parents=True)
        (OUT/"depth.svg").write_text(svg)
        subprocess.run(["rsvg-convert", "depth.svg", "-o", "depth.png"], cwd=OUT, check=True)
        SRC.write_text(json.dumps(source, ensure_ascii=False, indent=2)+"\n")


if __name__ == "__main__":
    main()
