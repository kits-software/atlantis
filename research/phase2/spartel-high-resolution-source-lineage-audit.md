# Spartel/Majuán high-resolution source-lineage audit

> **Later correction:** the [2026-08-23 public-access refresh](lawful-public-access-refresh-2026-08-23.md)
> located an official anonymous NOAA EW0107 raw file that measures a southern
> AOI transect. The non-observation below remains valid only for the exact
> IEO, SeaDataNet, SHOM, Ifremer/TV-GIB, and SEANOE routes reviewed on
> 2026-08-13; it is not the current all-route access conclusion.

## Judgment

No current anonymous source found in this audit supplies analyzable
high-resolution measurements for the five-kilometre Spartel/Majuán AOI.
That is a **supported, route-bounded non-observation**, not evidence that the
bank lacks a shallow summit and not evidence that no relevant survey exists.

The audit also corrects an identity error in the earlier acquisition record.
The historical label `540-S200801600-3` cannot presently be resolved to a
current target-subset record. Its old-style SeaDataNet URL now returns `404`.
The current official SeaDataNet identity for local identifier `S200801600` is
CDI `3342709`, a survey-wide record with 1,398,471 soundings. Its published
polygon footprint and SHOM map service do **not** intersect this AOI. The
previously quoted 13,202-sounding target subset must therefore remain
historical unresolved metadata, not a currently corroborated AOI dataset.

The physical judgment is unchanged but better bounded: coarse public grids
strongly disfavor a habitable island at the literal date, while the exact
summit remains unresolved. No archaeology is established.

## Spatial and authorization boundary

