import argparse
import json
import shutil
import struct
import subprocess
from dataclasses import dataclass
from decimal import Decimal
from pathlib import Path
from xml.etree import ElementTree as ET


WIDTH, HEIGHT = 1600, 1040
PAPER, INK, MUTED = "#f8f5ed", "#173e3b", "#48615a"
RULE, DATUM, PANEL = "#b0b9ac", "#91a99f", "#e9eee6"
TRACE, ROCK = "#825023", "#be914b"
SANS, SERIF = "Avenir Next, Arial, sans-serif", "Georgia, serif"
ZERO_Y, PIXELS_PER_CM = Decimal(650), Decimal("0.44")
TOP_CM, FLOOR_CM = 700, -400
SITES = {
    605: ("Cruz Verde", "Cruz Verde", "open"),
    606: ("Market northeast", "NE market", "trace"),
    615: ("Market east midpoint", "East market", "hard"),
    614: ("Flores east", "Flores", "hard"),
}


@dataclass(frozen=True)
class Sounding:
    number: int
    title: str
    ground_a_cm: int
    ground_b_cm: int
    end_depth_cm: int
    status: str
    contact_depth_cm: int | None

    @property
    def end_b_cm(self):
        return self.ground_b_cm - self.end_depth_cm

    def contact_levels(self):
        assert self.contact_depth_cm is not None
        return self.ground_a_cm - self.contact_depth_cm, self.ground_b_cm - self.contact_depth_cm


def read_profile(payload):
    if not isinstance(payload, dict) or payload.get("caseId") != "cadiz-inner-crossing":
        raise ValueError("Not the Cádiz inner-crossing input")
    rows = payload.get("rows")
    if not isinstance(rows, list):
        raise ValueError("Expected the sounding row array")
    high_water = payload.get("highWaterScenarioCm")
    if type(high_water) is not int or high_water <= 0:
        raise ValueError("Expected a positive high-water scenario in centimetres")

    seen, soundings = set(), {}
    for row in rows:
        if not isinstance(row, list) or len(row) != 9 or type(row[0]) is not int:
            raise ValueError("Expected a nine-field row with an integer CAD number")
        number, place, page, ground_a, ground_b, end, status, contact, note = row
        if number in seen:
            raise ValueError(f"Duplicate CAD {number}")
        seen.add(number)
        if number not in SITES:
            continue

        expected_place, title, expected_status = SITES[number]
        if place != expected_place or status != expected_status:
            raise ValueError(f"Unexpected place or terminal assessment for CAD {number}")
        if any(not isinstance(value, str) or not value.strip() for value in (page, note)):
            raise ValueError(f"Missing source or assessment for CAD {number}")
        if any(type(value) is not int for value in (ground_a, ground_b, end)):
            raise ValueError(f"Non-integer surface or end level for CAD {number}")
        if not (ground_a > 0 and 0 < ground_b <= TOP_CM and end > 0 and FLOOR_CM <= ground_b - end):
            raise ValueError(f"Outside plotted sounding range for CAD {number}")
        if status == "open":
            if contact is not None:
                raise ValueError(f"Unexpected rock depth for CAD {number}")
        elif type(contact) is not int or not 0 < contact <= end or (status == "trace" and contact != end):
            raise ValueError(f"Inconsistent terminal or rock depth for CAD {number}")

        soundings[number] = Sounding(number, title, ground_a, ground_b, end, status, contact)

    if soundings.keys() != SITES.keys():
        raise ValueError(f"Missing soundings: {sorted(SITES.keys() - soundings.keys())}")
    market = soundings[615]
    assert market.status == "hard"
    if market.ground_a_cm == market.ground_b_cm:
        raise ValueError("CAD 615 must supply two different published surface levels")
    return tuple(soundings[number] for number in SITES), high_water


def y(elevation_cm):
    return ZERO_Y - elevation_cm * PIXELS_PER_CM


def metres(cm, *, signed=False):
    sign = "−" if cm < 0 else "+" if cm > 0 and signed else ""
    return f"{sign}{Decimal(abs(cm)).scaleb(-2):.2f} m"


def node(parent, tag, **attrs):
    return ET.SubElement(parent, tag, {key.replace("_", "-"): str(val) for key, val in attrs.items()})


def label(parent, x, baseline, message, size, *, fill=INK, family=SANS, weight=500, **attrs):
    item = node(parent, "text", x=x, y=baseline, fill=fill, font_family=family, font_size=size,
                font_weight=weight, **attrs)
    item.text = message
    return item


def line(parent, x1, y1, x2, y2, stroke=RULE, width=1.5, **attrs):
    return node(parent, "line", x1=x1, y1=y1, x2=x2, y2=y2, stroke=stroke, stroke_width=width, **attrs)


def rect(parent, x, top, width, height, fill, **attrs):
    return node(parent, "rect", x=x, y=top, width=width, height=height, fill=fill, **attrs)


