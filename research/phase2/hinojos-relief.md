# Pacil de Cardales: what the original rectangle claim picked up

12 December 2026 · Public desk review · Doñana, Spain

**A persistent patch with a relative high is a defensible observation at
the later published position under a modern datum. A rectangular building
is not established.** The most important change to the earlier [imagery
review](hinojos-historical-imagery-persistence-test.md) is that its point
test used only the nominal position from 2004. The author later located the
same alleged feature about 207 m away. The second, approximately square
feature from 2004 is a separate hypothesis and was not moved.

**Follow-up:** [Matching other rises by area](cardales-controls.md)
changes the comparison. Nineteen of 39 pass this height screen. None of
the 24 original fixed offsets did. The two samples answer different
questions; the earlier result cannot establish rarity among similar highs.

![Four orthophotos, a duplicate 2022 crop with claim locators and a terrain view](../../plates/hinojos-locators.jpg)

Original orthophoto exports and MDT05 © IGN, [scne.es](https://www.scne.es/),
[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Crops, markers and
terrain colours are our own. Each panel spans 550 m, grid north up. The dark
and pale ends of the terrain scale are displayed heights, not a local survey
of the patch. [Plate metadata](../../plates/hinojos-locators.manifest.json)
and [four WMS requests](hinojos-aerial-sources.json).

## Which point?

[Kühne 2004](https://antiquity.ac.uk/projgall/kuhne300) gives a 230 × 140 m
outline. His coordinate includes ±6″ latitude and ±8″ longitude. The paper
does not specify a datum, confidence level or whether the figures represent
measurement error or extent. Treating them as bounds on a possible centre
gives a roughly 396 × 370 m search box, not a building footprint. In his
[2011 preprint, p. 4](https://vixra.org/pdf/1104.0035v1.pdf#page=4), the
same author gives a position 2″ north and 8″ west of the nominal one.
It lies at the west limit of that box. He describes a rise of about 30 cm.
This is the originator clarifying his claim, not a second discovery.

| Point | Conditional reading | Map |
|---|---|---|
| A | 2004 nominal, WGS84 | [36.956944, −6.382778](https://www.google.com/maps/search/?api=1&query=36.956944%2C-6.382778) |
| B | 2011, WGS84 | [36.957500, −6.385000](https://www.google.com/maps/search/?api=1&query=36.957500%2C-6.385000) |
| C | 2004 nominal, ED50 converted to WGS84 | [36.955771, −6.384112](https://www.google.com/maps/search/?api=1&query=36.955771%2C-6.384112) |
| D | 2011, ED50 converted to WGS84 | [36.956327, −6.386335](https://www.google.com/maps/search/?api=1&query=36.956327%2C-6.386335) |

These are public image-claim locators, not four archaeological candidates.
The project maps use ED50, which makes the alternative worth testing. That
does not establish the author's datum. Google Maps links for the
[modern](https://www.google.com/maps/@36.956944,-6.382778,15z) and
[ED50](https://www.google.com/maps/@36.955771,-6.384112,15z) boxes, the
[orthophoto exports](https://www.google.com/maps/@36.956473,-6.384949,15z),
[plate crop](https://www.google.com/maps/@36.957373,-6.384989,15z),
[WCS](https://www.google.com/maps/@36.957404,-6.383870,15z) and
[API](https://www.google.com/maps/@36.956933,-6.383827,15z) open centred
views. Exact corners are in the [GeoJSON](../../spatial/phase2/hinojos-relief/map-handoff.geojson)
and [KML](../../spatial/phase2/hinojos-relief/map-handoff.kml).
Opening links transmits their coordinates to the provider. No new field
action, buried-site location, map-label digitization or access is implied.

## Is there relief?

The [test protocol](hinojos-relief-protocol.json) was hashed before the
first elevation request. The historical claim and earlier imagery were
already known. At each position, measure the median of an inset interior
against four exterior strips on a 230 × 140 m template. Each angle must clear
0.30 m on **all four sides** to count. The comparison uses 18 rotations and
24 identically processed neighbours offset by multiples of 450 m. This
tests a particular plateau model, not the author's unspecified method of
estimating height. The protocol is a local freeze, not a registered study.

| Position | API angles clearing the numerical cutoff | WCS angles | API neighbour positions passing at any angle |
|---|---:|---:|---:|
| A | 0/18 | 0/18 | 3/24 |
| B | 11/18 | 10/18 | 0/24 |
| C | 0/18 | 0/18 | 0/24 |
| D | 0/18 | 0/18 | 0/24 |

At B all 432 comparison angles were measurable per product. At D the
smaller API extent left 357 of 432 eligible, with at least three eligible
angles per neighbour. These offset cells are landscape comparisons, not a
random or terrain-matched sample. Moving within the full printed range
matters. Of 221 one-arcsecond trial positions, 14 (modern) and 12 (ED50)
clear the API screen at some angle, versus 35 and 20 in WCS. There are 3,978
angle trials per box and product. Adjacent windows overlap heavily. Selecting
the best position after looking cannot identify the original footprint.

**Vertical limitation.** The Spanish [WCS](https://www.idee.es/csw-codsi-idee/srv/api/records/spaignwcs_mdt)
and [coverage API](https://api-coverages.idee.es/collections/EL.ElevationGridCoverage_25830_5_PB?f=json)
serve the same [first-coverage MDT05 family](https://www.idee.es/csw-codsi-idee/srv/api/records/spaignMDT05).
They are not two LiDAR acquisitions. The WCS delivers 360,000 cells, all
integers 1 or 2. A small ArcGrid check also returned whole metres. The API
limits width to 2,500 m, so a smaller window encloses the same claim points.
Its GeoTIFF declares EPSG:3042, the northing-first counterpart of EPSG:25830.
The raster axes run east and down toward the south. The nearest grid centres
are 0.605 m apart. Of 251,001 cells, 1,001 are masked. All 250,000 valid
values round to their WCS counterparts. 208,495 equal 1 or 2 exactly.
The decimals could reflect resampling, the original terrain interpolation
or both. The apparent best weakest-side contrast of 0.974 m at B is a
**model contrast**, not a measurement of a metre-high bank. The exact 30 cm
prediction remains unresolved. [All counts and comparisons](hinojos-relief.json).

## Does the shape require construction?

Two exploratory checks were added after seeing the terrain. Both use a
fixed centre and compare different shapes with the same freedom to rotate.

- **Aerial edge check.** A separate model reader saw only the four 1,200 m
  frames with a central-area cue. Its approximate mark fell 17.6 m from B
  and 193 m from A. It saw portions of straight edges, a concave lower edge,
  a hook toward the right and similar speckled patches nearby. This is a
  second interpretation of the same pixels. It is not a blind geographic
  search, field observation or independent acquisition.
- **Terrain footprint.** Across five display cutoffs, the connected patch at
  B spans 210–220 m east to west and 120–135 m north to south. Its occupied
  area is 15,100–19,000 m² versus 32,200 m² for the claimed full rectangle.
  Four- and eight-neighbour connectivity agree. The outer spans overstate
  how well a rectangle fills the patch. They do not measure walls.

| Comparison at B | Rectangle | Ellipse, same axes | Ellipse, same area as rectangle |
|---|---:|---:|---:|
| Aerial brightness step, narrow band | 11.86 | 15.96 | 11.29 |
| Intermediate band | 20.38 | 23.55 | 19.11 |
| Wide band | 32.94 | 36.52 | 36.26 |
| Terrain overlap at display level 1.5 | 0.513 | 0.566 | 0.503 |

The [aerial comparison](hinojos-aerial-comparison.json) uses absolute
inside/outside differences on a 0–255 brightness scale, averaged across
dates at a common angle per template. The polarity reverses in 1956–57.
These are neither calibrated reflectances nor tests of significance.
The [terrain comparison](hinojos-shape-controls.json) uses intersection
divided by union. The same-axes ellipse beats the rectangle at all five
levels. A larger equal-area ellipse loses narrowly at all five. A smaller
template has an advantage here. Shape preference is sensitive to area.

The strongest counterexample is an open-ended synthetic ridge. Rotation
lets it pass the four-sided relief test at 4 of 18 angles. An elliptical
platform passes at 18, a smooth Gaussian mound at 13, a clean rectangle at
15, and flat ground and a single step at zero. These controls demonstrate
why the screen detects relief without requiring closure or right angles.

A [seven-year Doñana field study](https://pmc.ncbi.nlm.nih.gov/articles/PMC7380465/)
links microrelief, inundation duration, salinity and vegetation. A natural
marsh high can therefore repeat across flights while changing tone. A
later modified platform or livestock feature can also persist. The
[project's own synthesis](https://proyectohinojos.es/en/proyecto/) favours
human modification for many forms, but places them no earlier than the
Islamic period. It rejects a link to the prehistoric marine event. This is
regional and project interpretation, not a direct date for B.

**Decision:** retain B as a surface feature for historical landscape
research. No demonstrated archaeological identity, date, city or transmission
to Plato follows. The [survey records](hinojos-survey-coverage.md) leave a
specific test open: recover the contemporary figure key, original profile
maps and a dated section registered to the same outline. An independently
processed, vertical-control-checked terrain product would test the height,
but even an excellent height measurement would not establish a date.

## Reproduction

The machine records linked above include request URLs and source hashes.
The [handoff manifest](../../spatial/phase2/hinojos-relief/map-handoff.manifest.json)
binds the geographic roles. The local ignored cache keeps the four exports
as `<layer>.png`, the WCS response as `mdt05.tif` and the API response as
`mdt05-api.tif` under `sources/cache/open-data/hinojos-csic/`. With NumPy,
GDAL 3.13.1, PROJ 9.8.1 and the IGN grid, run
`python3 -B scripts/hinojos_relief.py --check`,
`python3 -B scripts/hinojos_aerial.py --check` and
`python3 -B scripts/hinojos_shape_controls.py --check`.
Regenerate the spatial summary with `scripts/hinojos_aerial.py --handoff-tool`
followed by the reporting skill's `scripts/create_spatial_handoff.py` path.
The [renderer](../../scripts/render_hinojos_locators.py) uses Pillow,
macOS fonts and GDAL. No raw LiDAR points, local vertical checkpoints,
original IRS frame or calibrated seasonal reflectance were available
for this comparison.
