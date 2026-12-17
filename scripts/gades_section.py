import argparse
import json
import shutil
import struct
import subprocess
from dataclasses import dataclass
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
from xml.etree import ElementTree as ET


WIDTH, HEIGHT = 1600, 1040
DATUM_Y = Decimal(355)
PX_PER_CM = Decimal("0.124")
AXIS_TOP_CM, AXIS_BASE_CM = 500, -4200
PAPER, INK, MUTED = "#f8f5ed", "#173e3b", "#48615a"
RULE, DATUM, PANEL = "#b0b9ac", "#91a99f", "#e9eee6"
SEED_INK = "#825023"
SANS, SERIF = "Avenir Next, Arial, sans-serif", "Georgia, serif"


@dataclass(frozen=True)
class Bed:
    unit: str
    top_cm: int
    base_cm: int


@dataclass(frozen=True)
class Rates:
    printed_bound: int
    ce_bound: int
    top_cm: int
    base_cm: int
    thickness_mm: int
    printed_span: Decimal
    ce_span: Decimal
    published: int
    sensitivity: Decimal


@dataclass(frozen=True)
class Section:
    core2: tuple[Bed, ...]
    seed_cm: int
    seed_ce: tuple[int, int]
    core3_surface_cm: int
    core3_interval: Bed
    rates: Rates


def fields(value, length, label):
    if not isinstance(value, list) or len(value) != length:
        raise ValueError(f"Expected {length} fields in {label}")
    return value


def integers(values, label):
    if any(type(value) is not int for value in values):
        raise ValueError(f"Expected integers in {label}")
    return tuple(values)


def decimal_value(value, label):
    if type(value) not in (int, Decimal) or not Decimal(value).is_finite():
        raise ValueError(f"Expected a finite number in {label}")
    return Decimal(value)


def midpoint(lower, upper):
    return Decimal(lower + upper) / 2


def read_rates(rows, seed_cm, seed_ce):
    if not isinstance(rows, list) or len(rows) < 2:
        raise ValueError("Expected the two top interval rate rows")
    top, printed_bound, upper, top_mid, printed_span, mm, published = fields(rows[0], 7, "first rate row")
    base, fig_lower, fig_upper, fig_mid, _, _, _ = fields(rows[1], 7, "figurine rate row")
    integers((top, printed_bound, upper, mm, published, base, fig_lower, fig_upper), "rate rows")
    if (top, printed_bound, upper) != (-seed_cm, -seed_ce[0], seed_ce[1]):
        raise ValueError("The printed rate row must differ from the seed range only in its lower sign")
    if base <= top or mm != (base - top) * 10 or fig_lower >= fig_upper:
        raise ValueError("Inconsistent rate interval thickness or figurine bounds")

    # Use the table's signed year labels without converting BCE/CE to elapsed years.
    figurine = midpoint(fig_lower, fig_upper)
    printed_mid = midpoint(printed_bound, upper)
    printed_span = decimal_value(printed_span, "printed year difference")
    if (
        decimal_value(top_mid, "printed midpoint") != printed_mid
        or decimal_value(fig_mid, "figurine midpoint") != figurine
        or printed_span != printed_mid - figurine
        or printed_span <= 0
    ):
        raise ValueError("Rate rows disagree with their signed midpoints")
    if (mm / printed_span).quantize(Decimal(1), rounding=ROUND_HALF_UP) != published:
        raise ValueError("The arithmetic no longer reproduces the published top rate")

    ce_span = midpoint(*seed_ce) - figurine
    assert ce_span > printed_span
    sensitivity = (mm / ce_span).quantize(Decimal("0.1"), rounding=ROUND_HALF_UP)
    return Rates(printed_bound, seed_ce[0], -top, -base, mm, printed_span, ce_span, published, sensitivity)


