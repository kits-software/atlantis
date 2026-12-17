# Banasa · how far could a boat go?

**Reaching the town by river was possible under some historical conditions. A lost ancient harbour is unproven.** Flooding on a bank is not a date for a buried floor half a kilometre away. No evidence in this comparison requires marine inundation.

[Stratigraphy](banasa.md) · [Design before optical inspection](banasa-design.json) · [All counts](banasa-check.json) · [Sources](banasa-inputs.json) · [Google Earth](../../spatial/phase2/banasa/map-handoff.kml) · [GeoJSON](../../spatial/phase2/banasa/map-handoff.geojson)

## A river is only as navigable as its worst reach

[Pliny, Natural History 5.5](https://penelope.uchicago.edu/Thayer/L/Roman/Texts/Pliny_the_Elder/5%2A.html) puts a navigable Sububus by [Banasa, public town reference](https://www.google.com/maps/search/?api=1&query=34.601900%2C-6.115400). This Roman-era statement gives neither a pre-Platonic date nor a continuous depth. [Castanet et al., p. 147 n. 72](https://shs.hal.science/halshs-02068650/document#page=30) explicitly distinguish an established port at Thamusida from a possibility at Banasa. A landing without monumental installations is still possible.

[Rosenberger, pp. 105–106](https://www.hesperis-tamuda.com/Downloads/2010-2019/2019/fascicule-1/5.pdf#page=9) reads the early sixteenth-century Pacheco as allowing roughly 30-tonneau craft for 33–39 river km and smaller boats farther in winter. His estimate to Banasa by river is 115–120 km. The **76–87 km difference** concerns that vessel class and those estimates, not an impassable reach. Transshipment or shallow seasonal craft could bridge it. The [1514 Portuguese instructions, doc. 1 and notes 33–35](https://www.academia.edu/30259141/Instru%C3%A7%C3%B5es_R%C3%A9gias_de_Explora%C3%A7%C3%A3o_1514_Dois_ambientes_duas_escalas_um_fim) order a survey to Alcácer Farão. The editors read 27 September, not the November date in [this later account](https://revues.imist.ma/index.php/rivages/fr_CA/article/download/36384/18536). Rosenberger favours Banasa as endpoint; the name is not unique. An instruction to sound is not a completed voyage.

[L’Illustration, 11 January 1913](https://www.gutenberg.org/files/37428/37428-h/37428-h.htm) reports the steamer *Sebou* at [Mechra Bel Ksiri](https://www.google.com/maps/search/?api=1&query=34.573400%2C-5.956600) on 24 December 1912. It drew at most 80 cm aft. This is a winter reach test above Banasa, not a sounding or a loading certificate. [French Senate, 1914, pp. 54–55](https://www.senat.fr/comptes-rendus-seances/3eme/pdf/documents_parlementaires/1914/DP1914_001_084.pdf#page=54) describes obstacles above [Kenitra](https://www.google.com/maps/search/?api=1&query=34.271510%2C-6.644870): reliable commerce was problematic even at 40 cm loaded draft, with winter opportunities but rapid falls. Thus the two accounts need not conflict. The links show a [town](https://mapcarta.com/25439502) and [port](https://mapcarta.com/fr/31908164), not historic berths.

## Where the water was measured

[Castanet et al., pp. 124, 134](https://shs.hal.science/halshs-02068650/document#page=7): [BAN-BS, riverside](https://www.google.com/maps/search/?api=1&query=34.602992%2C-6.113055) and [BAN-QS, southern core](https://www.google.com/maps/search/?api=1&query=34.600047%2C-6.117196) are 501 m apart on the printed grid. [The secondary cardo](https://www.google.com/maps/search/?api=1&query=34.602212%2C-6.115502) is a third reference, not a workshop location. The cited 386–204 BCE range marks the estimated termination of a period of relative stability off-site. Within the town, some sterile silts between cultural deposits are interpreted as overbank sediments. No measured contact joins them to US 18. The distinction matters especially now that [the published US 18 inventory](banasa.md) is not empty.

[Arharbi, pp. 54–59](https://lejardindeshesperides.com/wp-content/uploads/SMAP-N%C2%B0-15-MAIL.pdf#page=54) describes the 2010 episode. Rain accumulating in low baths and rising groundwater offer a different mechanism from overbank flow. The observed water in later baths is not a marine incursion or a datum on the workshop. The [2011 report, paragraph 1](https://doi.org/10.4000/nda.1416) notes elevated settlement mounds and river and drainage works beginning in 1919. Modern channel geometry, embankments, irrigation, water tables and relief are not ancient ones.

![Three modern comparison scenes with observed counts and the radar limit](../../plates/banasa/flood.png)

## Modern test: check the opportunity to see

[12 × 10 km frame](https://www.google.com/maps/@34.604645,-6.110179,12z), 300,000 cells. Sentinel-2C 29SQU, orbit 137, from the [Earth Search catalogue](https://earth-search.aws.element84.com/v1/) and [public time series](https://registry.opendata.aws/sentinel-2-l2a-cogs/). Among full-tile S2C dates the least cloudy August 2025 and two least cloudy February 2026 scenes were retained. All 14 August and 18 January–February search results were saved. The latter query was filtered to February. Tile cloud fractions (0.023%, 12.880%, 1.520%) do not describe the three local discs.

| 100 m disc | 8 Aug 2025 | 14 Feb 2026 | 24 Feb 2026 |
|---|---:|---:|---:|
| Public town | 0/80 | 0/28 | 0/80 |
| Secondary cardo | 0/80 | 0/18 | 0/80 |
| Riverbank | 0/78 | no usable cells | 4/78 |
| Southern core | 0/77 | 0/77 | 0/77 |
| [River control](https://www.google.com/maps/search/?api=1&query=34.607656%2C-6.118722) | 25/81 | 11/35 | 49/81 |

Numerator: scene class 6. Denominator: only classes 4–6. Four, five and six denote vegetation, non-vegetated surface and water. On 14 February all 78 riverbank cells were cloud/cirrus classes 8–10. The central town pixel was also masked. The southern reference pixel remained in class 4. The dry-only control was selected after specifying the need for a river control: most class-6 neighbours in a 3 × 3 window within 1.5 km, then nearest to town. All nine were water. This is a positive control for a substantial river, not an unbiased test of every small water body.

The frame had 585, 1,945 and 3,588 water cells. Restricting to the **same usable cells** changed the comparison to 341 → 1,945 out of 217,407 on 14 February and 585 → 3,588 out of 299,953 on 24 February. This is not a flood-area curve. At 500 m on 24 February, 93/1,964 cells were water around the bank versus 0/1,963 around the southern core. The 1–3 km background ring went from 406 to 1,844 in 62,841 common cells. Overlapping discs, river widths, turbid water and fields make simple statistical independence untenable.

A second reading of the same pixels averaged the four 10 m green values inside each 20 m cell, then computed (green − SWIR1)/(green + SWIR1). At cutoffs −0.1, 0 and +0.2 the last bank disc gives 12, 11 and 9 positives versus four by class, all four also positive at zero. In the 500 m southern disc the corresponding totals are 2, 0 and 0. [Earth Search processing notes](https://github.com/Element84/earth-search/blob/main/docs/collections/sentinel-2-l2a.md): the retained items flag the reflectance offset as already applied. We did not subtract it again. The common scale cancels. No green or SWIR cell was zero. This index can also respond to wet soil and mixed edges; it is **not independent corroboration**.

## Independent sensor, incomplete footprint

Post-design check: [Kzadri et al., SAR Morocco Flood Dataset, Zone 4](https://doi.org/10.5281/zenodo.22964153), CC BY 4.0. Contains modified Copernicus Sentinel data 2024–2026, processed by Kzadri M., Begdouri A., El Fazazy K., Qjidaa H., Ouazzani Jamil M., Tairi H., and Riffi J. I retrieved the full-zone binary mask, metadata and notes by byte ranges and verified member sizes and ZIP CRCs. The whole archive was not downloaded. The notes describe a six-scene Sentinel-1 composite on 2–4 February. All 887 metadata rows instead give 31 January–8 February. Retain the broader interval; neither is a timestamp for a flood at Banasa.

I used the full mask rather than the preferentially selected patches. Its northern limit is **34.600679° N**, about 70 m north of BAN-QS. Nearest-neighbour reprojection to the same grid covers 136,767 cells, with 2,447 positive, and leaves 163,233 outside. Within 100 m of the southern core 71 cells are covered, six outside, none positive. **No cells** in the town, bank or river-control discs of that size are covered. Median compositing, vegetation, ploughed fields, ground clutter, small-component filtering and changing water all matter. There is no common local river positive control for radar here. The result is a bounded non-detection; a short flood is still possible.

## Reproduce

Run `python3 -B scripts/banasa.py --check`, `python3 -B scripts/test_banasa.py` and `python3 -B scripts/banasa_figure.py --check` with GDAL, NumPy, Poppler and librsvg available. EPSG:26191 points are displayed in WGS84. The optical grid uses EPSG:32629, sample centres at 20 m. Native crops use bounds in the design. Local green means use GDAL average with floating-point working and output types. The display is a nearest-neighbour half-size sample of each native colour image. With the larger originals restored under a separate root (banasa/ and motya/thap.pdf), add `--restored ROOT` to the first command for file, mean and RGB checks. These are desk references only. No site access, sampling or collection authorized.
