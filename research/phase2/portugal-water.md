# Water, relief and the road across the neck

**One result survives every unmasked topographic test and fails its first modern control.** The likely land link at [Santa Olaia](https://www.google.com/maps/search/?api=1&query=40.170567%2C-8.721267) runs along a road. Its modern relief is not a measurement of ancient isolation. At the other three centres the location of *any* water is also a poor guide to where a ship could go.

[Four leads and original sections](portugal.md) · [KML](../../spatial/phase2/portugal/map-handoff.kml) · [GeoJSON](../../spatial/phase2/portugal/map-handoff.geojson) · [Full numerical results](portugal-check.json) · [Original inputs](portugal-inputs.json)

![Sentinel-2 colour frames and separate measurements from Landsat](../../plates/portugal/estuaries.png)

## Observatory 1 · What is actually connected?

The [first design](portugal-design.json) was recorded after the literature and scene catalogues but before looking at image or terrain pixels. On 21 August 2025, Sentinel-2C orbit 037, class 6 at 20 m gave just **one cell out of 50,000** in the Mondego frame. No water centre there had six water cells in its 3 × 3 neighbourhood. Of the 50,000, 331 were outside usable classes 4–6. Streams, a patterned floodplain and the mapped river do not disappear because a classification fails. The minimum distances to such six-of-nine neighbourhoods at the other three settlements were 141 m (Abul), 445 m (Castro Marim), 1,827 m (Rocha Branca). The image tiles are [public Sentinel-2 L2A](https://registry.opendata.aws/sentinel-2-l2a-cogs/) natural colour at 10 m. These are separate frames from the following measurement, not a fused classification.

I added a [second design](portugal-water-test.json) before reading Landsat values. The EC JRC [Global Surface Water 1.5 occurrence product](https://global-surface-water.appspot.com/download) summarizes 1984–2024. The table gives **metres to the nearest qualifying cell centre**, not distance by boat. The first column takes any cell at 50% occurrence. Each following pair is restricted to cells connected back to the sea on a native 0.00025° grid at the named occurrence threshold. Left: four edge neighbours. Right: also permit diagonal contact. Water may have occurred decades apart. No tides, width or depth are implied.

| Reference | Any 50 | Sea 20 | Sea 50 | Sea 80 | Sea 95 |
|---|---:|---:|---:|---:|---:|
| [Santa Olaia · CNS 118](https://www.google.com/maps/search/?api=1&query=40.170567%2C-8.721267) | 1504 | 2437 / 2437 | 4112 / 2464 | 4139 / 4139 | 6890 / 6890 |
| [Abul complex · 73070](https://www.google.com/maps/search/?api=1&query=38.428629%2C-8.681759) | 146 | 132 / 132 | 146 / 146 | 249 / 249 | 494 / 494 |
| [Castro Marim castle · 70377](https://www.google.com/maps/search/?api=1&query=37.218711%2C-7.441580) | 326 | 863 / 863 | 2094 / 863 | 2094 / 882 | 2122 / 2066 |
| [Cerro da Rocha Branca · 74018](https://www.google.com/maps/search/?api=1&query=37.185899%2C-8.457616) | 651 | 2488 / 638 | 2488 / 1633 | 4987 / 4987 | 5021 / 5021 |
| [P2 · Tapada do Corte](https://www.google.com/maps/search/?api=1&query=37.170833%2C-8.486389) | 115 | 115 / 115 | 115 / 115 | 1934 / 1934 | 1968 / 1968 |
| [P5 · Boina tributary](https://www.google.com/maps/search/?api=1&query=37.171389%2C-8.531944) | 269 | 163 / 163 | 370 / 370 | 1327 / 1327 | 2310 / 2310 |
| [P6 · Tapadinha](https://www.google.com/maps/search/?api=1&query=37.161667%2C-8.504167) | 41 | 41 / 41 | 41 / 41 | 63 / 63 | 91 / 91 |
| [Salgados · 1755 process control](https://www.google.com/maps/search/?api=1&query=37.094466%2C-8.332660) | 11 | 427 / 427 | 431 / 431 | 445 / 445 | 453 / 453 |
| [Monte Molião · 74224](https://www.google.com/maps/search/?api=1&query=37.115999%2C-8.673802) | 346 | 1368 / 1368 | 1388 / 1388 | 1408 / 1408 | 1435 / 1435 |

The distinction is largest where the image shows saltworks and narrow channels. At Castro Marim a corner connection more than halves the 50% result. At Abul both methods reach the same cell at each threshold. A near-zero offset at Salgados is to **lagoon** water, not the ocean. The same test does not see a broad connection even at this known event site; present disconnection cannot exclude an old marine incursion. The Monte Molião result shows the cost of unresolved narrow reaches, embankments and modern port infrastructure. A connected cell only indicates a continuous path in a thresholded aggregate. A channel can be narrower than a pixel; sediment colour, reeds and seasonal or artificial water confound both sensors.

The sea seeds returned 98–99% occurrence. No pixel in these four regional clips was coded 255. This is product coverage, not an observation of each tide. A map edge can truncate a meander or outside route. The analysis uses the same fixed windows across all levels. Where the river crosses an edge, no external path is assumed. The controls use [the Salgados seed](https://www.google.com/maps/search/?api=1&query=37.060000%2C-8.332660) and [the Lagos seed](https://www.google.com/maps/search/?api=1&query=37.060000%2C-8.673802). Distance is in ETRS89 / Portugal TM06, with the closest centres projected before final ranking. Independent breadth-first traversal reproduced every cell of both 50% Guadiana masks. Data credit: European Commission, JRC, [Pekel, Cottam, Gorelick and Belward (2016)](https://doi.org/10.1038/nature20584).

## Observatory 2 · An island, or the modern road?

[Direção-Geral do Território](https://www.dgterritorio.gov.pt/atividades/cartografia/cartografia-topografica/modelos-digitais), mainland 10 m terrain grid, 2024–25 LiDAR programme, EPSG:3763, Cascais height datum. [Reuse conditions](https://www.dgterritorio.gov.pt/dados-abertos). The seven 5 × 4 km grid clips are centred separately in TM06; the optical clips are centred in UTM 29N. They are **not pixel-registered** to each other. No cross-grid pixel subtraction. National source: a single 3,545,398,706-byte archive. The extraction verifies its decompressed size and CRC, then returns 46 compressed source tiles; seven local rasters suffice for the ordinary replay.

For each pin, start on the highest ground within 50, 100 or 150 m. Traverse adjacent cells, selecting the path whose **lowest point is as high as possible**, out to each distance of 750, 1,250 and 1,750 m. Repeat with four and eight neighbours. Missing cells cannot form links. This measures continuous relief beyond a local high, not flood extent. The 100 m, 1,250 m, four-neighbour setting gives 4.91 m at Santa Olaia, 4.63 m at Abul, 7.28 m at Castro Marim and 8.28 m at Rocha Branca. Ranges across settings: 4.91–4.91, 4.63–8.55, 3.97–13.00 and 8.28–8.33 m respectively. Changing radius can select a different rise entirely, especially at Abul. The hill at Monte Molião stays connected at 23.64–30.09 m. These are model outputs to two decimals, not centimetric accuracies.

At Santa Olaia a second test required reaching a specific easting instead of any direction. All 36 results had the same [limiting cell](https://www.google.com/maps/search/?api=1&query=40.171355%2C-8.718983). Its centre is 5.7 m from [EM 601](https://www.openstreetmap.org/way/144134907), 38 m from the A14/IP3 line and 67 m from EN 111. Source: © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright). Distances are to mapped centrelines; one 10 m cell is already wider than the first offset.

**Post-hoc control.** Exclude primary, motorway and tertiary roads and their links within 400 m of the reference. At 1,250 m east and a 100 m start radius, the four/eight-neighbour results are 2.06/3.04 m for a 10 m buffer, 2.06/2.51 m for 20, 30 and 40 m, and 1.71/1.71 m for 50 m. The [alternative controlling cell](https://www.google.com/maps/search/?api=1&query=40.170817%2C-8.718509) is about 72 m from the first. Exclusion removes real terrain too and can itself break a path. This shows **dependence on the corridor**, not that a road raised a former waterway by 2.85 m. The source does not resolve a two-metre ditch. Use pre-road sections rather than lowering the modern grid by a guessed tide.

## Observatory 3 · Does a negative height have a survey behind it?

The [EMODnet mean grid](https://doi.org/10.12770/cf51df64-56f9-4a99-b1aa-36b8d7b743a1) contains land as well as sea. The 1/16 arc-minute product is too coarse for a river sill; its marine LAT values cannot be differenced with DGT land heights. After seeing the grid, I queried the nearest below-zero cell at each reference, then one offshore control per mouth. Straight-line local approximations, not measured depths at the settlements:

| Area | Nearest negative cell | Offshore control | Source returned offshore |
|---|---|---|---|
| OLA | [203 m](https://www.google.com/maps/search/?api=1&query=40.172396%2C-8.721354) | [-23.2 m grid value](https://www.google.com/maps/search/?api=1&query=40.135937%2C-8.934896) | HI0101_1984_1 |
| ABU | [355 m](https://www.google.com/maps/search/?api=1&query=38.426563%2C-8.678646) | [-52.09 m grid value](https://www.google.com/maps/search/?api=1&query=38.450521%2C-9.000521) | HI2108_1991 |
| ROC | [282 m](https://www.google.com/maps/search/?api=1&query=37.184896%2C-8.454688) | [-27.75 m grid value](https://www.google.com/maps/search/?api=1&query=37.086979%2C-8.535937) | HI152_2003 |
| CAS | [1584 m](https://www.google.com/maps/search/?api=1&query=37.227604%2C-7.427604) | [-8.95 m grid value](https://www.google.com/maps/search/?api=1&query=37.148438%2C-7.409896) | VRSAntonio_2015 |

All four inner probes returned **zero source features**. No inference of a surveyed channel, nor of absent soundings. The [Portuguese hydrographic model catalogue](https://dados.gov.pt/api/1/datasets/modelo-batimetrico-estuario-do-sado/) separately places Abul 7,369 m outside the southeastern corner of its rectangular Sado coverage. Other catalogue queries returned unrelated basin entries or no specific products. A search miss is not a survey gap.

## Footprints and replay

| Area | Colour | Terrain | Long-run water | Regional depth |
|---|---|---|---|---|
| OLA | [Window](https://www.google.com/maps/@40.170509,-8.721181,12z) | [Window](https://www.google.com/maps/@40.170575,-8.721274,12z) | [Basin](https://www.google.com/maps/@40.155000,-8.825000,12z) | [Basin](https://www.google.com/maps/@40.150000,-8.825000,12z) |
| ABU | [Window](https://www.google.com/maps/@38.428608,-8.681721,12z) | [Window](https://www.google.com/maps/@38.428595,-8.681792,12z) | [Basin](https://www.google.com/maps/@38.460000,-8.845000,12z) | [Basin](https://www.google.com/maps/@38.475000,-8.850000,12z) |
| CAS | [Window](https://www.google.com/maps/@37.218775,-7.441668,12z) | [Window](https://www.google.com/maps/@37.218688,-7.441548,12z) | [Basin](https://www.google.com/maps/@37.200000,-7.425000,12z) | [Basin](https://www.google.com/maps/@37.200000,-7.425000,12z) |
| ROC | [Window](https://www.google.com/maps/@37.185961,-8.457627,12z) | [Window](https://www.google.com/maps/@37.185932,-8.457572,12z) | [Basin](https://www.google.com/maps/@37.150000,-8.525000,12z) | [Basin](https://www.google.com/maps/@37.150000,-8.525000,12z) |
| P5 | [Window](https://www.google.com/maps/@37.171314,-8.531850,12z) | [Window](https://www.google.com/maps/@37.171378,-8.531936,12z) | [Basin](https://www.google.com/maps/@37.150000,-8.525000,12z) | [Basin](https://www.google.com/maps/@37.150000,-8.525000,12z) |
| SAL | [Window](https://www.google.com/maps/@37.094461,-8.332700,12z) | [Window](https://www.google.com/maps/@37.094480,-8.332662,12z) | [Basin](https://www.google.com/maps/@37.150000,-8.525000,12z) | [Basin](https://www.google.com/maps/@37.150000,-8.525000,12z) |
| MOL | [Window](https://www.google.com/maps/@37.116082,-8.673792,12z) | [Window](https://www.google.com/maps/@37.116032,-8.673865,12z) | [Basin](https://www.google.com/maps/@37.150000,-8.525000,12z) | [Basin](https://www.google.com/maps/@37.150000,-8.525000,12z) |

All links are modern desk references, not ancient port fixes. Full coordinates and precision are in the map. A polygon link opens its centre. Rerun `python3 -B scripts/portugal.py --check`, `python3 -B scripts/test_portugal.py` and `python3 -B scripts/portugal_figure.py --check` with GDAL, NumPy, Poppler and librsvg available. The optional `python3 -B scripts/portugal_relief.py --check` verifies the original terrain archive on its storage host, not on this disk. All new large originals are indexed; report pages and small analytical rasters are available locally. No premises, private accounts or field operations involved.
