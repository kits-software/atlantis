# Spartel NOAA/NCEI survey inventory

## Decision

The current official NOAA/NCEI five-kilometre trackline and footprint queries
return one survey only: `EW0107` (`NCEI NEW550`). NOAA therefore adds no second
measurement origin family inside the declared research AOI.

The separately frozen one-kilometre envelope around the published 52 m high
returns zero trackline surveys. The generalized footprint query still returns
EW0107, but that result is overinclusive: the official ping/outer-beam file,
the raw swath envelope, and the decoded raw beams all remain outside the
summit envelope.

## Exact-geometry resolution

| Test | Official result | Evidential use |
|---|---:|---|
| 5 km AOI, trackline | EW0107 only | NOAA catalogue denominator |
| 5 km AOI, footprint | EW0107 only | coarse cruise footprint |
| 1 km published summit, trackline | zero | no indexed track crossing |
| 1 km published summit, footprint | EW0107 | overinclusive, not beam coverage |
| 10 km AOI control | EW0107, OPRP001, RC2508 | proves nearby records are recoverable |

The full raw decoder finds the nearest positive EW0107 beam `1,365.98 m` from
the nominal published high. No beam enters the `500 m` nominal tolerance or
the conservative `1,000 m` robustness envelope. The nearest beam remains
`365.98 m` outside that outer envelope.

The conflict between the footprint and raw geometry is itself an epistemic
control: catalogue polygons answer “which cruise footprint is nearby,” not
“which seabed cell was measured.” Exact summit claims use beam geometry.

## Independence and silence

EW0107 is an acquisition family independent of TV-GIB, but its NCEI raw file,
FNV, FBT, INF, footprint, trackline and EW0107-derived GMRT cells are all one
observation family. They cannot corroborate each other as independent seabed
measurements.

The absence of another survey is bounded to the current NOAA layers. Surveys
missing from NOAA, carried under different identifiers, or held by European
catalogues remain possible. The 10 km positive control and the inconsistent
summit footprint improve confidence in what the NOAA query can and cannot say;
they do not turn catalogue silence into seabed absence.

## Artifacts

- [Machine-readable inventory and exact queries](spartel-noaa-survey-inventory.json)
- [Published-summit geometry audit](spartel-published-summit-geometry.md)
- [Updated raw-beam audit](spartel-ew0107-raw-aoi-audit.md)
- [Updated raw swath geometry](../../spatial/phase2/ew0107-spartel-transect.geojson)

