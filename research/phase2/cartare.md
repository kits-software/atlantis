# La Algaida: what was on the island, and what happened to it?

**Retain La Algaida as part of the western historical setting. Do not identify it as a drowned capital.** A sandy barrier, a maritime sanctuary and evidence of flooding are all real leads. No dated contact joins the end of an occupied town to the reported damage. The surviving name is less precise than the map built from it.

[Journal](../expedition-journal.md) · [Sources](cartare-inputs.json) · [Geometry](cartare-map.json) · [Shell dates](cartare-dates.json) · [Wave traces](cartare-wave.json) · [Claims](cartare-ledger.json) · [Audit](cartare-audit.json)

![Modern relief, four boreholes, original comparison area and alternative calibrated shell intervals](../../plates/cartare/landscape.png)

## First, fix the area under comparison

The [original window](../atlantis-aoi-report.md) approximated 10 by 2.5 km, aligned with the geographic axes. The modern high ground trends northeast. Using the published geographic numbers as WGS84 places **A2 about 159 m east and A3 about 932 m east** of the box. A4 is only about 57 m inside the western edge. No datum was specified there; A4’s longitude lacks a sign, so west is inferred from the text and figure. The larger box is a comparison envelope, not a recovered outline.

| Published reference | Relation to old box | What it can date |
|---|---|---|
| [A1](https://www.google.com/maps?q=36.86190278,-6.31068611) | Inside | Three shell samples. Most recent printed interval 1804–1501 cal BP. |
| [A2](https://www.google.com/maps?q=36.87416667,-6.29111111) | Outside | Five shell samples. Shallowest printed interval 3249–2706 cal BP. |
| [A3](https://www.google.com/maps?q=36.88259444,-6.28244167) | Outside | Geotechnical profile. No direct age in Table 1. |
| [A4](https://www.google.com/maps?q=36.83084722,-6.32015556) | Inside under assumed datum | Geotechnical section near the later southern connection. No direct age in that table. |
| [T5](https://www.google.com/maps?q=36.8555,-6.30683333) | Near the centre | Model reference only, corrected latitude discussed below. |

[Original window](https://www.google.com/maps?q=36.8555,-6.30685) · [Expanded window](https://www.google.com/maps?q=36.8555,-6.3015) · [GeoJSON](../../spatial/phase2/cartare/map-handoff.geojson) · [KML](../../spatial/phase2/cartare/map-handoff.kml). Only public geological and model controls, not findspots. The terrain is [IGN MDT05](https://datos.gob.es/es/catalogo/e0dat0002-wcs-de-modelos-digitales-del-terreno-de-espana1), CC BY 4.0 scne.es, first-coverage LiDAR, whole metres at 5 m spacing, averaged to 20 m for display. It cannot resolve the ancient ground surface.

## A barrier is not a destruction surface

[Rodríguez-Ramírez, Pérez-Asensio and Villarías-Robles, 2023](https://doi.org/10.1016/j.geomorph.2023.108711), [public preprint, lines 226–238, 609–656, 676–692, 791–803 and Figs. 2–6](https://digital.csic.es/bitstream/10261/309929/1/Geomorphological.pdf), describe an early barrier by about 3600 cal BP (roughly 1650 BCE), later growth and a sand connection to the mainland developing in Roman times. A4 records a marine sand–estuarine clay–sand transition. It does not directly date the eastern outlet closing. The text itself uses Strabo and Mela to support a two-outlet reconstruction: that part is not independent confirmation of the literary geography.

The [2024 Cartare proposal, Figs. 7–9](https://doi.org/10.3389/fmars.2024.1379920) associates a cut with a wave around 1150 BCE. Barrier growth and later breaching are different events. The [2011 field study, pp. 206–209](https://www.ancientportsantiques.com/wp-content/uploads/Documents/ETUDESarchivees/Tsunamis/TsunamisTartessos-Rodriguez2011.pdf#page=8) records reworked material and instead interprets a pre-existing connection as breached around 218–209 BCE. A [2025 reconstruction, §2.2](https://doi.org/10.5821/ace.19.57.13348) depicts separation during 600–300 BCE under its sea-level assumptions. These need not describe the same episode. None directly dates a city’s destruction.

**Vertical check.** The 2023 Table 1 column is depth; the facies text uses elevations relative to Gulf of Cádiz mean sea level. In [Fig. 3](https://digital.csic.es/bitstream/10261/309929/1/Geomorphological.pdf#page=46) both logs start around +6 m. Reading the three A1 depths below that plotted top gives approximately 0, −6 and −15.5 m, and the five A2 depths give +3, −7.5, −12.5, −15 and −17 m. Those positions broadly match the drawing. This is a plausible reading, not a surveyed collar conversion. Today’s 105 m windows have median heights 4 and 3 m respectively. Do not mix the plotted heights, modelled water level and modern terrain into one inundation estimate.

## One shell, multiple appearances

The [2016 accepted manuscript, Table 1](https://diposit.ub.edu/server/api/core/bitstreams/41bf1c20-c4a9-4304-ba34-ac328555996b/content#page=51) explicitly names Marine13 in its caption on PDF p. 41. All six Q records in the [2023 preprint, Table 1](https://digital.csic.es/bitstream/10261/309929/1/Geomorphological.pdf#page=50) match earlier lab IDs, depths, radiocarbon ages and errors. Every calendar endpoint agrees within a year after allowing for no year zero. The same legacy Q1 shell **B-88022, 2487 ± 70 BP**, is not an independent replication or a date on the flood in the excavation.

**A reproducibility issue.** The 2023 methods cite Heaton et al. 2020, CALIB 8.2 and offsets of −108 ± 31 and, for an exceptional interval, +100 ± 100. We tested the two offsets with each curve, deliberately choosing the closer of the two per row. For each row the metric is the larger absolute discrepancy between the two outer endpoints of the 95.45% highest-density set and the printed envelope. This is a fitted diagnostic, not a reconstruction of actual inputs or validation of interval choice.

| Curve | Median discrepancy, years | Both endpoints within 3 years | Within 10 years |
|---|---:|---:|---:|
| Marine04 | 2.88 | 8/14 | 13/14 |
| Marine13 | 1.75 | 12/14 | 13/14 |
| Marine20 | 180 | 0/14 | 0/14 |

The [exploratory sensitivity check](cartare-robustness.json) asks which curves meet the tolerance on all but two rows. At three years Marine13 alone fits; at ten years Marine04 also fits. Removing the six legacy rows gives the same change. The two-miss allowance and tolerances were chosen after seeing the results, not independently calibrated.

For the **eight newer borehole rows alone**, Marine13 puts six within three years, seven within ten. The closer value for A1 at −12 m and all five A2 rows uses the exceptional offset, although most raw ages are outside the stated 4400–4000 radiocarbon-year interval. The older curves resemble each other. These checks cannot identify an exact curve, software choice or editorial history. The calculation concerns the accessible manuscript. Check the original calibration files and published version before attributing an error.

For an independent sensitivity test we use [Soares & Valério 2025, Table 1](https://recyt.fecyt.es/index.php/CUGEO/article/download/117029/85880#page=6) for the Andalusian coast. [Marine20 requires re-evaluating the correction](https://www.cambridge.org/core/journals/radiocarbon/article/response-to-community-questions-on-the-marine20-radiocarbon-age-calibration-curve-marine-reservoir-ages-and-the-calibration-of-14c-samples-from-the-oceans/941A1F4B2C43208088CF266915A8AF16). The three regional scenarios for Q1 give **3.53%, 9.88% and 0.12%** of shell calendar mass in the sixth century BCE (600–501 BCE), respectively. These are sample-level conditional calculations, not probabilities of an event. No island-specific prior or averaging of offsets. Articulated valves reduce some transport concerns for the new boreholes; they do not establish the history of the older beach sample.

## Could a wave have reached this place?

[Abril et al. 2013, Table 1 and Fig. 2](https://www.ancientportsantiques.com/wp-content/uploads/Documents/ETUDESarchivees/Tsunamis/TsunamisTartessos-Abril2013.pdf#page=2) print **37°51.33′ N** for T5. Both map panels show a point near **36°51.33′ N**, the latter also reproducing the project centre. The same one-degree shift fits T3, T4 and T6. T8 (Coria) needs no change. We preserved both readings and checked manually picked dot centres against both plot frames. A printed locator is not a verified solver cell. The 30″ grid represents roughly 740 by 925 m here.

The inner-gulf summary alone is misleading for this position. The authors allow **moderate to severe local damage** at T3 and T5 in an intermediate scenario, without inferring a regional collapse. Their [Fig. 4, lower panel](https://www.ancientportsantiques.com/wp-content/uploads/Documents/ETUDESarchivees/Tsunamis/TsunamisTartessos-Abril2013.pdf#page=6) gives T5 peaks about 0.15 m at 2200 BP and 0.90 m at 4000 BP relative to the axis zero, or about 0.13 and 0.87 m above the curves’ initial lines. These are two different hypothetical bathymetries subjected to a 1755-like source. Neither is a dated sixth-century run, an estimate of sediment transport at the shrine or a measured flood depth. No linear interpolation is justified.

## What the excavators found

[Giles Pacheco, §4, pp. 13–15](https://rodin.uca.es/bitstream/handle/10498/24827/Rampas%202020%29%2022%2C%2011-41.pdf#page=4) recalls six horizons, clay and silt from intermittent river flooding, and wall damage he interpreted as low-energy flooding. This is participant testimony, not a contemporaneous section log. He reports that some observations of flooding and abandonment were omitted in later summaries. The five-level synthesis in [Vargas Girón, pp. 236–238, 254–255](https://doi.org/10.12795/SPAL.2020.I29.25) includes a three-room ancillary structure, plausibly for shrine staff. The two accounts should not be aligned by layer number alone.

[Martín Ruiz, pp. 118, 122–128](https://www.uhu.es/publicaciones/ojs/index.php/onoba/es/article/download/7670/6638/25366) discusses early scarabs, fibula and bronze. Their dates cannot fix the first use of the complex. The [bronze study, p. 25](https://doi.org/10.3989/aespa.085.012.002) reports uncertainty over the precise context. A newly reported [November 2026 reassessment, abstract 219, p. 161](https://www.um.edu.mt/media/um/docs/events/xippc2026/XIPPCCongressprogrammeandabstractsbook_FINAL_reduced.pdf#page=162) describes recent fieldwork, a possibly larger sacred area and use from the early sixth to the early first century BCE. The abstract does not publish a phase register or a dated marine destruction layer. A longer-lived shrine is not proof of an urban capital, nor does it exclude earlier damage.

## Did the text name the island?

Check [Avienius, 2024 Latin appendix, pp. 5–7](https://public-pages-files-2025.frontiersin.org/articles/1379920/file/presentation_1.pdf/1379920_supplementary-materials_presentations_1_pdf/1#page=6) against the [1488 printing](https://archive.org/download/hiccodexauieniic00avie/page/n105.jpg) and [Holder’s edition, pp. 153–156](https://upload.wikimedia.org/wikipedia/commons/3/3d/Carmina%3B_%28IA_carmina00avie%29.pdf#page=223). Verse 255 names Cartare. The intervening passage equates Gadir with earlier Tartessus. Verses 283–290 call the enclosed land simply an island. Three eastern openings and a twice-double mouth are not an explicit itinerary of branching channels rejoining. At 266 the early printing has *ab uni*; readings *ab Ana* and *ab amni* do not secure a common one-day departure point. The proposed identity in the 2024 map is an interpretation.

The older [Stesichorus verse preserved in Strabo 3.2.11](https://penelope.uchicago.edu/Thayer/E/Roman/Texts/Strabo/3B%2A.html#2.11) juxtaposes the Tartessos river and Erytheia. The two mouths and same-named city belong to the surrounding discussion, not that early quotation. The excerpt cannot independently identify this settlement or its loss.

## Next discriminating test

Prioritize the 1977–78 excavation drawings and journals reportedly held in Cádiz, the 2026 field report and the original A4 collar, local borehole and date records. Register ground levels, section identifiers, sampling positions and evidence of an occupied surface **before** testing alignment. A marine mechanism needs a dated in-situ termination with transport and sediment evidence inconsistent with ordinary river floods. A pre-Platonic witness to the *same* event would still be needed. No absence is inferred from the missing records.

12 December 2026 · Public desk work only; no field access. The [source register](cartare-inputs.json) pins inputs stored under `sources/cache/open-data/cartare/`. Run [dates](../../scripts/cartare_dates.py) and [map](../../scripts/cartare_map.py) with NumPy, GDAL, PROJ and Poppler. Calendar calculations use a flat calendar-age prior and quadrature errors, retaining disconnected intervals. The 0.25/0.5-year integrations agree within 0.000001 on window masses. [Trace extraction](../../scripts/cartare_wave.py) requires pypdf. Use the reporting utility on [the GIS inputs](cartare-controls.geojson) with title “La Algaida borehole comparison · modern references only”, public disclosure and output `spatial/phase2/cartare/`. Run [plate](../../scripts/cartare_plate.py) with librsvg. Original [analytical render record](../../plates/cartare/render.json). No archaeological locations inferred from the relief.