- **AOI:** five kilometres around `35.916667, -5.966667`.
- **Role:** palaeogeographic falsification control, not an archaeological site.
- [Open in Google Maps](https://www.google.com/maps/@35.916667,-5.966667,13z).
- **Authorized sources:** anonymous public read-only sources only.
- **Not done:** no registration, basket submission, form, authentication,
  contact, access request, diving, sampling, or fieldwork.

## Official source and lineage matrix

| Source | AOI capability | Access and rights | Origin-family judgment |
|---|---|---|---|
| [IEO 2012 morphobathymetric sheet](https://www.ieo.es/documents/10640/35483/estrecho_IEO_70x100.pdf/3fa92d0d-c798-4b6b-b956-311c4850b763) and [legacy catalogue](https://www.ieo.es/en_US/web/cadiz/cartografia) | The center lies inside the printed sheet, but about 14.22% of the five-kilometre circle lies west of its printed bound. The map states a unified 50 m marine raster, 20 m contours, WGS84, and Lambert Conformal Conic. It does not state the vertical datum or expose the numeric grid. | Both official legacy links currently migrate to `404`. The sheet prohibits total or partial reproduction and is not for navigation. An archived copy of the official bytes was inspected as a manual reference only; SHA-256 `89ab6f73d79967a43278dae758c2733c9b87d02356596201c2bf00b744a2f482`. | Compiled product. Its table names CAPESME-2003, EZA Gibraltar-2000, MARGUAL-06, Le Suroît-91, HERCULES-83, TARIK, IBCM, IHM charts, and ESPACE. It does **not** name TV-GIB. Exact source attribution at the bank is unresolved. |
| [IEO-CSIC base DTM](https://proxyapps.ieo.es/server/rest/services/VisorBase/dtm_VisorBase/MapServer?f=pjson) | Queryable rendered raster with 283 m cells; full AOI coverage; no vertical datum or survey lineage. Too coarse for the summit. | Public WMS/REST, but blank fee and access fields are not an affirmative open-data licence. No WCS or raw grid found. | Likely composite context; not an independent high-resolution measurement family. |
| [IEO-CSIC reference isobaths](https://proxyapps.ieo.es/server/rest/services/VisorBase/Isobatas/MapServer/0?f=pjson) and [official metadata](https://www.idee.es/csw-codsi-idee/srv/api/records/ESIEOISOBATAS201305030016/formatters/xml) | Public vector contours intersect the AOI, but there is no grid or sounding set and no stated vertical datum. | CC BY 4.0 with IEO attribution. | Institutional provenance codes are too coarse to identify the source survey. Shares the IEO composite family. |
| [IEO/EMODnet composite `353_291711`](https://sextant.ifremer.fr/geonetwork/srv/api/records/SDN_CPRD_353_291711/formatters/xml) | Full AOI; approximately 100–115 m composite GeoTIFF; generic sea-level reference and unknown correction. The locally analyzed cell remains `-71.817 m`. | Metadata public; numeric grid is contact-restricted and no open licence was found. | TARIK, HERCULES-83, MARGUAL-06, Le Suroît-91, CARPEMA, and ESPACE ancestry overlaps the 2012 IEO sheet. It is not an independent vote. |
| [TV-GIB cruise archive](https://campagnes.flotteoceanographique.fr/campagnes/3020070/) and [DOI](https://doi.org/10.17600/3020070) | Official navigation crosses the AOI; 99 archived track vertices fall within five kilometres, with the nearest about 0.325 km from the center. Track lines do not prove complete swath coverage. The cruise used EM300 multibeam, chirp, magnetics, and backscatter. | Navigation is CC BY 4.0. Raw `Tv-Gib.mbg` is restricted. No access request was made. The cited 5 m product is published cartography, not an openly distributed processed grid. | Independent French-survey family and the strongest unresolved high-resolution comparator. Vertical datum, full swath, and processed-grid specification remain unknown. |
| [Current SeaDataNet CDI `3342709`](https://cdi.seadatanet.org/report/3342709), [direct metadata XML](https://cdi.seadatanet.org/report/3342709/v0/xml), and [official WFS footprint](https://geo-service.maris.nl/seadatanet/wfs?service=WFS&version=2.0.0&request=GetFeature&typeNames=seadatanet%3Apolygons&outputFormat=application%2Fjson&CQL_FILTER=n_code%3D%273342709%27) | Current local identifier `S200801600`; one polygon feature, no track feature. Its four footprint parts do not intersect the AOI. The survey-wide 1,398,471 count is not an AOI count. | XYZ is `web data access with registration`; the report's `#XYZ` anchor is not measurement bytes. SeaDataNet states CC BY 4.0. | Current official surfaces do not establish a target subset. The old `540-S200801600-3` identity and historical 13,202 count are unresolved rather than confirmed or disproved. |
| [SHOM `S200801600` dataset metadata](https://services.data.shom.fr/geonetwork/WS/api/records/S200801600_LEVE_BATHY), [survey metadata](https://services.data.shom.fr/geonetwork/WS/api/records/S200801600), and [product route](https://diffusion.shom.fr/leves-bathy.html) | WGS84, LAT-referenced and sound-speed-corrected EM1002S/EM120 soundings. The downloaded public package contains 1,398,471 points but zero in the target AOI; SHOM WMS is transparent there. | SHOM says Etalab Open Licence 2.0 and no public restriction, differing from SeaDataNet's registered-access/CC BY record. The catalog routes to the marketplace/package, not a separate AOI file. | Same SHOM survey family as CDI `3342709`. Package non-coverage is a packaging/coverage fact, not a seabed-absence observation. |

## Provenance corrections

The 2012 IEO sheet's `LE SUROIT-91` is a 1991 EM1000 survey. It is not the
2003 TV-GIB EM300 cruise. CAPESME-2003 aboard *Vizconde de Eza* is another
separate survey. The sheet also contains an internal instrument inconsistency:
its source table assigns EM300 to the *Vizconde de Eza* campaigns, while the
processing text mentions EM120 for that vessel. Neither conflict can be fixed
by inference.

IEO sheet, IEO isobaths, `353_291711`, IHM inputs, and likely the base DTM
share substantial composite ancestry. They may be useful products, but they do
not constitute five independent corroborating surveys.

## Silent-dog audit

| Proposition | What should have appeared | Capability and missingness | Defensible state |
|---|---|---|---|
| An anonymous current high-resolution AOI package is exposed through the exact official routes reviewed | A file response or direct distribution locator for numeric grid/sounding bytes | Exact IEO, SeaDataNet, SHOM, and Ifremer identities, catalogues, distributions, and map footprints were checked. Migration, renamed identifiers, registration, restricted archives, and differently titled deposits can still hide data. | **Supported non-observation, moderate and route-bounded** |
| `S200801600` currently covers the Spartel AOI | An intersecting official footprint, track, map feature, or AOI samples | Current WFS has one non-intersecting polygon and no track; SHOM WMS has no AOI feature; the public package has zero AOI soundings. The old `-3` record may have represented a different historical selection. | **Not supported for the current record; historical identity unknown** |
| No high-resolution sounding exists at the AOI | Complete custody and distribution coverage for every relevant survey | TV-GIB raw bytes are restricted; legacy identifiers migrated; exact IEO source polygon is unresolved. | **Unknown; not testable from public routes** |
| The bank had no emergent cap at `-55/-60/-65 m` | High-resolution, datum-normalized summit measurements with full coverage | Public grids are too coarse and partly lineage-dependent; the published TV-GIB derivative reports about `-52 m`. | **Unknown at exact summit; a habitable island remains strongly disfavored** |

## Decision and next discriminator

The absence of a bark here tells us about the **public distribution system**,
not the seabed. It also tells us that the old SeaDataNet target description can
no longer be used as independent corroboration until its identity and geometry
are recovered from an authoritative lineage record.

The smallest decisive next steps are:

1. establish the historical provenance and successor, if any, of
   `540-S200801600-3` before treating it as an AOI dataset;
2. obtain TV-GIB raw EM300 or the actual processed 5 m grid through its lawful
   route, which requires separate user authorization before any identity- or
   purpose-bearing request; and
3. compare it with a genuinely independent AOI sounding family, after
   normalizing horizontal reference, vertical datum, tide correction, coverage,
   and uncertainty, then compute connected emergent area at `-55/-60/-65 m`.

Even a verified small palaeoisland would satisfy only a palaeogeographic gate.
Occupation, state society, catastrophe, and pre-Platonic transmission would
remain unproved.

**Goal status:** active.  
**Atlantis found:** no.  
**Anonymous high-resolution AOI measurement package found:** no.  
**Physical absence inferred from that failure:** no.
