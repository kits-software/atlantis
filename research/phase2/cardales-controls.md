# How unusual is the Cardales rise?

12 December 2026 · Public desk study · Doñana marshes, Spain

**It stands above its neighbours, but comparable rises often pass the same test.**
At [B, the published 2011 centre interpreted as WGS84](https://www.google.com/maps/search/?api=1&query=36.957500%2C-6.385000)
(36.957500, −6.385000), the original [0 of 24](hinojos-relief.md) result asked
what happens at fixed offsets. It did not ask how often a similarly sized
high looks like this. Of 39 other raised patches, 19 passed the height test
at least once. Ten equalled or exceeded B's 10 passing orientations.
Neither result identifies a building, a period or an ancient settlement.

[2011 locator, p. 4](https://vixra.org/pdf/1104.0035v1.pdf#page=4) ·
[Annotated comparison](../../plates/hinojos-locators.jpg) ·
[GeoJSON](../../spatial/phase2/cardales-controls/map-handoff.geojson) ·
[KML](../../spatial/phase2/cardales-controls/map-handoff.kml) ·
[Precision and source footprints](../../spatial/phase2/cardales-controls/map-handoff.manifest.json)

B labels a reading of an author's coordinates, not a surveyed monument or
a project inventory label. The source datum remains uncertain. The image
plate shows the small comparison crop, not the full terrain window. The
map shows data coverage, not new sites. No fieldwork is authorized.

## Two different denominators

The [design](cardales-controls-protocol.json) was hashed before examining
the wider raster or the local annual values, **after** seeing B and its
original comparison. That makes this exploratory. The [input register](cardales-inputs.json)
records file hashes, public requests, processing families and credits.

The 9 × 9 km [IGN MDT05](https://servicios.idee.es/wcs-inspire/mdt?SERVICE=WCS&VERSION=2.0.1&REQUEST=GetCapabilities)
grid exactly reproduces the original 600 × 600 cells in the overlap.
At 5 m spacing, retain connected highs at or above 2 m on this whole-metre
product. Discard edge-truncated objects and require the complete rotation
test. Centre the template at each object's arithmetic centroid, not the
best scoring position. Require at least 90% of its cells inside the union
of the mapped 2017 marsh classes. Match 8,425–33,700 m² (half to twice B).
The [full results](cardales-matched.json) retain the all-land comparison,
selection counts and de-identified object rows. The primary area group
was unchanged by the marsh filter.

| Other highs compared | At least one pass | At least B's 10 passes |
|---|---:|---:|
| Side connections, matched size | 19/39 | 10/39 |
| Entirely outside earlier grid, subset above | 16/31 | 8/31 |
| Diagonal connections allowed | 16/34 | 9/34 |
| Quarter to four times B's area, side connections | 24/93 | 11/93 |

The interior of a 230 × 140 m template had to stand at least 0.30 m above
**each** surrounding strip by median height. The coarse values cannot
measure a real 30 cm step. B's centroid differs from the published point
by 23.5 m; both give 10/18. These rotations are dependent, not 18 trials.
Objects can also share a parent landform. They are comparators of unknown
origin, not verified natural controls or a population sample.

The rectangular fit is less common: only 3 of 39 match or beat B's best
intersection-over-union of 0.524. Yet a same-axes ellipse fits B better
(0.661), as it does for 37/39 others. An equal-area ellipse is almost tied
at B (0.525); it beats the rectangle on 35/39. One external 17,150 m²
high passes all 18 angles and beats B's rectangular fit (0.528), while
also favouring an ellipse (0.671). The rectangle score measures overlap,
not connected walls, corners or construction.

## Does the high behave like drier ground?

Compare each season's median mapped flood duration inside B against nearby
1 m terrain cells within 200 m. Use native Landsat-scale pixel centres,
retain zeros and ties, and test a half-cell shift in four directions.
Positive means *longer outside*. The [annual results](cardales-flood.json)
include sample sizes, tails and eligibility. Series v2 covers the 11 selected
seasons from 1984–85 to 2024–25; v1 lacks the final season.

| Processing | Higher outside / tied / lower | Median outside minus inside | Range |
|---|---:|---:|---:|
| v2 | 7 / 4 / 0 | +40 nominal days | 0 to +133.5 |
| v1 | 7 / 3 / 0 | +47 nominal days | 0 to +176.5 |

All four shifts preserve every sign and eligibility. The series agree on
9/10 paired signs, but 1984–85 is +149 in v1 versus a tie in v2. Both
use Landsat; the [published v2 implementation](https://github.com/Digdgeo/ProtocoloV2/blob/1059aecb486187a3b6221baec96a12e45e6d4221/protocolo/productos.py#L329-L409)
uses terrain and slope masks. The deployed revision is not confirmed.
[Normalization](https://github.com/Digdgeo/ProtocoloV2/blob/1059aecb486187a3b6221baec96a12e45e6d4221/protocolo/hidroperiodo.py#L163-L193)
and an inconsistent WCS unit label are reasons to report nominal days,
not continuous water measurements. These are two processing checks, not
independent validation of the terrain, much less evidence of a building.

A dry patch is expected both on a natural rise and on raised construction.
[IGME's guide, p. 86](https://web.igme.es/LibrosE/GuiasGeo/donana_sp/92/)
describes natural levees and bars and their dissection by flooding.
[Local field mapping, pp. 50, 52](https://portalrediam.cica.es/recursosVisor/pdfs/aplicacionVegetacion/VE10/Z82_Donana.pdf#page=54)
documents dense reeds near Cardales; [the remote-sensing team](https://last-ebd.blogspot.com/2015/01/primeras-lluvias-del-invierno.html)
also describes water-tone differences. None assigns the cause at B.
[The field team's chronology argument, pp. 92–93](https://proyectohinojos.es/wp-content/uploads/2018/02/Celestinoetal_RazonesConservDonnana_2016.pdf#page=9)
concerns visible traces generally, not a dated sample here.

**What would change this?** A survey plan keyed to the author's outline,
a profile crossing that exact feature, and dated in-place construction
would distinguish the rivals. A shallow or off-target null cannot.
See [survey coverage](hinojos-survey-coverage.md) and, separately, the
[buried archaeology at Rajaldabas](rajaldabas.md).

## Sources and replay

Terrain © IGN, [scne.es](https://www.scne.es/), CC BY 4.0. Flood series:
[LAST-EBD / ICTS Doñana](https://geoportal.icts-donana.es/), Open Data
Andalucía, CC BY 4.0; [method](https://doi.org/10.3390/rs8090775).
Marsh mask: [M. de Felipe, 2026](https://doi.org/10.5281/zenodo.18109683),
CC BY-NC 4.0, noncommercial research. The [guide](https://migdetor.github.io/topodonana.github.io/en/content/hidroperiodos/)
describes six classes; the archive has seven. Only their union was used,
not day counts or the copyrighted final map. The names layer's actual
CRS is EPSG:4326 despite its filename. Pacil, Caño and Lucio are not
interchangeable point names.

From the project root with cached inputs, GDAL and NumPy:
`python3 -B scripts/cardales_matched.py --check` and
`python3 -B scripts/cardales_flood.py --check`. The control and flood
claims are bound to the [supplemental ledger](estuary-ledger.json).
