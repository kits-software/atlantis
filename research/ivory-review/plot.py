"""Draw the regional comparison from test_counts.py results. Render with rsvg-convert."""
import json
from html import escape
from pathlib import Path

root = Path(__file__).parent
data = json.loads((root / "counts.json").read_text())
early, late = data["matchingAllocations"][0].values()
counts = data["counts"]
assert sum(sum(counts[g]) for g in early) == sum(sum(counts[g]) for g in late) == 15
ink, soft, red, blue, taupe = "#1D2D32", "#455B5E", "#AD4025", "#14696D", "#857966"
parts = ['<svg xmlns="http://www.w3.org/2000/svg" width="1180" height="742" viewBox="0 0 1180 742">',
         '<title>The thirty entries behind two regional ivory counts</title>',
         '<rect width="1180" height="742" fill="#FCFAF4"/>']


def label(x, y, msg, size, color=ink, bold=False, serif=False, anchor="start"):
    font = "Georgia, serif" if serif else "Arial, sans-serif"
    weight = 700 if bold else 400
    parts.append(f'<text x="{x}" y="{y}" text-anchor="{anchor}" font-family="{font}" font-size="{size}" fill="{color}" font-weight="{weight}">{escape(msg)}</text>')


def mark(x, y, kind):
    if kind == 1:
        parts.append(f'<circle cx="{x}" cy="{y}" r="12" fill="{red}"/>')
    elif kind == 2:
        parts.append(f'<rect x="{x-11}" y="{y-11}" width="22" height="22" fill="{blue}"/>')
    else:
        parts.append(f'<path d="M{x} {y-13}l13 13 -13 13 -13 -13Z" fill="{taupe}"/>')


def line(x1, y1, x2, y2, color="#C6C9BF"):
    parts.append(f'<path d="M{x1} {y1}L{x2} {y2}" stroke="{color}" stroke-width="1.5"/>')


label(46, 45, "SOUTHWESTERN IBERIA    /    COPPER AGE IVORY", 16, soft, True)
label(1134, 45, "RECONSTRUCTION    •    2013 TABLES 2 & 4", 15, soft, True, anchor="end")
label(45, 109, "Ten Asian ivory labels, two groups of finds", 49, ink, serif=True)
label(46, 151, "One symbol represents one published entry. Several entries could come from a single tusk.", 22, soft)
for x, kind, name in [(59, 1, "Asian elephant"), (319, 2, "African elephant"), (596, 0, "Straight-tusked elephant (extinct)")]:
    mark(x, 201, kind)
    label(x+24, 208, name, 20, bold=True)
line(46, 238, 1134, 238)
line(590, 265, 590, 555)
left = ["Pit 402 · offcuts", "PP4 · worked ivory and tusk", "Montelirio", "Cueva Antoniana"]
right = ["Matarrubilla", "Señorío de Guzmán", "Los Algarbes"]
for x, title, sub, group, labels in [
    (46, "Earlier · Guadalquivir", "c. 3200/3000–2500 BCE", early, left),
    (623, "Later · Guadalquivir and Cádiz", "c. 2500–1900 BCE", late, right)]:
    label(x, 290, title, 30, ink, serif=True)
    label(x, 321, sub, 18, soft)
    idx = 0
    for j, g in enumerate(group):
        y = 425+39*j
        a, b, c = counts[g]
        label(x, y, labels[j], 19, ink)
        for k in [1]*b+[2]*c+[0]*a:
            mark(x+14+idx*34, 366, k)
            idx += 1
        components = [f"{n} {cat}" for n, cat in [(b,"Asian"),(c,"African"),(a,"extinct")] if n]
        label(x+510, y, " + ".join(components), 18, red if b else soft, True, anchor="end")
    assert idx == 15
line(46, 576, 1134, 576)
label(46, 618, "Only one allocation matches both rows when all seven groups stay intact.", 25, ink, True)
label(46, 655, "Splitting groups allows other matches. The counts alone cannot establish species, trade routes or shipment numbers.", 19, soft)
label(46, 705, "Derived from García Sanjuán et al. (2013), pp. 623 and 626–627. Classifications as published. Repeated sample labels retained.", 16, soft)
parts.append("</svg>")
(root / "ivory.svg").write_text("\n".join(parts))