def diamond(group, x, center_y, fill, stroke):
    node(group, "path", d=f"M{x} {center_y - 6}l7 6-7 6-7-6z", fill=fill, stroke=stroke, stroke_width=1.7)


def draw_axis(svg):
    group = node(svg, "g", id="nominal-map-b-axis")
    label(group, 72, 231, "01  /  FOUR DRILL RECORDS", 20, weight=700, letter_spacing=1.8)
    label(group, 930, 231, "Elevation (m) relative to nominal map B zero", 20, fill=MUTED, text_anchor="end")
    axis_x = 144
    line(group, axis_x, y(TOP_CM), axis_x, y(FLOOR_CM), MUTED)
    for elevation in range(TOP_CM, FLOOR_CM - 1, -100):
        tick_y = y(elevation)
        line(group, axis_x - 8, tick_y, axis_x, tick_y, MUTED)
        sign = f"{elevation // 100:+}".replace("-", "−") if elevation else "0"
        label(group, axis_x - 17, tick_y + 7, sign, 22, fill=MUTED, text_anchor="end",
              weight=700 if elevation == 0 else 500)
    line(group, axis_x, y(0), 930, y(0), DATUM, stroke_dasharray="4 6")


def draw_sounding(svg, sounding, x):
    group = node(svg, "g", id=f"cad-{sounding.number}", data_status=sounding.status)
    width = 46
    left, right = x - width // 2, x + width // 2
    ground_y, end_y = y(sounding.ground_b_cm), y(sounding.end_b_cm)
    assert y(TOP_CM) <= ground_y < end_y <= y(FLOOR_CM)
    label(group, x, 273, f"CAD {sounding.number}", 27, weight=700, text_anchor="middle")
    label(group, x, 307, sounding.title, 22, fill=MUTED, text_anchor="middle")
    rect(group, left, ground_y, width, end_y - ground_y, "#dfe7dc", id=f"cad-{sounding.number}-interval",
         stroke="#7c9387", stroke_width="1.25", data_ground_cm=sounding.ground_b_cm,
         data_end_cm=sounding.end_b_cm)
    line(group, left - 6, ground_y, right + 9, ground_y, INK, 1.75)
    label(group, right + 15, ground_y + 7, metres(sounding.ground_b_cm, signed=True), 20, fill=MUTED)

    marked_cm = sounding.end_b_cm
    colour = MUTED
    if sounding.status == "open":
        line(group, left - 3, end_y, right, end_y, colour, 2)
        assessment, detail = "Ends in sediment", "Rock not confirmed"
    else:
        _, marked_cm = sounding.contact_levels()
        mark = y(marked_cm)
        assert ground_y < mark <= end_y
        colour = TRACE
        if sounding.status == "hard":
            if mark < end_y:
                rect(group, left, mark, width, end_y - mark, ROCK)
            line(group, left - 2, mark, right, mark, colour, 2.25)
            diamond(group, x, mark, colour, colour)
            assessment, detail = "Hard rock", f"At {metres(sounding.contact_depth_cm)} down"
        else:
            line(group, left - 2, mark, right, mark, colour, 1.8, stroke_dasharray="4 4")
            diamond(group, x, mark, PAPER, colour)
            assessment, detail = "Refusal", "Rock traces only"

    mark_y = y(marked_cm)
    line(group, right, mark_y, right + 9, mark_y, colour, 1.8,
         id=f"cad-{sounding.number}-mark", data_elevation_cm=marked_cm)
    label(group, right + 15, mark_y + 7, metres(marked_cm, signed=True), 21, fill=colour, weight=700)
    label(group, x, 861, assessment, 20, fill=colour, weight=700, text_anchor="middle")
    label(group, x, 888, detail, 20, fill=MUTED, text_anchor="middle")
    label(group, x, 915, f"End {metres(sounding.end_depth_cm)} down", 20, fill=MUTED, text_anchor="middle")


def draw_water(svg, rock_levels, high_water):
    group = node(svg, "g", id="water-level-sensitivity")
    rect(group, 977, 203, 551, 704, PANEL)
    left, right = 1013, 1492
    map_x = (1236, 1412)
    label(group, left, 247, "02  /  WATER-LEVEL SENSITIVITY", 20, weight=700, letter_spacing=1.65)
    label(group, left - 2, 309, "Water over bare rock", 43, family=SERIF, weight=400)
    label(group, left, 350, "CAD 615 only · two map references", 22, fill=MUTED)
    label(group, left, 381, "Water level minus rock elevation", 22, weight=600)

    line(group, left, 411, right, 411)
    label(group, left, 451, "WATER LEVEL", 17, weight=700, letter_spacing=1.4)
    for x, map_name, rock in zip(map_x, ("MAP A ROCK", "MAP B ROCK"), rock_levels, strict=True):
        label(group, x, 451, map_name, 17, weight=700, letter_spacing=1.4, text_anchor="middle")
        label(group, x, 485, metres(rock, signed=True), 25, weight=700, text_anchor="middle")

    for elevation, title, rule_y in ((0, "Nominal zero", 514), (high_water, "Raised scenario", 638)):
        line(group, left, rule_y, right, rule_y)
        group_id = "nominal-water" if elevation == 0 else "raised-water"
        row = node(group, "g", id=group_id, data_water_cm=elevation)
        label(row, left, rule_y + 55, metres(elevation, signed=True), 30, weight=700)
        label(row, left, rule_y + 89, title, 20, fill=MUTED)
        for x, rock in zip(map_x, rock_levels, strict=True):
            head = elevation - rock
            label(row, x, rule_y + 55, metres(head), 32, family=SERIF, weight=400, text_anchor="middle",
                  fill=TRACE if head < 0 else INK, data_head_cm=head)
            if head < 0:
                label(row, x, rule_y + 89, "Dry at rock", 20, fill=TRACE, text_anchor="middle")

    line(group, left, 762, right, 762)
    label(group, left, 811, "Neither scenario includes sediment or tides.", 22, weight=700)
    label(group, left, 849, "These are not actual water depths.", 22, fill=MUTED)


