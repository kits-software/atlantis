# Where do five readers agree?

**17 December 2026.** [Open the blind viewer](../../plates/reader-agreement/explorer.html) · [KML](../../spatial/phase2/reader-agreement/map-handoff.kml) · [GeoJSON](../../spatial/phase2/reader-agreement/map-handoff.geojson) · [Previous five-window study](../blind-coasts/README.md)

**Four of five areas in each group produced a first-choice majority.** Allowing second choices raised the earlier group to five, not the controls. This small panel tells us what attracts attention. It does not show that consensus distinguishes evidence for Atlantis.

## Experiment journal

1. Reused the five exact first-date RGB images from the previous study, excluding the earlier readers and their votes. Fixed [the protocol and pool](design.json), then drew [five control areas from 16](draw.json) with a single saved seed and no redraw. Controls are other coastal landscapes, not certified empty ground. All ten windows measure 5.2 × 4.2 km (218.4 km² total). Four controls are French, two share satellite acquisition dates. Treat this as a descriptive comparison only.
2. Five fresh instances of the same model saw identical bytes in five different [orders](key.json). The instructions named no site, theory or preferred feature. Readers could pass or mark up to two boxes, offer an ordinary alternative and predict another date. File and project context could still suggest a broad topic. The coordinator knew the locations. This is not a double-blind study, five independent surveys or five different schools of interpretation.
3. [Reader 1](reader-1.json) · [2](reader-2.json) · [3](reader-3.json) · [4](reader-4.json) · [5](reader-5.json). Across 50 readings: **46 first marks, 12 second marks, four passes**. Every reader file matched its returned original. We checked the second date after voting, not as another vote.
4. Calculate overlap as rectangle intersection area divided by union. Every pair in a group must reach 0.20. No chains; only one vote per reader. Report the largest group per window, breaking ties by total pair overlap then label. The first-only column recomputes the maximum, not merely the number of first choices inside the winning group. A separate calculation reproduced all counts and groups. [Results](scores.json) · [Scoring code](../../scripts/agreement_score.py).
5. Varying the threshold to 0.10 or 0.35 or requiring centres within 250 m left the majority totals unchanged. F varied between three and four; I between one and two. The notable switch is E: two first choices to four with second choices. The two four-person groupings in B share three marks on the same lobed edge: not two more discoveries. No missing vote establishes physical absence. Zero field inspections, zero verified archaeological discoveries; overarching goal remains paused.

## All results

Location links are centres of median reader boxes, not site coordinates. Pairs show original and annotated first views. The viewer shows every individual mark, prediction, alternative and second date. Each reader ID has the form reader.choice.