def read_section(payload):
    try:
        if payload["caseId"] != "gades-harbour-test":
            raise ValueError("Not the Gades harbour test input")
        core2, core3 = payload["val18"], payload["core3"]
        if (core2["id"], core3["id"]) != ("VAL-18/Core 2", "VAL-18/Core 3"):
            raise ValueError("The section requires the two specified 2018 cores")
        surface2, surface3, bottom2 = integers(
            (core2["surfaceCm"], core3["surfaceCm"], core2["bottomCm"]), "core levels"
        )
        if not (0 < surface2 <= AXIS_TOP_CM and 0 < surface3 <= AXIS_TOP_CM):
            raise ValueError("Core surfaces are outside the plotted elevation range")
        if set(core2["unitsCm"]) != set("ABCDEF"):
            raise ValueError("Unexpected core 2 units")

        beds, expected_top = [], 0
        for unit in "FEDCBA":
            top, base = integers(fields(core2["unitsCm"][unit], 2, unit), unit)
            if top != expected_top or base <= top:
                raise ValueError(f"Noncontiguous or inverted core 2 unit {unit}")
            beds.append(Bed(unit, surface2 - top, surface2 - base))
            expected_top = base
        if expected_top != bottom2 or not AXIS_BASE_CM <= beds[-1].base_cm < 0:
            raise ValueError("Core 2 base disagrees with reported or plotted depth")

        seed_rows = [row for row in core2["rows"] if row[0] == "Beta-509383"]
        if len(seed_rows) != 1:
            raise ValueError("Expected one core 2 seed row")
        _, seed_ground, seed_sea, _, _, material = fields(seed_rows[0], 6, "seed row")
        integers((seed_ground, seed_sea), "seed depths")
        seed_elev = -seed_sea
        if material != "seed" or surface2 - seed_ground != seed_elev:
            raise ValueError("Seed depth does not agree between surface and sea datums")
        unit_b = beds[-2]
        if not unit_b.base_cm < seed_elev < unit_b.top_cm:
            raise ValueError("Seed must lie in unit B below the unit C sand base")
        seed_ce = integers(fields(core2["proseSeedCE"], 2, "CE seed range"), "CE seed range")
        if not 0 < seed_ce[0] < seed_ce[1]:
            raise ValueError("Expected a positive CE seed range")

        top3, base3 = integers(fields(core3["oldUnitFSeaCm"], 2, "core 3 interval"), "core 3 interval")
        if core3["assay"] is not None or not 0 < top3 < base3 <= -AXIS_BASE_CM:
            raise ValueError("Core 3 must supply an undated interval within the plotted range")

        rates = read_rates(core2["rates"], seed_elev, seed_ce)
        if not unit_b.base_cm < rates.base_cm < rates.top_cm < unit_b.top_cm:
            raise ValueError("Both bounds of the top rate interval must lie within unit B")
    except (IndexError, KeyError, TypeError) as error:
        raise ValueError(f"Missing or malformed section input: {error}") from error

    return Section(tuple(beds), seed_elev, seed_ce, surface3, Bed("F", -top3, -base3), rates)


def y(elevation_cm):
    return DATUM_Y - elevation_cm * PX_PER_CM


def signed(value):
    return f"{value:+}".replace("-", "−") if value else "0"


