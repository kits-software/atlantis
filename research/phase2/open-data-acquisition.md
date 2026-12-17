# Phase-two open-data acquisition ledger

Accessed 2026-07-24. Cache paths below are ignored working copies. Hashes make
the acquisition auditable without pretending that restricted files were seen.

> **Later correction:** the [2026-08-23 public-access refresh](lawful-public-access-refresh-2026-08-23.md)
> resolves current SeaDataNet `S200801600` as a non-covering survey-wide record
> and leaves historical `540-S200801600-3` unresolved. It also locates public
> NOAA EW0107 raw bytes over a southern AOI transect. The historical row below
> is preserved as the state of the earlier audit, not current coverage proof.

## Spartel/Majuán screening data

| Dataset | Public source and access | Coverage / technical facts | Local verification | Evidential role and limit |
|---|---|---|---|---|
| EMODnet Digital Bathymetry DTM 2024 | [Product DOI](https://doi.org/10.12770/cf51df64-56f9-4a99-b1aa-36b8d7b743a1); WCS `emodnet__mean`; public | WGS 84, 1/16 arc-minute cells (about 115 m), mean depth referenced to LAT; requested bbox W −6.30, S 35.70, E −5.70, N 36.10 | GeoTIFF 576 × 384, Float32; SHA-256 `0ee7d008930a243c4689ca6de53587b4e2dc0c28efaff9debe0127c5ab033374`; WCS capabilities hash `6409bd7c9216ef5b3508807d8e530a31272404da26518e29e15fa08d8fa5e0a9` | Regional landform screening only. It cannot resolve walls, harbour works, artefacts, or stratigraphy. |
| EMODnet 2024 prevailing source at 35.916667, −5.966667 | [Bathymetry portal](https://emodnet.ec.europa.eu/en/bathymetry); WMS GetFeatureInfo; public | Source `291711`, type DTM, EDMO 353 (IEO); quality codes: horizontal `1`, vertical null, age `0`, purpose `2` | Source response hash `87009ee1c370b10f9856baf180a0ac462e8b8463870b9215b98d14b296907de6`; quality response hash `86401b8d98154c4944081701003324162ee72d4a39b32b7c24017c0f875a7dd8` | The 2024 cell is not direct TV-GIB data. EMODnet defines the codes as 50–500 m horizontal accuracy, vertical unreported, older than 30 years, and bathymetric/morphologic purpose. |
| IEO composite DTM `291711` | [Sextant metadata](https://sextant.ifremer.fr/record/SDN_CPRD_353_291711); metadata public, grid by contact | “Strait of Gibraltar,” approximately 100 m in abstract; metadata cell distance 0.0027°; 1980-03-01 to 2010-09-30; bbox W −6.425564, S 35.595910, E −4.909451, N 36.360488; GeoTIFF; single- and multibeam inputs | ISO 19139 XML hash `1c5e53784c97a97030aaed7e377501394b0eade140778ec879d48bd2d7a3bec1` | Prevailing source behind the public 2024 Spartel cell. Lineage says “no information,” vertical quality is not specified, and download requires contacting IEO. |
| SHOM survey `540-S200801600-3` | [SeaDataNet CDI](https://cdi-bathymetry.seadatanet.org/report/edmo/540/540-S200801600-3); metadata public, soundings by negotiation | 6 January 2008; BHO *Beautemps-Beaupré*; EM120 and EM1002S multibeam; 13,202 soundings; 1.1 MB; full metadata bbox W −6.404290, S 35.883770, E −5.896940, N 35.933449 | Historical EMODnet prevailing-source footprint at the bank: W −6.0021, S 35.8979, E −5.9396, N 35.9188 in releases 2012–2013 | Independent survey coverage exists. It is an opportunity/transit survey, not an archaeological survey, and the data were not obtained. |

## TV-GIB primary archive

| Item | Verified archive fact | Access state |
|---|---|---|
| Cruise | TV-GIB, R/V *Le Suroît*, 7–19 July 2003, DOI [`10.17600/3020070`](https://doi.org/10.17600/3020070); cruise page hash `4c74c50d9dec9d78f67458381ea43480395d752aa9fe022cf1900a6e3449f596` | Metadata public |
| Acquisition | EM300 multibeam/backscatter, 3.5 kHz/chirp, Seaspy magnetometer; purpose was active-fault mapping | Metadata public |
| Controlled navigation | `Tv-Gib.nvi`, 989 KB, WGS 84, 11–15 July 2003; file metadata/map response hash `0330fe1e3f79dab70f98cdda666d779df7da8a0eb567dc477f832fe964af3b6b` | Listed CC BY 4.0; actual export form requires requester identity and intended use, so no request was submitted |
| Raw multibeam | `Tv-Gib.mbg`, 332 MB, NetCDF CF | Restricted; identified, not inspected |
| Magnetic data | `tv-gib.mag`, 741 KB plus 6 MB Seaspy file | Restricted; identified, not inspected |
| Published derived grid | Gutscher (2005), five-metre Spartel map, DOI [`10.1130/G21597.1`](https://doi.org/10.1130/G21597.1); reading-copy hash `10b58c3ca83e7f277678e4aa6315afdbb5749acac2dd719d827c78e4fa91083f` | Published figure inspected; raw derivation not reproduced |

The cruise track proves that TV-GIB repeatedly crossed the bank and adjacent
basins. A track is not a swath footprint, and neither the track nor the
five-metre published relief establishes archaeology.

## SO175 independent summit package

PANGAEA raw dataset [`10.1594/PANGAEA.905699`](https://doi.org/10.1594/PANGAEA.905699)
and processed dataset [`10.1594/PANGAEA.905700`](https://doi.org/10.1594/PANGAEA.905700)
are public CC BY 4.0 products from R/V *Sonne* cruise SO175. Exact raw beam
geometry and the processed grid do cover the frozen published-summit envelope;
the earlier header-only west-edge interpretation was wrong.

- raw target-file SHA-256:
  `7d5adf95e5c54de2afdeb442c2bb79cdc1aa31022918c6773dee429e907cf4d3`
- complete v1 grid SHA-256:
  `b2a1dfd8d335e30bd335d8cd7732e6d1c6e10426d8847e861b44b91a85255dae`
- grid dimensions: 32,026 × 8,600; 712 finite cells inside the frozen one-kilometre circle
- v1 threshold counts at `-55/-60/-65 m`: `0/1/17`

The later same-family dataset
[`10.1594/PANGAEA.921872`](https://doi.org/10.1594/PANGAEA.921872) publishes
depth, sample-count, and within-cell standard-deviation grids after a different
sound-velocity/editing branch and modeled OTPS tide. Its target counts are
`0/1/15`, the `-60 m` singleton moves, and neither version has a complete 3×3
`-65 m` core. This is processing sensitivity, not a second observation vote or
an absolute datum solution. See the [summit audit](spartel-so175-independent-summit-audit.md)
and [vertical-reference audit](spartel-so175-vertical-reference-audit-2026-08-23.md).

## Lower Loukkos primary package

Belkhayat's 2019 thesis,
[`10.83129/toubkal-14314`](https://doi.org/10.83129/toubkal-14314), was
recovered from the Toubkal repository API after its legacy bitstream URL
returned 404. The 228-page PDF hash is
`f3cce244ebca8666ec4fcdcbafac34515d3255fb09b701de2a5cd1d66551d7f4`.

The thesis provides public positions and lengths for 20 CARLA and seven LOUK
cores, plus proxy tables. CARLA-11 is a 5.23 m core at converted WGS84 point
`35.180100,-6.095250`; its high-energy layer at approximately 4.65–4.82 m is
not directly dated. The stated 5000–3000 cal BP range is a cross-core
correlation, and the thesis says precise absolute dates were still pending.

## Tahaddart primary package

Open HAL copies and all eight publisher appendices were recovered:

| Item | Public source | SHA-256 | Content |
|---|---|---|---|
| 2020 TAH17-1 paper | [DOI](https://doi.org/10.1186/s40677-020-00169-5) | `9b029c0861546a02d95913be40dd085e68d070d4a07eb5f316f0f1792e6c7347` | single-core event definitions and chronology |
| 2023 four-core paper | [DOI](https://doi.org/10.1016/j.csr.2023.104958) | `291b0b205f10f14cf51f88142b0f1d75ee6300c6cc5a089269988cb296958a04` | four-core correlation and interpretation |
| Appendix 1 | [publisher DOCX](https://ars.els-cdn.com/content/image/1-s2.0-S0278434323000353-mmc1.docx) | `12a21f8d912cd565e74d571bb3a36536f8c0eda3289b85d5a4d9fe405d5275d3` | coordinates and radiocarbon tables |
| Appendices 2–8 | publisher XLSX pattern `...-mmc{2..8}.xlsx` | recorded in the [machine test](western-morocco-chronology-test.json) | foraminifera, source pXRF, four core-proxy matrices, radionuclides |

The workbooks were imported read-only with a spreadsheet parser and retain
their original sheet structure. They contain one sheet each: foraminiferal
counts (`A1:BK82`), surface-source chemistry (`A1:U46`), centimetre-scale
TAH17-1 (`A1:N501`), TAH17-3 (`A1:Q501`), TAH17-4 (`A1:Q701`), TAH17-5
(`A1:Q301`), and radionuclides (`A1:R18`).

The acquisition resolves the raw-table gap but not the archaeological link:
nine of 33 shell dates are treated as inverted/remobilized, the prehistoric
event-shell dates are maximum ages, and no event is synchronized to a Kouass
occupation break.

## Reproducible observations

- Derived machine result:
  [`spartel-sensitivity.json`](spartel-sensitivity.json).
- Derived visual QA plate:
  [`spartel-palaeotopography-sensitivity.png`](../../plates/spartel-palaeotopography-sensitivity.png).
- EMODnet depth at the original public centre (35.916667, −5.966667):
  approximately −88.3 m LAT.
- Shallowest 2024 EMODnet cell inside a small bank window
  (W −6.01, S 35.89, E −5.93, N 35.925):
  approximately −71.8 m LAT at 35.903646, −5.963021.
- Gutscher's five-metre grid labels a summit near 52 m water depth.

The 20 m-class discrepancy is not interpreted as seabed change. The public
DTM is coarse, its prevailing composite source has incomplete quality
metadata, the tested window may not exactly match the published summit, and
LAT/source vertical datums differ. The discrepancy is a reason to recover the
raw TV-GIB/SHOM data, not a discovery signal.

## Acquisition decision

The evidence frontier is now precise:

1. the high-resolution data exist;
2. the decisive raw TV-GIB and independent SHOM soundings are access-restricted;
3. the open 115 m DTM is sufficient to test palaeoisland scale but not
   archaeology;
4. no archive metadata reports archaeological targets, dives, cores, artefacts,
   or human-made morphology.

No identity-bearing data request or maritime field action has been made.