def render_svg(soundings, high_water):
    rock_levels = next(item for item in soundings if item.number == 615).contact_levels()
    assert rock_levels[0] != rock_levels[1]
    svg = ET.Element("svg", {"xmlns": "http://www.w3.org/2000/svg", "width": str(WIDTH),
                             "height": str(HEIGHT), "viewBox": f"0 0 {WIDTH} {HEIGHT}",
                             "role": "img", "aria-labelledby": "title desc"})
    node(svg, "title", id="title").text = "Rock levels vary near the Cádiz market"
    node(svg, "desc", id="desc").text = (
        "Four independent drill records in metres relative to nominal map B zero. CAD 605 ends in sediment, "
        "CAD 606 ends in refusal with rock traces, and CAD 615 and 614 reach hard rock at different elevations. "
        f"At CAD 615 the published map references place rock at {metres(rock_levels[0], signed=True)} "
        f"or {metres(rock_levels[1], signed=True)}. Nominal zero and a raised water level are scenarios without "
        "sediment or tides, not actual water depths."
    )
    rect(svg, 0, 0, WIDTH, HEIGHT, PAPER)
    label(svg, 72, 60, "GADES  /  CENTRAL CÁDIZ", 21, weight=700, letter_spacing=2.2)
    label(svg, 67, 130, "Rock levels vary near the Cádiz market", 65, family=SERIF, weight=400)
    label(svg, 72, 172, "Four separate drill records and a water-level sensitivity test.", 24, fill=MUTED)
    line(svg, 72, 193, 1528, 193)
    draw_axis(svg)
    for sounding, x in zip(soundings, (221, 411, 601, 791), strict=True):
        draw_sounding(svg, sounding, x)
    draw_water(svg, rock_levels, high_water)
    line(svg, 72, 937, 1528, 937)
    label(svg, 72, 973,
          "Sources: Arteaga et al. (2001), pp. 361–362, 367–368; López-Sánchez & Niveau (2024), p. 180.",
          21, fill=MUTED)
    label(svg, 72, 1004, "The columns show separate intervals, not a continuous section or continuous core recovery.",
          21, weight=700)
    ET.indent(svg, space="  ")
    return ET.tostring(svg, encoding="utf-8", xml_declaration=True) + b"\n"


def render_png(svg):
    renderer = shutil.which("rsvg-convert")
    if renderer is None:
        raise ValueError("rsvg-convert is required to generate the PNG")
    result = subprocess.run([renderer, "--format", "png"], input=svg, capture_output=True)
    if result.returncode:
        raise ValueError(f"rsvg-convert failed: {result.stderr.decode(errors='replace').strip()}")
    png = result.stdout
    if png[:16] != b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR" or len(png) < 24:
        raise ValueError("Renderer did not return a valid PNG header")
    if struct.unpack(">II", png[16:24]) != (WIDTH, HEIGHT):
        raise ValueError("Rendered PNG dimensions disagree with the plate")
    return png


def main(argv=None):
    parser = argparse.ArgumentParser(description="Draw the Cádiz market sounding and water-level comparison.")
    parser.add_argument("--check", action="store_true", help="check that generated bytes match the existing plate files")
    args = parser.parse_args(argv)
    root = Path(__file__).resolve().parents[1]
    source = root / "research" / "phase2" / "cadiz-inputs.json"
    plate = root / "plates" / "gades"
    try:
        soundings, high_water = read_profile(json.loads(source.read_text(encoding="utf-8")))
        svg = render_svg(soundings, high_water)
        artifacts = {"market.svg": svg, "market.png": render_png(svg)}
        if args.check:
            for name, contents in artifacts.items():
                if (plate / name).read_bytes() != contents:
                    raise ValueError(f"Plate is out of date: {plate / name}")
        else:
            plate.mkdir(parents=True, exist_ok=True)
            for name, contents in artifacts.items():
                (plate / name).write_bytes(contents)
    except (OSError, ValueError) as error:
        parser.exit(1, f"{error}\n")


if __name__ == "__main__":
    main()
