# Hinojos historical-imagery persistence test

## Outcome

**12 December 2026 correction.** This July review addressed the nominal
point. [New comparison](hinojos-relief.md) tests the original tolerances
and a later position from the same author. A recurring patch and terrain
high coincide at the later WGS84 reading. The specific architectural
interpretation remains unsupported. Earlier references to WGS84 denote
an assumption. Neither author statement names a datum.

The original Wickboldt–Kühne image-city remains rejected. An official,
independent historical-orthophoto series now sharpens the reason:

- persistent marsh, channel, dune, and vegetation boundaries are visible;
- the nominal 2004 “rectangular structure” coordinate does not resolve into
  a stable rectilinear foundation through time;
- the approximate location of the second “quadratic structure” is a
  hydrologically variable, vegetated lobe rather than a persistent square; and
- no dated frame in the tested series reproduces an engineered concentric
  capital centred on either claimed structure.

This is a negative result for the **visible ancient-city interpretation**. It
does not test whether unrelated prehistoric occupation survives below the
surface elsewhere in El Abalario or Doñana.

## Claim under test

Kühne's 2004 Project Gallery note described:

- a `230 × 140 m` rectangular feature centred at
  `36°57′25″N, 6°22′58″W`, or nominally `36.956944, -6.382778`, with ±6″ latitude and ±8″ longitude; and
- a `280 × 240 m` “quadratic” feature whose centre was said to be 500 m
  southwest of the first.

The second centre was not published as a coordinate. A 500 m geodesic at a
225-degree bearing from the first gives the analyst locator
`36.953765, -6.386757`. It is only a reproducibility aid, not a recovered
source coordinate or archaeological point.

The wider negative-control AOI remains the public 2008 Hinojos bounding box
`[-6.394444, 36.940278, -6.362500, 36.961111]`.

## Independent imagery source

Spain's Instituto Geográfico Nacional publishes the
[PNOA historical-orthophoto service](https://pnoa.ign.es/pnoa-imagen/fotogramas-y-ortofotos-historicas)
and its public
[WMS GetCapabilities document](https://www.ign.es/wms/pnoa-historico?Request=GetCapabilities&Service=WMS).
At retrieval on 2026-07-24, the service reported:

- title: `Ortofotos históricas de España y PNOA anual`;
- WMS version `1.3.0`, update sequence `2619`;
- access constraint `CC BY 4.0 scne.es`;
- maximum map size `4096 × 4096`; and
- support for the historical American, Interministerial, National, SIGPAC,
  and annual PNOA layers.

The WMS is independent of the Hinojos claim family. The 1956–57 underlying
flight also predates the 2003–04 candidate selection.

## Reproducible requests

Every detailed comparison used:

| Parameter | Value |
|---|---|
| endpoint | `https://www.ign.es/wms/pnoa-historico` |
| service/version/request | `WMS` / `1.3.0` / `GetMap` |
| CRS | `CRS:84` |
| bounding box | `-6.395,36.947,-6.370,36.963` |
| output | `4096 × 3277`, `image/png`, opaque |

The service's `GetFeatureInfo` response at the published rectangle centre
identified these actual source dates and nominal resolutions:

| WMS layer | Source date at the point | Nominal resolution | Response SHA-256 |
|---|---:|---:|---|
| `AMS_1956-1957` | 1956–57 | 1.00 m | `b8b3caf0023717ca95995f9e2b20b7c92ccc10eb0f95bc979f0fbad5907a3308` |
| `Nacional_1981-1986` | 30 November 1981 | not returned | `e083a7e584a7c7d9286f2b59c3e9814a8af8c83125226a30cfee5dabfd6b7f82` |
| `SIGPAC` | 2002 | 0.50 m | `10331acc99951080bc36e7e8c5adbb0568a4a71fdd524d7f43a4510c59edd5ed` |
| `PNOA2004` | 2004 | 0.50 m | `41304c30e5490a40afcc88739e7883bbf7e9c043509175926366b84d4dde8914` |
| `PNOA2010` | 2010 | 0.50 m | `168063ce9f7ef4fa722cf1dcf43f4425217dd8c0a63eaefce8719a6604376e24` |
| `PNOA2022` | 2022 | 0.22 m | `6cc8307e392352a7bc252a74d0b41f070742fd7454d52ecf136e1ff8d5fc71cc` |

The hashes identify the exact WMS PNG responses inspected; the temporary
images were not added to the repository. The capabilities response SHA-256
was `1a0fede7e1d1bfd2746656b7b2e731df6376e5c42f55d8f7c70cf3b1b5e9c8e8`.

`PNOA2024` advertised a broad layer extent but returned a blank image at this
AOI. It is excluded rather than treated as evidence of absence.

## Observations

### Published rectangular centre

The coordinate lies at a vegetation and wetness boundary beside irregular
lobate basins. The tonal boundary and nearby water/vegetation expression vary
substantially among 1956–57, 1981, 2002, 2004, 2010, and 2022. The scene
contains persistent landscape structure, but not a stable `230 × 140 m`
rectilinear foundation at the published centre.

No inspected frame shows construction edges, corners, wall shadows, a
rectangular platform, or a concentric system centred on the point. This is
consistent with the Hinojos ground result that no matching ancient surface
archaeology was found and that old deposits are too deep to generate the
visible marks.

### Approximate quadratic centre

The analyst-derived 500 m southwest locator falls within another
vegetated/wetland lobe. Its outline, internal moisture, and vegetation change
markedly across the series; the area is especially dark/wet in 2010 and dry,
fragmented, and crossed by later tracks in 2022.

The tested frames do not preserve a `280 × 240 m` quadrilateral at this
locator. Because the source did not publish an exact second coordinate, this
result is supportive rather than a metre-precise falsification.

### Wider AOI

Large palaeochannel, marsh-edge, and dune/interdune outlines recur across the
series. Their persistence explains why low-resolution imagery can generate
apparently deliberate geometry. Their changing wetness, vegetation, margins,
tracks, and drainage expression agree with the independent IGME
geomorphology and the 1998 historical drainage study.

The time series therefore supports a formation-process reading:

`persistent landform skeleton + variable hydrology/vegetation + later tracks
and management = unstable apparent geometry`

It does not support:

`stable engineered capital + two fixed monumental buildings`

## Evidence decision

| Proposition | Grade | Decision |
|---|---:|---|
| Official dated imagery exists at the claimed coordinate | E3 | established |
| Surface marks are persistent landforms with changing hydrologic/vegetation expression | E2 | supported across independent dated frames |
| The two claimed structures are stable ancient foundations | E0 | not reproduced |
| The visible AOI is an ancient ring-capital | E0 | rejected |
| A different buried primary prehistoric context exists in El Abalario | open | not tested by surface imagery |
| Atlantis is identified | E0 | no |

The imagery AOI should reopen only if the original georeferenced IRS frame,
control points, processing history, and raw geophysical grids produce a
repeatable cross-modal structure that is then tied to stratified,
independently dated archaeology.

## Limitations

- The WMS products are orthorectified derivatives, not the original IRS frame.
- Dates, seasons, sensors, resampling, and radiometry differ, so tone alone is
  not a land-cover classification.
- Visual absence cannot rule out deeply buried archaeology.
- The derived second centre assumes that “southwest” means a 225-degree
  bearing; the source gives no exact point.
- No new geophysics, coring, collection, excavation, or field observation was
  performed.
- A signed Google Earth session was not authorized and was not used. This
  comparison relies only on the public IGN service.

**Goal status:** active.

**Atlantis found:** no.

**Fieldwork authorized:** no.