| Where | Selection | Marks | First only | Either choice | Evidence |
|---|---|---:|---:|---:|---|
| [A · Sado · Abul](https://www.google.com/maps/search/?api=1&query=38.439816%2C-8.668015) | Earlier | 4 | 4/5 | 4/5 | [Pair](../../plates/reader-agreement/A-marks.png) · [Area](https://www.google.com/maps/@38.428607,-8.681721,15z) · [All marks](A-review.geojson) |
| [B · Mesas de Asta](https://www.google.com/maps/search/?api=1&query=36.792180%2C-6.191011) | Earlier | 10 | 3/5 | 5/5 | [Pair](../../plates/reader-agreement/B-marks.png) · [Area](https://www.google.com/maps/@36.788082,-6.177933,15z) · [All marks](B-review.geojson) |
| [C · Loukkos · Lixus](https://www.google.com/maps/search/?api=1&query=35.202672%2C-6.117941) | Earlier | 6 | 5/5 | 5/5 | [Pair](../../plates/reader-agreement/C-marks.png) · [Area](https://www.google.com/maps/@35.199734,-6.110132,15z) · [All marks](C-review.geojson) |
| [D · Barbate](https://www.google.com/maps/search/?api=1&query=36.198474%2C-5.899415) | Earlier | 7 | 5/5 | 5/5 | [Pair](../../plates/reader-agreement/D-marks.png) · [Area](https://www.google.com/maps/@36.203984,-5.909911,15z) · [All marks](D-review.geojson) |
| [E · Tinto · Domingo Rubio](https://www.google.com/maps/search/?api=1&query=37.209353%2C-6.882394) | Earlier | 8 | 2/5 | 4/5 | [Pair](../../plates/reader-agreement/E-marks.png) · [Area](https://www.google.com/maps/@37.199966,-6.910928,15z) · [All marks](E-review.geojson) |
| [F · Aiguillon, France](https://www.google.com/maps/search/?api=1&query=46.309088%2C-1.168688) | Drawn | 5 | 3/5 | 3/5 | [Pair](../../plates/reader-agreement/F-marks.png) · [Area](https://www.google.com/maps/@46.314948,-1.163935,15z) · [All marks](F-review.geojson) |
| [G · Santander Bay, Spain](https://www.google.com/maps/search/?api=1&query=43.436508%2C-3.798909) | Drawn | 5 | 5/5 | 5/5 | [Pair](../../plates/reader-agreement/G-marks.png) · [Area](https://www.google.com/maps/@43.423946,-3.791897,15z) · [All marks](G-review.geojson) |
| [H · Seudre, France](https://www.google.com/maps/search/?api=1&query=45.789385%2C-1.069159) | Drawn | 5 | 3/5 | 3/5 | [Pair](../../plates/reader-agreement/H-marks.png) · [Area](https://www.google.com/maps/@45.792925,-1.065873,15z) · [All marks](H-review.geojson) |
| [I · Vilaine estuary, France](https://www.google.com/maps/search/?api=1&query=47.495444%2C-2.422596) | Drawn | 2 | 2/5 | 2/5 | [Pair](../../plates/reader-agreement/I-marks.png) · [Area](https://www.google.com/maps/@47.492991,-2.409998,15z) · [All marks](I-review.geojson) |
| [J · Authie, France](https://www.google.com/maps/search/?api=1&query=50.358655%2C1.600614) | Drawn | 6 | 4/5 | 5/5 | [Pair](../../plates/reader-agreement/J-marks.png) · [Area](https://www.google.com/maps/@50.365073,1.615034,15z) · [All marks](J-review.geojson) |

![Same bay on two satellite dates and one aerial check](../../plates/reader-agreement/G-comparison.png)

## Interpreting the marks

**G · The strongest control.** The weakest pair of the five agreed boxes had 0.892 overlap, the highest minimum among the groups. All five offered a wake as an alternative and predicted it would move. The line persisted across April and August, with fixed endpoints. The [2023 aerial](https://www.google.com/maps/@43.436053,-3.799460,15z) shows the terminal and regular projections along the span. The [University of Cantabria](https://web.unican.es/campuscultural/huellas/Paginas/ARCO%20SUR%20SANTANDER/arco_sur_santander_recorrido.aspx) describes the Dynasol pier at Punta de Elechas, in service since 1966, with a 1.6 km over-water section. Agreement identified the right thing to inspect; a different date and source identified the thing itself.

![The cross-field strip on two aerial flights and Sentinel](../../plates/reader-agreement/B-comparison.png)

**B · Unresolved use.** Three first choices and two second choices converge on an approximately 2 km east-northeast band, different from the earlier north–south pick. Its [aerial footprint](https://www.google.com/maps/@36.792454,-6.191224,15z) contains a similar strip in 1956–57 and the 1973–86 series. Contrast is weak in 2004 and strong again in 2022. Earlier agricultural boundaries, access or utility infrastructure all fit. The 1918 sheet and manuscript are too generalized to establish its start. Search dated land-consolidation plans and field records for El Rosario before considering its function. The group also marked the scalloped ground examined in the prior study.

**A** · Four readers picked the same wedge. The base and corner recur; scrub and tracks are enough to explain it. Nobody picked the earlier reader’s water streak.

**C** · All five picked the same grid first. It is still visible on the second date. The earlier desk check located saltworks in this bend; the cells are not individually dated. [GREPOM's rehabilitation account](https://www.grepom.org/salines-lixus-oiseaux/) is locality evidence, not a date for these divisions.

**D** · All five picked the striped enclosure first. It is still present on the second date. The earlier aerials show that this layout replaced branching ground. Nobody picked the old reader’s fork. [Prior flight comparison](../../plates/blind-coasts/D-history.png) shows why the regularity is misleading.

**E** · Four picked the dark oval at the far right. The pale rim recurs; the 2022 aerial looks like a banked pond. Two noticed parts of the old creek, not a majority.

**F** · Three boxes overlap on the elbow. A fourth reader described a tighter part of the same trace. The check date shows the bend with different exposure of the surrounding flat.

**H** · Three readers picked the eastern fan of strips and two picked another to its west. A finer aerial shows a widespread network of divided basins. The second image is partly masked. [Aerial extent](https://www.google.com/maps/@45.788539,-1.072466,15z). The mosaic has no verified local flight day here.

**I** · Only two readers marked the faint margin; three passed. A slanted line is partly visible on the check date, but the boundary of the wedge remains uncertain.

**J** · Five readers picked the bright green plot. Much of its interior is masked on the later date. A finer aerial shows a banked, pond-like enclosure. The cause of the colour remains open. [Aerial extent](https://www.google.com/maps/@50.360963,1.601949,15z). The mosaic has no verified local flight day here.

## Evidence and limits

Contains modified Copernicus Sentinel data 2025 via [Earth Search](https://earth-search.aws.element84.com/v1/collections/sentinel-2-c1-l2a). [Original windows](../blind-coasts/windows.json) and [controls](controls.json) include dates, STAC items and projected bounds. C1 L2A 05.11 RGB, reflectance = DN × 0.0001 − 0.1, common display stretch, nearest 20 m classification to the native 10 m grid, only classes 4–6 and nonzero unsaturated inputs. Grey marks are excluded. [Masked images](../../scripts/agreement_inputs.py) use the original rendering code. Matches are approximate displays, not surveyed positions. Aerial and satellite grids are compared at corresponding nominal UTM edges without fine registration. No inferences about water depth, a past inundation or buried structures.

[Follow-up sources and hashes](aerials.json) · [Spanish historic orthos](https://pnoa.ign.es/pnoa-imagen/fotogramas-y-ortofotos-historicas), AMS and IGN, CC BY 4.0 scne.es · [IGN France BD ORTHO](https://www.data.gouv.fr/datasets/bd-ortho-r), Licence Ouverte 2.0. French mosaics were used only to check shape. [Case](case.json) · [Claim ledger](ledger.json) · [Audit](audit.json) · [Tests](../../scripts/test_agreement_score.py). Full GIS points are reading and image references; no access, account or field work authorized.