def signed_m(cm):
    return signed(cm // 100 if cm % 100 == 0 else Decimal(cm).scaleb(-2))


def metres(amount_cm):
    return f"{Decimal(amount_cm).scaleb(-2):.2f}"


def level(cm):
    return f"{signed(Decimal(cm).scaleb(-2))} m"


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


def texture_defs(svg):
    defs = node(svg, "defs")
    sand = node(defs, "pattern", id="sand", patternUnits="userSpaceOnUse", width=12, height=12)
    rect(sand, 0, 0, 12, 12, "#e4c483")
    for x, top, radius in ((3, 3, 1.15), (9, 6, 0.9), (5, 10, 0.8)):
        node(sand, "circle", cx=x, cy=top, r=radius, fill="#a47738")
    coarse = node(defs, "pattern", id="coarse", patternUnits="userSpaceOnUse", width=27, height=19)
    rect(coarse, 0, 0, 27, 19, "#efdfb5")
    node(coarse, "path", d="M3 4l4-2 4 2-1 4-5 1z M16 12l4-3 4 2 1 4-5 2-4-2z",
         fill="#d5b875", stroke="#96764d", stroke_width="1.1", stroke_linejoin="round")


def draw_bed(group, bed, x, width, fill, element_id):
    top, base = y(bed.top_cm), y(bed.base_cm)
    assert y(AXIS_TOP_CM) <= top < base <= y(AXIS_BASE_CM)
    return rect(group, x, top, width, base - top, fill, id=element_id,
                data_elevation_top_cm=bed.top_cm, data_elevation_base_cm=bed.base_cm)


def draw_axis(svg):
    group = node(svg, "g", id="signed-elevation-axis")
    label(group, 72, 231, "01  /  THE CORE LOGS", 20, weight=700, letter_spacing=1.8)
    label(group, 930, 231, "Elevation (m) relative to present sea level", 20,
          fill=MUTED, text_anchor="end")
    axis_x = 146
    line(group, axis_x, y(AXIS_TOP_CM), axis_x, y(AXIS_BASE_CM), MUTED)
    for elevation in range(500, -4001, -500):
        tick_y = y(elevation)
        line(group, axis_x - 8, tick_y, axis_x, tick_y, MUTED)
        label(group, axis_x - 16, tick_y + 7, signed(elevation // 100), 22,
              fill=MUTED, text_anchor="end", weight=600 if elevation == 0 else 500)
    line(group, axis_x, y(0), 930, y(0), DATUM, stroke_dasharray="4 6")


def draw_core2(svg, section):
    group = node(svg, "g", id="core-2")
    x, width = 221, 88
    right = x + width
    beds = section.core2
    surface, bottom = beds[0].top_cm, beds[-1].base_cm
    fills = {"F": "#e3e7d8", "E": "#e9e3ce", "D": "#d8e1d6", "C": "url(#sand)",
             "B": "#c2d5cb", "A": "#e1e7db"}

    label(group, x, 275, "Core 2", 31, weight=700)
    for bed in beds:
        draw_bed(group, bed, x, width, fills[bed.unit], f"core2-{bed.unit}")
        if bed is not beds[0]:
            line(group, x, y(bed.top_cm), right, y(bed.top_cm), MUTED, 1.25)
        center = (y(bed.top_cm) + y(bed.base_cm)) / 2
        size = 17 if bed.unit == "E" else 24
        label(group, x + width / 2, center + size // 3, bed.unit, size, weight=700, text_anchor="middle")
    rect(group, x, y(surface), width, y(bottom) - y(surface), "none", stroke=INK, stroke_width=1.75)
    line(group, right, y(surface), right + 14, y(surface), MUTED)
    label(group, right + 24, y(surface) + 7, f"{level(surface)} surface", 21, fill=MUTED)

    sand = beds[3]
    assert sand.unit == "C" and sand.base_cm == beds[4].top_cm
    label(group, right + 31, 522, "Unit C sands", 28, weight=700)
    sand_base, seed = y(sand.base_cm), y(section.seed_cm)
    assert sand_base < seed < y(beds[4].base_cm)
    node(group, "path", d=f"M{right} {sand_base}l28 -25h10", fill="none", stroke=INK, stroke_width=1.8)
    label(group, 356, sand_base - 17, f"Sand base  {level(sand.base_cm)}", 22, weight=600)

    node(group, "path", d=f"M{right} {seed}h10l23 32h6", fill="none", stroke=SEED_INK, stroke_width=2)
    node(group, "circle", id="core2-seed", cx=right + 10, cy=seed, r=4, fill=SEED_INK,
         data_elevation_cm=section.seed_cm)
    label(group, 356, seed + 40, f"B seed  {level(section.seed_cm)}", 22, fill=SEED_INK, weight=700)
    lo, hi = section.seed_ce
    label(group, 354, seed + 74, f"{lo}–{hi} CE", 31, fill=SEED_INK, family=SERIF)
    gap = metres(sand.base_cm - section.seed_cm)
    label(group, 356, seed + 102, f"{gap} m beneath sand base", 21, fill=MUTED)
    label(group, 356, seed + 129, "Not an event date", 21, weight=700)
    label(group, x, 899, f"Core 2 log ends at {level(bottom)}", 20, fill=MUTED)


def draw_core3(svg, section):
    group = node(svg, "g", id="core-3")
    x, width = 645, 88
    bed = section.core3_interval
    surface_y = y(section.core3_surface_cm)
    label(group, x, 275, "Core 3", 31, weight=700)
    # The surface tick is a datum only. No log geometry is drawn outside the reported interval.
    line(group, x, surface_y, x + width, surface_y, INK, 1.75)
    line(group, x, surface_y - 4, x, surface_y + 4, INK, 1.75)
    label(group, x + width + 15, surface_y + 7, f"{level(section.core3_surface_cm)} surface", 21, fill=MUTED)
    interval = draw_bed(group, bed, x, width, "url(#coarse)", "core3-F")
    interval.set("stroke", INK)
    interval.set("stroke-width", "1.75")
    label(group, x + width + 15, y(bed.top_cm) + 5, "Coarse Unit F", 24, weight=700)
    label(group, x + width + 15, y(bed.top_cm) + 30, "2020 label", 20, fill=MUTED)
    label(group, x + width + 15, y(bed.top_cm) + 60,
          f"{signed_m(bed.top_cm)} to {signed_m(bed.base_cm)} m", 22, weight=600)
    label(group, x + width + 15, y(bed.top_cm) + 89, "No direct date", 21, weight=700)
    label(group, x, 690, "Only this interval is shown.", 21, fill=MUTED)


def draw_rates(svg, rates):
    group = node(svg, "g", id="rate-sensitivity")
    rect(group, 977, 203, 551, 704, PANEL)
    left, right = 1013, 1492
    label(group, left, 247, "02  /  RATE SENSITIVITY", 20, weight=700, letter_spacing=1.65)
    label(group, left - 2, 309, "One sign, two rates", 43, family=SERIF, weight=400)
    label(group, left, 350, "Top interval in the published calculation", 22, fill=MUTED)
    label(group, left, 381, f"{level(rates.top_cm)} to {level(rates.base_cm)}  ·  {metres(rates.thickness_mm // 10)} m thick",
          22, weight=600)

    line(group, left, 411, right, 411)
    line(group, 1241, 434, 1241, 642)
    scenarios = (
        (left, "AS PRINTED", rates.printed_bound, rates.published, rates.printed_span),
        (1269, "WITH CE BOUND", rates.ce_bound, rates.sensitivity, rates.ce_span),
    )
    for x, heading, bound, value, span in scenarios:
        label(group, x, 451, heading, 18, weight=700, letter_spacing=1.55)
        label(group, x, 488, f"{signed(bound)} lower bound", 22, fill=MUTED)
        label(group, x - 3, 571, str(value), 88, family=SERIF, weight=400)
        label(group, x, 614, "mm/yr", 24, weight=700)
        label(group, x, 647, f"{span:.1f} label years", 21, fill=MUTED)

    line(group, left, 676, right, 676)
    label(group, left, 719, "Published signed-midpoint convention", 22, weight=700)
    label(group, left, 751, f"{rates.thickness_mm:,} mm ÷ difference between midpoints", 22, fill=MUTED)
    label(group, left, 821, "Both assign an assumed year to a figurine.", 23, weight=700)
    label(group, left, 854, "Neither is a measured sedimentation rate.", 22, fill=MUTED)


def render_svg(section):
    svg = ET.Element("svg", {"xmlns": "http://www.w3.org/2000/svg", "width": str(WIDTH),
                             "height": str(HEIGHT), "viewBox": f"0 0 {WIDTH} {HEIGHT}",
                             "role": "img", "aria-labelledby": "title desc"})
    node(svg, "title", id="title").text = "What the Cádiz cores can date"
    node(svg, "desc", id="desc").text = (
        "Independent 2018 core intervals on one elevation scale relative to present sea level. "
        f"Core 2 has a seed at {level(section.seed_cm)} in unit B below the unit C sands. "
        "The seed dates material, not an event. Core 3 shows only its undated coarse interval. "
        "A sign change in the seed's lower date bound changes the published top-interval calculation from "
        f"{section.rates.published} to {section.rates.sensitivity} millimetres per year, both conditional on an assumed figurine year."
    )
    texture_defs(svg)
    rect(svg, 0, 0, WIDTH, HEIGHT, PAPER)
    label(svg, 72, 60, "GADES  /  VALCÁRCEL  /  2018", 21, weight=700, letter_spacing=2.2)
    label(svg, 67, 130, "What the Cádiz cores can date", 65, family=SERIF, weight=400)
    label(svg, 72, 172, "An elevation comparison and a test of the published rate calculation.", 24, fill=MUTED)
    line(svg, 72, 193, 1528, 193)
    draw_axis(svg)
    draw_core2(svg, section)
    draw_core3(svg, section)
    draw_rates(svg, section.rates)
    line(svg, 72, 931, 1528, 931)
    label(svg, 72, 971,
          "Sources: Salomon et al. (2020), table 1 and §§4.1–4.2; Bernal-Casasola et al. (2023), figs. 6–7.",
          21, fill=MUTED)
    label(svg, 72, 1002, "Horizontal positions are schematic. No beds are correlated.", 21, weight=700)
    ET.indent(svg, space="  ")
    return ET.tostring(svg, encoding="utf-8", xml_declaration=True) + b"\n"


def render_png(svg_bytes):
    renderer = shutil.which("rsvg-convert")
    if renderer is None:
        raise ValueError("rsvg-convert is required to generate the PNG")
    result = subprocess.run([renderer, "--format", "png"], input=svg_bytes, capture_output=True)
    if result.returncode:
        raise ValueError(f"rsvg-convert failed: {result.stderr.decode(errors='replace').strip()}")
    png = result.stdout
    if png[:16] != b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR" or len(png) < 24:
        raise ValueError("Renderer did not return a valid PNG header")
    if struct.unpack(">II", png[16:24]) != (WIDTH, HEIGHT):
        raise ValueError("Rendered PNG dimensions disagree with the plate")
    return png


def main(argv=None):
    parser = argparse.ArgumentParser(description="Draw the Cádiz core comparison and rate sensitivity.")
    parser.add_argument("--check", action="store_true", help="check that generated bytes match the existing plate files")
    args = parser.parse_args(argv)
    root = Path(__file__).resolve().parents[1]
    source = root / "research" / "phase2" / "gades-inputs.json"
    plate = root / "plates" / "gades"
    try:
        section = read_section(json.loads(source.read_text(encoding="utf-8"), parse_float=Decimal))
        svg = render_svg(section)
        artifacts = {"section.svg": svg, "section.png": render_png(svg)}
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
