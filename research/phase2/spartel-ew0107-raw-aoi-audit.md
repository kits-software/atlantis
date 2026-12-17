# Spartel/Majuan EW0107 raw AOI audit

## Decision

The official NCEI archive exposes one anonymous raw Hydrosweep file relevant
to the five-kilometre AOI around `35.916667, -5.966667`:
[`0107hs.d194.mb21.gz`](https://data.ngdc.noaa.gov/platforms/ocean/ships/maurice_ewing/EW0107/multibeam/data/version1/MB/0107hs.d194.mb21.gz).
It contains real navigation and beam depths and can be decoded as MB-System
format 21, `MBF_HSATLRAW`.

The decoded survey constrains a southern transit strip only. The prior AOI
centre is not a summit coordinate: the separate
[published-map geometry audit](spartel-published-summit-geometry.md) places the
Figure 4 `52 m` high `1,589.98 m` away at nominal
`-5.9805768, 35.9078611`.

No positive EW0107 beam lies within either the `500 m` nominal digitization
tolerance or the deliberately conservative `1,000 m` coverage envelope. The
nearest beam is `1,365.983 m` from the marked high, leaving a `365.983 m` gap
outside that outer envelope. The earlier `1,417.098 m` value remains the
distance to the unrelated AOI centre, not evidence about the summit.

## Reproducible records

- [Audit JSON](spartel-ew0107-raw-aoi-audit.json) freezes the input hashes,
  AOI, counts, extrema, validation tolerances, and epistemic assessment.
- [Transect GeoJSON](../../spatial/phase2/ew0107-spartel-transect.geojson)
  contains the 355-ping selected track, a 711-vertex raw swath envelope,
  nearest and shallowest valid beam points, the prior AOI centre, the
  separately digitized published high and its 1 km envelope, and the closest
  beam to that high. The envelope is decoded sonar coverage, not an
  archaeological or legal boundary.

The fixed inputs are:

| Input | Bytes | SHA-256 |
|---|---:|---|
| [Raw `.mb21.gz`](https://data.ngdc.noaa.gov/platforms/ocean/ships/maurice_ewing/EW0107/multibeam/data/version1/MB/0107hs.d194.mb21.gz) | 4,519,231 | `6c4c68e9f8dab055b15013137b4329315f6b9a08b7b950dfd7c55df6c93481f6` |
| Uncompressed `.mb21` | 14,075,528 | `bc37bc443b6fad96beb8a71b3c25b5a4e4cc1f9a23a3484f4d148a7662e1791b` |
| [Official `.fnv`](https://data.ngdc.noaa.gov/platforms/ocean/ships/maurice_ewing/EW0107/multibeam/data/version1/MB/generated/0107hs.d194.mb21.fnv) | 1,269,373 | `e8d0c4900dc876ae3dee028c44306a85bc48ec8dc0607176d07489cb71c60513` |
| [Official `.inf`](https://data.ngdc.noaa.gov/platforms/ocean/ships/maurice_ewing/EW0107/multibeam/data/version1/MB/generated/0107hs.d194.mb21.inf) | 2,624 | `6d7caa59e0235fb35dba3bf35bc7e6f9da019c99c68a0e5d322de0c9d8c334b6` |
| [Published-summit geometry](spartel-published-summit-geometry.json) | — | `73ab974616844a7cc6424ed9c7322ed109e922514296e57115983d79927fbf83` |

Reproduction parses the ASCII `ERGNMESS` depth/across-track arrays and
`ERGNSLZT` navigation, time, and heading records; rejects zero-depth beams and
the separate `ERGNEICH` calibration records; uses WGS84 direct geodesics to
place each beam on the starboard-normal axis from its signed across-track
distance; and clips by WGS84 beam-centre distance, not merely by ping-header
position. The executable decoder is
[`scripts/audit_ew0107_spartel.py`](../../scripts/audit_ew0107_spartel.py),
with an offline invariant fixture in
[`scripts/test_ew0107_spartel.py`](../../scripts/test_ew0107_spartel.py).

This produced `8,034` survey pings, `474,006` beam slots, and `473,544`
positive depths. Within the AOI, `355` survey pings contribute `20,373`
positive beam centres between `2001-07-13T20:00:33Z` and
`2001-07-13T20:24:15Z`. The raw depths span `74–408 m`; zero beams are nulls,
not zero-metre soundings. The shallowest decoded beam is `74 m`,
`1,875.066 m` from the centre. There are no positive survey beams at or below
`70 m` and five at or below `75 m` within the decoded strip. Thirty-six beam
centres lie within five metres of the AOI boundary; an independent local-
projection audit counted `20,372`, so the exact boundary count is method-
sensitive by one without changing the coverage or summit decision.

The decoder matched all `8,034` official navigation records, with maximum
coordinate disagreement `3.0e-7 degrees`; record, beam, and null totals match
the official summary. The maximum outer-endpoint disagreement against the
official generated footprint is `1.833 m` overall and `0.071 m` during the AOI
passage. The JSON and GeoJSON are frozen outputs of the checked-in decoder.

## Vertical and lineage limits

The NCEI package supplies no explicit vertical datum for the raw depths. This
file has no `ERGNHYDI` mean/keel sound-velocity, draft, or tide records and no
`ERGNCTDS` sound-velocity profiles. The raw `74–408 m` values therefore cannot
be normalized to the `-55/-60/-65 m` relative-sea-level tests or compared as
like-for-like elevations with the published TV-GIB summit.

The [NCEI cruise landing page](https://www.ngdc.noaa.gov/ships/maurice_ewing/EW0107_mb.html)
and [ISO metadata](https://www.ngdc.noaa.gov/metadata/published/NOAA/NESDIS/NGDC/MGG/Multibeam/iso/xml/EW0107_Multibeam.xml)
identify the 2001 R/V *Maurice Ewing* Hydrosweep DS-2 cruise. The
[cruise report](https://data.ngdc.noaa.gov/platforms/ocean/ships/maurice_ewing/EW0107/multibeam/data/version1/metadata/EW0107-Cruise-Report.pdf)
describes original `.fsw`/MB-System 182 logging with up to 140 soft beams,
whereas the public file is a 59-hard-beam MB-System 21 representation. The
conversion or parallel-stream lineage is undocumented, so the 59-beam file
must not be described as the untouched as-logged stream.

EW0107 is an independent 2001 measurement family relative to the 2003 TV-GIB
EM300 cruise. It is not independent of a GMRT cell whose attribution names
EW0107. Its overlap with heterogeneous IEO, EMODnet, and GEBCO composites is
unresolved and cannot be counted as separate corroboration.

## Rights and epistemic boundary

The NCEI route is anonymous and public, but general NOAA access language does
not retro-license contributed holdings. The corresponding
[MGDS dataset record](https://www.marine-geo.org/tools/datasets/5679), DOI
[`10.1594/IEDA/305679`](https://doi.org/10.1594/IEDA/305679), states
CC BY-NC-SA 3.0. Reuse should conservatively follow that item-level licence and
attribute Maurice Ewing/LDEO, M. Rawson, MGDS, and the NCEI archive.

The strongest supported statement is: EW0107 measured a southern strip of the
AOI, no valid beam enters the conservative 1 km published-summit envelope, and
no positive beam in the decoded strip is shallower than `74 m` in the file's
unresolved raw vertical reference. The strongest live alternative is that the
true TV-GIB shallowest grid cell differs from the printed arrow-tip
digitization by more than 1 km. An author-supplied grid or coordinate would
replace this instrument and force a retest. The audit does not establish
summit depth, full-circle absence, a palaeoshore, occupation, archaeology, or
Atlantis.
