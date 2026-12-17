# Guadalete: the shell that changed centuries

13 December 2026 · [Earlier inlet question](velez.md) · [Athenian evidence](gadeiran.md) · [Sources](guadalete-inputs.json) · [Numerical audit](guadalete-check.json) · [Claim review](guadalete-audit.json)

**A western estuary has a genuine pre-Platonic lead, but not a dated closure.** In [the back of the Valdelagrana barrier](https://www.google.com/maps/search/?api=1&query=36.561300%2C-6.200830), the shell sample GX-21805 is likely much older than its age on a recent public map suggests. The original measurements put its growth before Plato under several tested assumptions. The section shows local sediment change. It does not show all ways to sea closing. This is the Guadalete in the Bay of Cádiz, **not** the [Guadalquivir at Sanlúcar](bar.md) or the Vélez by Málaga.

![One shell, three inputs under identical diagnostic calibration](../../plates/guadalete/shell.png)

## What happened to the date?

Start at [Lario’s 1996 thesis, printed p. 172, Table 4.4](https://oai.e-spacio.uned.es/server/api/core/bitstreams/38dfb105-fa96-48c2-a78a-dcef040ebc59/content#page=186). Two adjacent columns give the before and after values. The note specifies a reservoir correction of −440 ± 85 years. Shells incorporate carbon from water, which can differ in age from atmospheric carbon. A historical adjustment to make a marine sample comparable with an atmospheric reference is not a second laboratory measurement or a local deviation from a modern marine curve.

| Evidence for PSM108/6, 6.80 m | Reported radiocarbon years BP | Reported calendar result, years before 1950 |
|---|---:|---:|
| [Lario 1996, first → second column](https://oai.e-spacio.uned.es/server/api/core/bitstreams/38dfb105-fa96-48c2-a78a-dcef040ebc59/content#page=186) | 2,985 ± 50 → 2,545 ± 100 | 2,740; printed 2σ 2,980–2,460 |
| [Dabrio et al. 2000, Table 1 and note a](https://www.ancientportsantiques.com/wp-content/uploads/Documents/PLACES/Spain-Portugal/CadizHuelva-Dabrio2000.pdf#page=10) | 2,545 ± 100 | 2,740 |
| [Lario et al. 2002, Table 1, p. 173](https://ocot.usal.es/wp-content/uploads/sites/30/2017/10/lario2002.pdf#page=3) | 2,985 ± 50 | 2,730 |
| [SeaProxy Cádiz](https://dist.altervista.org/seaproxy/cadiz/index.html), [snapshot data](https://dist.altervista.org/seaproxy/cadiz/data_test.json), ID 589 | 2,105 ± 185 | 1,675 ± 445 |

The first three publications share a lab ID. SeaProxy carries the corresponding sample name, not the lab certificate. Its sample elevation of −5.75 m also reproduces −6.80 + 1.05 m, the listed mean high water offset. The [section caption](https://www.ancientportsantiques.com/wp-content/uploads/Documents/PLACES/Spain-Portugal/CadizHuelva-Dabrio2000.pdf#page=8) says the logs use the high-tide mark. This makes the match stronger; it is not an independent survey of the datum.

**The discrepancy repeats.** I matched the 20 Guadalete core rows of the 2002 table to the thesis and 2000 table by lab ID, then joined all 16 PSM names in the map data to those rows. This is a fixed publication comparison, not a random sample. The live export is a multi-region collection of 604 entries, so I retained its digest and a compact extract.

- **10 of 10 matched shells:** original to historical age −440, then historical to map −440 again. In the second step the uncertainty increases by exactly 85, by addition rather than quadrature. GX-21805 thus changes by **880 radiocarbon years**, not 880 calendar years.
- **5 of 6 matched plant or peat samples:** the historical columns were identical, then the map value shifted by −440 and its uncertainty increased by 85. PSM109/4 is the unchanged exception. This is not a coherent material-specific adjustment. PSM104/C20 also has 185 in the calendar-age field and 8,993 in its positive uncertainty field. Those fields are suspect; I did not swap them.
- No exact map name matched PSM104/C3 or PSM105/3, /4 or /5. They are **unmatched**, not evidence that deposits are missing. PSM107/1 also has 28.80 vs 28.2 m in the two published tables. [PSM107](https://www.google.com/maps/search/?api=1&query=36.564500%2C-6.199460) and [PSM109](https://www.google.com/maps/search/?api=1&query=36.564500%2C-6.199460) share a database coordinate, but [Dabrio fig. 2](https://www.ancientportsantiques.com/wp-content/uploads/Documents/PLACES/Spain-Portugal/CadizHuelva-Dabrio2000.pdf#page=5) plots them separately with PSM108 between on the section line. Do not triangulate a channel from the duplicate location.

## Could this just be a field label?

[Caporizzo et al. 2024, §3.1](https://www.vliz.be/imisdocs/publications/408890.pdf#page=5) report Marine20 and ΔR −108 ± 31. Their [Table 3](https://www.vliz.be/imisdocs/publications/408890.pdf#page=11) calls its age column conventional radiocarbon age. Its PSM102/18 and PSM110/2 entries read 5.52 ± 0.21 and 5.30 ± 0.18 ka. These are close to the map’s 5,525 ± 210 and 5,300 ± 185, not the thesis’s 6,405 ± 95 and 6,180 ± 55.

I ran the three alternative inputs through the same calibration and compared the outer midpoint and half-width of the 95.45% highest-density intervals with the map. All values below are **calendar BP**, rounded to the nearest whole year for display. A midpoint is not a median and the outer span can include gaps.

| Core | Map | Using map input | Using original input |
|---|---:|---:|---:|
| [PSM102/18](https://www.google.com/maps/search/?api=1&query=36.597300%2C-6.187710) | 5,818 ± 471 | 5,818 ± 473 | 6,787 ± 284 |
| [PSM108/6](https://www.google.com/maps/search/?api=1&query=36.561300%2C-6.200830) | 1,675 ± 445 | 1,675 ± 446 | 2,708 ± 204 |
| [PSM110/2](https://www.google.com/maps/search/?api=1&query=36.551700%2C-6.177380) | 5,572 ± 458 | 5,573 ± 459 | 6,528 ± 202 |

The map-input results differ from the database by at most 1.5 years before rounding. The earlier inputs miss the three centres by hundreds of years. **The evidence is consistent with a repeated reservoir correction.** It does not identify which worksheet, import or processing stage introduced it. Nor does it license rejection of unrelated samples or the whole paper.

**What the missing row means.** PSM108/6 is not among the 14 named index points in Table 3. SeaProxy lists a *terrestrial limiting point* from back-barrier deposits, not a precise former sea surface. [Section 4.2](https://www.vliz.be/imisdocs/publications/408890.pdf#page=9) includes an endpoint of 1.67 ± 0.445 cal ka BP for reinterpreted intertidal samples. This is compatible with ID 589, not an explicit sample citation. Absence from the printed list is weak evidence about the underlying model. The same section gives 5.86 ± 0.428 at the other end, close to PSM102/3, also not the PSM102/18 index point. I could not verify the full supplement or CALIB input. The publisher page denied access; the repository exposed the article. The linked map data were available.

## An age for shell growth, not for the sea becoming impassable

The chart holds the reported settings fixed to diagnose the data path. It is not a recommendation to subtract a total reservoir age and then run Marine20. ΔR is curve-specific ([Heaton et al.](https://doi.org/10.1017/RDC.2022.66)); the offset quoted from 2013 predates Marine20. As a different check, the old adjusted 2,545 ± 100 on IntCal20 gives **896–873 and 838–403 BCE**, if the original adjustment made the result atmospheric-equivalent.

Using only **2,985 ± 50**, [Marine20](https://intcal.org/curves/marine20.14c), a uniform calendar grid and independent Gaussian laboratory, curve and offset uncertainties, I tested zero and [three Andalusian offsets, Table 1](https://www.aequa.es/CyG/revista/volumen_39/CyG_39_3y4_conversion.pdf#page=6). Regional comparisons are not measurements of the water where this shell grew.

| ΔR and uncertainty, years | 95.45% highest-density range |
|---|---|
| 0, global reference | 800–438 BCE |
| −216 ± 38, pooled | 1111–727 BCE |
| −270 ± 43, lower subset | 1178–774 BCE |
| −23 ± 81, upper subset | 905–387 BCE |

All four runs put over 99% of their conditional mass before 347 BCE. This is **not** the probability that a closure happened, or a date for the story. We do not have a verified species, articulation, life position, time spent in sediment, contemporary local offset or in-place sealing contact for GX-21805. A reworked older shell can enter younger sand.

## Three different water questions

**A migrating channel.** [Lario, p. 186, fig. 4.23](https://oai.e-spacio.uned.es/server/api/core/bitstreams/38dfb105-fa96-48c2-a78a-dcef040ebc59/content#page=200) attaches 2,545 ± 100 to the base of a shallow sand body in PSM108. The deeper main palaeo-San Pedro channel is separately labelled. [Dabrio fig. 4](https://www.ancientportsantiques.com/wp-content/uploads/Documents/PLACES/Spain-Portugal/CadizHuelva-Dabrio2000.pdf#page=8) associates the date with a contact in the inlet and flood-delta succession. These are related diagrams, not replicated observations. The database locator is about 918 m from S1 and 8.13 km from the settlement reference. No single vertical profile gives the shallowest point along every possible route.

**A second core with an independent problem.** In [Alonso et al., Table I](https://www.ancientportsantiques.com/wp-content/uploads/Documents/ETUDESarchivees/Tsunamis/TsunamisCadiz-Alonso2015.pdf#page=8) and [fig. 3](https://www.ancientportsantiques.com/wp-content/uploads/Documents/ETUDESarchivees/Tsunamis/TsunamisCadiz-Alonso2015.pdf#page=12), the 4.8 m S1 sample is 2,895 ± 50 BP, the 6 m sample 2,615 ± 50. Deeper is **280 years younger**, 3.96 combined laboratory standard errors if independent, before calibration. The authors regard them as practically coeval. The printed ranges (973–729 and 702–357 BCE) are actually separated by 27 years. [Caporizzo et al. 2021, proof pp. 9–13](https://www.ancientportsantiques.com/wp-content/uploads/Documents/PLACES/Spain-Portugal/DonaBlancaLaMartela%26SanPedro-Caporizzo2021.pdf#page=9) reuse the samples and print ranges separated by 34 years. Their §5.4.2 discusses the dates in U4, while Table 3 gives U1 and U3; fig. 9 distinguishes U3 and U4. The table’s 6 m depth, the printed collar +1.6 m and the plotted lower date near −3.6 m also warrant reconciliation. SeaProxy ID 553 reports **−3.70 m** for the *4.8 m* sample; +1.60 minus 4.80 gives −3.20 m. A diagram is not a survey record. Do not repair these differences by moving a sample to a preferred level.

The marine event hypothesis in [Alonso pp. 106–108](https://www.ancientportsantiques.com/wp-content/uploads/Documents/ETUDESarchivees/Tsunamis/TsunamisCadiz-Alonso2015.pdf#page=13) is a **breach and channel capture** in the barrier, not the loss of all passage. They allow storms as well as a tsunami. Neither the sharp-looking breach nor the reversed dates independently establish a catastrophe. S4’s 4.0 and 2.5 m samples instead bracket a long period of marsh development. They are not the two ends of a measured sea route.

**Which mouth?** [Dabrio et al., discussion](https://www.ancientportsantiques.com/wp-content/uploads/Documents/PLACES/Spain-Portugal/CadizHuelva-Dabrio2000.pdf#page=19) infer that a northern course provided the main sediment supply in early H3. Alonso and the [later mapping synthesis](https://rodin.uca.es/bitstream/10498/29643/1/2023_0526.pdf#page=9) put an earlier principal outlet farther south and entertain an artificial northern opening around the change of era. These chronologies use different age conventions. The straight alignment and [historical case for engineering](https://www.academia.edu/6983195/El_Puerto_Gaditano_de_Balbo_El_Puerto_de_Santa_Mar%C3%ADa_C%C3%A1diz) do not date excavation. [Arteaga et al. pp. 35–41](https://rodin.uca.es/bitstream/10498/9133/1/34588103.pdf#page=15) give important independent logs but the wood date FER 224, KIA 13086, belongs to a much earlier lagoon and groundwater limited recovery in loose sands. Natural breaching, later enlargement and migration remain live alternatives.

## Map and next decisions

[Google Earth](../../spatial/phase2/guadalete/map-handoff.kml) · [GeoJSON](guadalete-places.geojson). Each position is a reported reference only. The duplicate is deliberate. S1/S4 use SeaProxy as displayed, not a guessed datum transformation of the abbreviated 2015 UTM strings. For the unlocated Hoffmann cores and La Martela interpretation, use the [published survey plates](https://rodin.uca.es/bitstream/10498/30033/4/P%c3%a1ginas%20desdeNon-Intrusive%20Methodologies%20for%20Large%20Area%20Urban%20Research-1.pdf#page=2), not a precise invented basin coordinate. None of the locators identifies ancient water depth. No field access, collecting or outreach authorized.

| Google Maps | Origin | Limit |
|---|---|---|
| [PSM102](https://www.google.com/maps/search/?api=1&query=36.597300%2C-6.187710) | [SeaProxy 585, 586](https://dist.altervista.org/seaproxy/cadiz/data_test.json) | Database locator; field coordinates unverified. |
| [PSM104](https://www.google.com/maps/search/?api=1&query=36.590500%2C-6.182270) | [SeaProxy 571, 572, 573, 574, 582, 583, 584](https://dist.altervista.org/seaproxy/cadiz/data_test.json) | Database locator; field coordinates unverified. |
| [PSM106](https://www.google.com/maps/search/?api=1&query=36.562000%2C-6.184890) | [SeaProxy 587](https://dist.altervista.org/seaproxy/cadiz/data_test.json) | Database locator; field coordinates unverified. |
| [PSM107](https://www.google.com/maps/search/?api=1&query=36.564500%2C-6.199460) | [SeaProxy 588](https://dist.altervista.org/seaproxy/cadiz/data_test.json) | Duplicate position in database, separate on original plan. |
| [PSM108](https://www.google.com/maps/search/?api=1&query=36.561300%2C-6.200830) | [SeaProxy 589](https://dist.altervista.org/seaproxy/cadiz/data_test.json) | Age comparison, not a dated outlet. |
| [PSM109](https://www.google.com/maps/search/?api=1&query=36.564500%2C-6.199460) | [SeaProxy 590, 591](https://dist.altervista.org/seaproxy/cadiz/data_test.json) | Duplicate position in database, separate on original plan. |
| [PSM110](https://www.google.com/maps/search/?api=1&query=36.551700%2C-6.177380) | [SeaProxy 592, 593](https://dist.altervista.org/seaproxy/cadiz/data_test.json) | Database locator; field coordinates unverified. |
| [S1](https://www.google.com/maps/search/?api=1&query=36.568800%2C-6.205130) | [SeaProxy 553](https://dist.altervista.org/seaproxy/cadiz/data_test.json) | Database locator; field coordinates unverified. |
| [S4](https://www.google.com/maps/search/?api=1&query=36.585300%2C-6.207850) | [SeaProxy 556, 557](https://dist.altervista.org/seaproxy/cadiz/data_test.json) | Database locator; field coordinates unverified. |
| [S5](https://www.google.com/maps/search/?api=1&query=36.558100%2C-6.194960) | [SeaProxy 558](https://dist.altervista.org/seaproxy/cadiz/data_test.json) | Database locator; field coordinates unverified. |
| [Gadeira](https://www.google.com/maps/search/?api=1&query=36.499000%2C-6.266000) | [ToposText 365-063PGad](https://topostext.org/place/365-063PGad) | City reference, not a production site. |
| [Corinth](https://www.google.com/maps/search/?api=1&query=37.905400%2C22.880200) | [ToposText 379229PKor](https://topostext.org/place/379229PKor) | City reference, not the amphora building. |
| [Athens](https://www.google.com/maps/search/?api=1&query=37.971800%2C23.727930) | [ToposText 380237PAth](https://topostext.org/place/380237PAth) | City reference, not a performance site. |
| [Castillo de Doña Blanca](https://www.google.com/maps/search/?api=1&query=36.627108%2C-6.161250) | [Public monument locator, Spanish Wikipedia](https://es.wikipedia.org/wiki/Castillo_de_Do%C3%B1a_Blanca) | Site label, not a trench, borehole or the La Martela anomaly. |

1. First recover the GX-21805 log, species and life-position description, dated fraction, CALIB inputs and import history. Compare the same record fields for GX-21802, GX-21808 and the unaffected plant control GX-21843. Resolve the 107/109 collars before using any GIS interpolation.
2. Seek the Gracia–Martín 2009 source logs cited in the [precursor study](https://repositorio.iaph.es/bitstream/11532/329177/1/SiModelo%20Evol%20Valdelagrana_Alonsoetal.2014.pdf), survey datum, S1 sample bags and any archived cross-channel profiles. A geoarchaeologist should seek paired, short-lived, in-place terrestrial and marine material across the contacts, with independent age control above and below. A dated **open** route for a specified draft refutes total closure for that vessel; a local shoal does not prove it.
3. [Test the Athenian connection](gadeiran.md) independently of the sediment dates. The [Guadalquivir bar](bar.md) is a different river. The 440-year finding applies to the matched Guadalete records only.

**Replay.** Python 3, Poppler and librsvg: `python3 -B scripts/guadalete.py --check`, `python3 -B scripts/test_guadalete.py`, `python3 -B scripts/guadalete_figure.py --check`. The light run checks the pinned extract, not the live map. For full replay restore the 14 guadalete/ entries and Gades Strabo Greek XML with [the archive tool](../../scripts/source_archive.py). Add `--originals ROOT` to the first command. Includes all 20 joins, the full snapshot selection, original checksums, calibration inputs and quarter-year vs annual threshold comparison. Exploratory, not blind. Search dates, sources and access limits in the [source register](source-register-addendum.md).
