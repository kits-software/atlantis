# Spartel/Majuan public-data refresh

> **2026-08-23 changed state:** PANGAEA SO175 raw EM120 and processed 40 m
> bytes do cross the separately frozen published-high envelope. The earlier
> coverage-negative reading below is superseded. The
> [independent summit audit](spartel-so175-independent-summit-audit.md) and
> [vertical/morphology sensitivity](spartel-so175-vertical-sensitivity.md)
> show zero raw `-55 m` cells, a `-60 m` singleton that fails all declared
> shape controls, and a limited `-65 m` patch. Absolute datum, astronomical
> tide, and uncertainty remain unresolved; this is not archaeology.

> **2026-08-13 identity correction:** the live official source-lineage audit
> does not corroborate the previously described SeaDataNet target subset.
> Current CDI `3342709` is a survey-wide `S200801600` record whose official
> footprint does not intersect the AOI; the old `540-S200801600-3` route now
> returns `404`. Treat its historical 13,202-point description as unresolved
> metadata, not as a current AOI dataset. See the
> [high-resolution source-lineage audit](spartel-high-resolution-source-lineage-audit.md).

## Decision

The refreshed public-data record further disfavors a habitable Spartel island
at the literal Atlantis date, but it does not resolve the exact summit.
EMODnet, GMRT, and GEBCO all yield no emergent cell at relative sea levels of
`-55`, `-60`, or `-65 m`. Those grids are coarse and may share survey ancestry,
so they cannot overrule the published 5 m TV-GIB surface reporting an
approximately `-52 m` summit.

If that published summit is correct, the `-55 m` case could expose only a very
small cap, not a demonstrated habitable island. No archaeological evidence was
found.

## Spatial handoff

- **Feature role:** public research AOI and literal-date falsification control.
- **Center:** `35.916667, -5.966667`.
- **Working radius:** 5 km.
- [Open in Google Maps](https://www.google.com/maps/@35.916667,-5.966667,13z).
- **Public geometry:** `aoi-spartel` in
  [atlantis-aoi-features.geojson](../../spatial/atlantis-aoi-features.geojson).
- **Precision:** research AOI around the published bank, not an archaeological
  site boundary.

The mapped AOI is desk evidence. It does not authorize diving, sampling,
survey, collection, or disturbance.

## Locally analyzed public data

| Source | Coverage and rights | Result |
|---|---|---|
| [GMRT GridServer v4.5.0](https://www.gmrt.org/services/GridServer?north=35.97&west=-6.04&east=-5.90&south=35.86&layer=topo-mask&format=geotiff&mresolution=100) | Public GeoTIFF, CC BY 4.0; 257 x 248 cells over `[-6.04,35.86,-5.90,35.97]`; service reports 61.15 m/node; vertical datum not stated; SHA-256 `33d4252d1d060c91fdc6df19115218c60735f8e7cb9ae83c87575ebe3e52cd0d` | Shallowest cell `-71.462 m`; zero emergence at `-55/-60/-65 m` |
| [GMRT source attribution](https://www.gmrt.org/services/GridServer/attribution/cruises?minlongitude=-5.973&maxlongitude=-5.953&minlatitude=35.894&maxlatitude=35.914&format=geotiff&mresolution=100) | Public metadata; SHA-256 `4c2f84b280e2c4ac86d8faea425e668c1b32e2ba9feef6207dd3ca08f34daa9f` | Attributes the summit cell to EW0107, a 2001 broad Hydrosweep transit; independence from regional composites is limited |
| [GEBCO 2026](https://www.gebco.net/data-products-gridded-bathymetry-data/gebco2026-grid) | 15 arc-second public grid; intended mean-sea-level vertical reference; subset SHA-256 `ccbc1e71a8852b4d1fc58ecdf0ee88136016478907a4fb23439e420dcc647c8f` | Shallowest subset cell `-80 m`; zero cells at `-55` through `-75 m`; roughly 375 x 463 m cells are too coarse for the summit |
| [SHOM survey archive S200801600](https://services.data.shom.fr/INSPIRE/telechargement/prepackageGroup/LEVES_BATHY_APRES_2005_PACK_DL/prepackage/S200801600/file/S200801600.7z) | Open Licence v2.0; 16,321,577 bytes; SHA-256 `b9b1aacf268e3add335c7af50b2425b9b6a6ca8914fde824fb81f0e1610390`; 1,398,471 LAT-referenced XYZ soundings | Zero soundings fall in the target AOI; the package does not contain the separate SeaDataNet target subset |

The earlier [EMODnet sensitivity result](spartel-sensitivity.json) found a
shallowest cell of `-71.817 m` at about 115 m nominal spacing and likewise no
emergence at `-55/-60/-65 m`.

## Catalogue-only target data

- [EW0107/MGDS](https://www.marine-geo.org/tools/datasets/5679) is a raw
  Hydrosweep transit-line record under CC BY-NC-SA 3.0. Its target-crossing
  line is a useful weaker cross-check, but download requires accepting terms
  and submitting a purpose form; no form was submitted.
- [SeaDataNet `540-S200801600-3`](https://cdi-bathymetry.seadatanet.org/report/edmo/540/540-S200801600-3)
  historically listed 13,202 EM120/EM1002S soundings from 6 January 2008 over
  `[-6.404290,35.883770,-5.896940,35.933449]`. Its current identity and
  geometry are unresolved. The current survey-wide
  [CDI `3342709`](https://cdi.seadatanet.org/report/3342709) footprint misses
  the AOI, so neither count nor bbox can be used as current target coverage.
- [TV-GIB](https://doi.org/10.17600/3020070) records EM300 bathymetry and
  backscatter plus chirp and magnetics. The raw multibeam remains restricted;
  no access request was made. The published 5 m derivative is Gutscher 2005,
  [DOI `10.1130/G21597.1`](https://doi.org/10.1130/G21597.1).

## Negative coverage controls

Several promising public products do not cover the summit:

- [SO175 40 m grid](https://doi.org/10.1594/PANGAEA.905700) ends immediately
  west of it;
- [Ras Spartel 15 m DTM](https://doi.org/10.17882/109440) and
  [Sparker profiles](https://doi.org/10.17882/109442) lie south and west;
- [Tang and Krastel 2026](https://doi.org/10.1594/PANGAEA.994084) excludes the
  latitude; and
- [MSM125 raw EM122](https://doi.org/10.1594/PANGAEA.968535) ends roughly
  27 km west.

These are coverage negatives, not seabed or archaeological absence.

## Next discriminator

Treat current SeaDataNet CDI `3342709` as a documented AOI non-match and
historical `540-S200801600-3` as an unresolved identifier. Obtain the TV-GIB
5 m grid or raw EM300 data and a genuinely independent target-AOI sounding
family through lawful access routes.
Register both to one horizontal and vertical datum, publish source-coverage
masks, and compute connected-component area at `-55`, `-60`, and `-65 m`.

Even a verified palaeoisland would pass only a palaeogeographic gate. It would
still require primary occupation archaeology and independent transmission
evidence.

**Goal status:** active.  
**Atlantis found:** no.  
**Fieldwork or access request authorized:** no.
