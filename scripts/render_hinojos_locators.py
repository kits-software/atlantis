"""Make a multi-date analytical figure from licensed IGN exports, never generated landscape pixels."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import subprocess

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
PHASE = ROOT / "research/phase2"
CACHE = ROOT / "sources/cache/open-data/hinojos-csic"
OUT = ROOT / "plates/hinojos-locators.jpg"
FONTS = Path("/System/Library/Fonts/Supplemental")
PAPER = "#f7f5ec"
INK = "#143733"
MUTED = "#415957"
TEAL = "#006c68"
GOLD = "#ffcf57"
SKY = "#78edff"
W = 1800
D = 550
GAP = 26
M = (W - 3 * D - 2 * GAP) // 2


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def make():
    spec = json.loads((PHASE / "hinojos-aerial-sources.json").read_text())
    inputs = json.loads((PHASE / "hinojos-aerial-comparison.json").read_text())["placements"]
    dtm = json.loads((PHASE / "hinojos-relief.json").read_text())["quality"]["api"]
    canvas = Image.new("RGB", (W, 1600), PAPER)
    draw = ImageDraw.Draw(canvas)

    def label(x, y, value, size, color=INK, face="Arial", right=False):
        font = ImageFont.truetype(str(FONTS / (face + ".ttf")), size)
        box = draw.textbbox((x, y), value, font=font, anchor="rt" if right else "lt")
        if min(box) < 0 or box[2] > W or box[3] > canvas.height:
            raise ValueError(f"Clipped label: {value}")
        draw.text((x, y), value, fill=color, font=font, anchor="rt" if right else "lt")

    def heading(i, title, detail):
        x = M + i % 3 * (D + GAP)
        y = 202 + 636 * (i // 3)
        label(x, y - 41, title, 26, INK, "Arial Bold")
        label(x + D, y - 37, detail, 19, MUTED, right=True)
        return x, y

    def markers(x, y):
        for key, letter, col in [("WGS842004", "A", SKY), ("WGS842011", "B", GOLD),
                                 ("ED502004", "C", SKY), ("ED502011", "D", GOLD)]:
            px, py = inputs[key]["pixel"]
            cx, cy = x + px - 325, y + py - 225
            draw.ellipse((cx-8, cy-8, cx+8, cy+8), fill=INK, outline=col, width=4)
            x1, y1 = cx + 22, cy - 40
            draw.line((cx+5, cy-6, x1+5, y1+25), col, 3)
            draw.rounded_rectangle((x1, y1, x1+30, y1+30), radius=5, fill=col)
            label(x1+7, y1+6, letter, 21, INK, "Arial Bold")

    label(M, 37, "DOÑANA    /    PACIL DE CARDALES                                       HISTORICAL IMAGERY     +     TERRAIN", 20, TEAL, "Arial Bold")
    label(W-M, 37, "PUBLIC DESK REVIEW      12 DEC 2026", 20, TEAL, "Arial Bold", True)
    label(M, 80, "A recurring patch, two published positions", 53, INK, "Georgia")
    raw = []
    for layer in spec["layers"]:
        source = CACHE / (layer["layer"] + ".png")
        if digest(source) != layer["sha256"]:
            raise ValueError("Orthophoto hash mismatch")
        with Image.open(source) as image:
            if image.size != (1200, 1200):
                raise ValueError("Unexpected view extent")
            raw.append(image.convert("RGB").crop((325, 225, 875, 775)))
    for i, index in enumerate((0, 1, 2, 3)):
        l = spec["layers"][index]
        x, y = heading(i, l["sourceYear"], f'{l["nominalGsdM"]:.2f} m source')
        canvas.paste(raw[index], (x, y))

    x, y = heading(4, "2022  /  locators", "Same crop")
    canvas.paste(raw[3], (x, y))
    markers(x, y)
    x, y = heading(5, "Terrain model", "5 m grid")
    grid = CACHE / "mdt05-api.tif"
    if digest(grid) != dtm["sha256"]:
        raise ValueError("Terrain hash mismatch")
    # Render the raster window by nearest centre at display resolution only.
    # No interpolation enters the statistical test.
    # -projwin rounds out to source cells. Align to the exact photo bounds
    # instead. The input array is easting-first despite its EPSG:3042 label.
    vrt = subprocess.check_output(["gdalwarp", "-q", "-of", "VRT", "-s_srs", "EPSG:25830",
                                   "-t_srs", "EPSG:25830", "-te", "198325", "4095225", "198875",
                                   "4095775", "-ts", "550", "550", "-r", "near", str(grid), "/vsistdout/"])
    from xml.etree import ElementTree
    transform = ElementTree.fromstring(vrt).findtext("GeoTransform")
    if not transform or list(map(float, transform.split(","))) != [198325, 1, 0, 4095775, 0, -1]:
        raise ValueError("Plate and terrain grid differ")
    raw_grid = subprocess.check_output(["gdal_translate", "-q", "-of", "PNG", "-ot", "Byte",
                                        "-scale", "1", "2", "0", "255", "-a_nodata", "none",
                                        "/vsistdin/", "/vsistdout/"], input=vrt)
    from io import BytesIO
    raster = Image.open(BytesIO(raw_grid)).convert("L")
    from PIL import ImageOps
    canvas.paste(ImageOps.colorize(raster, "#153d42", "#ffdf85"), (x, y))
    markers(x, y)
    draw.rectangle((x+15, y+D-50, x+D-16, y+D-14), fill=INK)
    for k in range(168):
        f = k / 167
        draw.line((x+69+k, y+D-38, x+69+k, y+D-25), tuple(round(a+(b-a)*f) for a,b in zip((21,61,66),(255,223,133))))
    label(x+29, y+D-39, "1 m", 17, PAPER)
    label(x+247, y+D-39, "2 m", 17, PAPER)
    label(x+D-27, y+D-39, "Displayed heights only", 17, PAPER, right=True)

    for i, (letter, desc) in enumerate([("A", "2004 centre · WGS84"), ("B", "2011 point · WGS84"),
                                        ("C", "2004 centre · ED50"), ("D", "2011 point · ED50")]):
        x = M + 357*i
        draw.rounded_rectangle((x, 1416, x+32, 1448), radius=5, fill=SKY if i % 2 == 0 else GOLD)
        label(x+8, 1422, letter, 21, INK, "Arial Bold")
        label(x+44, 1421, desc, 22, INK, "Arial Bold")
    x = W-M-100
    draw.rectangle((x, 1437, x+100, 1443), fill=INK)
    label(W-M, 1412, "100 m", 18, INK, "Arial Bold", True)
    label(x-38, 1421, "Grid N ↑", 22, INK, "Arial Bold", True)
    draw.line((M, 1473, W-M, 1473), "#b0bdab", 2)
    label(M, 1496, "B lies on the recurring patch. A sits to its east. C and D show the effect of assuming an older coordinate datum.", 24, INK)
    label(M, 1540, "IGN orthophotos + MDT05 first coverage  ·  CC BY 4.0 scne.es  ·  EPSG:25830 display  ·  550 m square  ·  1 m output pixels  ·  No structural identification", 20, MUTED)
    canvas.save(OUT, quality=91, subsampling=0, optimize=True)
    metadata = {
        "disclosure": "public", "viewType": "derived-visualization",
        "sourceFrames": [{k: row[k] for k in ("layer", "sha256", "url")} for row in spec["layers"]],
        "terrain": dtm, "licence": spec["license"], "attribution": spec["attribution"],
        "sourceCrop": [325, 225, 875, 775], "plateExtentEPSG25830": [198325, 4095225, 198875, 4095775],
        "orientation": "grid north up", "acquisitions": "Dates and resolution at B from GetFeatureInfo. MDT05: first coverage, local flight date unknown.",
        "processing": "Unstretched WMS crops, same extent. Markers on duplicate 2022 crop and nearest-cell terrain display only. JPEG compression.",
        "annotationInputs": {k: row["pixel"] for k, row in inputs.items()},
        "annotationSourceSha256": digest(PHASE / "hinojos-aerial-comparison.json"),
        "scriptSha256": digest(Path(__file__)), "plateSha256": digest(OUT),
        "limit": "Coordinates are published claims under two assumptions, not site identifications. Elevations cannot certify 30 cm relief.",
    }
    OUT.with_suffix(".manifest.json").write_text(json.dumps(metadata, ensure_ascii=False, indent=2) + "\n")


if __name__ == "__main__":
    make()
