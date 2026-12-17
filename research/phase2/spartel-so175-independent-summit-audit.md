# SO175 independent Spartel summit audit

> Follow-up: the [vertical and morphology sensitivity](spartel-so175-vertical-sensitivity.md)
> keeps physical coverage supported but demotes the `-60 m` result to an
> isolated cell; the `-65 m` patch has limited component/median support and no
> complete 3×3 core. Absolute threshold labels remain datum-sensitive.

## Result

An independent public multibeam survey now crosses the frozen test envelope around
the published Spartel high. This changes the evidence state from **no independent
summit measurement located** to **independent summit measurement located, with
vertical normalization still unresolved**.

The source is R/V *Sonne* cruise SO175, acquired in December 2003 with a Simrad
EM120. It is independent of both the 2001 EW0107/Maurice Ewing/Hydrosweep family
and the July 2003 TV-GIB/Le Suroît/EM300 family. The raw and processed SO175
products are one observation family and count as one vote.

## Exact test

The summit coordinate and radii were frozen before SO175 was discovered:

- nominal published high: `-5.980576780639242, 35.907861113157566`;
- nominal digitization tolerance: `500 m`;
- conservative robustness envelope: `1,000 m`.

The exact PANGAEA raw file is `0610_SO175_EM120_20031215_082205.all`:

- 46,932,420 bytes;
- SHA-256 `7d5adf95e5c54de2afdeb442c2bb79cdc1aa31022918c6773dee429e907cf4d3`;
- all 3,594 position datagrams pass framing and checksum validation;
- the nearest raw position is `97.344 m` from the frozen nominal high at
  `2003-12-15T08:31:23.111Z`;
- the file contains 3,183 depth datagrams and 606,549 beam entries; 606,534 have
  positive encoded depth and range after 15 zero/zero placeholders are removed;
- time-linear interpolation of bracketing position fixes places the nearest
  positive-range beam effectively on the digitized point (`0.082 m` by this
  method), but sub-metre geolocation is not warranted as absolute accuracy.

The shallowest positive-range raw record is `16.07 m` water-line depth, 273 m
from the marked high. It is a near-horizontal uncleaned outlier: the later
manual processing rejects it, and the cleaned grid bottoms there at `-57.9375 m`.
It is disclosed as a sensitivity/failure-mode check, not promoted as seabed.

The processed product is a 40 m classic-NetCDF grid. Its complete
1,102,020,152-byte object has SHA-256
`b2a1dfd8d335e30bd335d8cd7732e6d1c6e10426d8847e861b44b91a85255dae`.
The audit validates the remote object by content length and ETag, then reads two
hash-bound byte ranges: the header and coordinates, and 111 rows bracketing the
test circle. This recovers 291 finite nodes inside 500 m and 712 inside 1 km.

The nearest finite grid node is `19.672 m` from the nominal high and has a grid
elevation of `-82.972 m`. The shallowest finite node inside 1 km is `-57.9375 m`,
`263.374 m` from the nominal high.

| Relative sea level | Emergent nodes | 8-neighbour components | Total cell area | Largest component |
|---:|---:|---:|---:|---:|
| `-55 m` | 0 | 0 | `0 m²` | `0 m²` |
| `-60 m` | 1 | 1 | `1,603 m²` | `1,603 m²` |
| `-65 m` | 17 | 3 | `27,259 m²` | `17,638 m²` |

These are grid-cell sensitivity areas inside the frozen circle, not surveyed
shoreline polygons. At `-60 m` the result is one 40 m-class cell. It is therefore
especially sensitive to vertical reference, omitted corrections, gridding, and
cleaning.

## Why this is a real independent check

PANGAEA describes SO175 as R/V *Sonne* EM120 acquisition between 12 November and
30 December 2003. The raw DOI and processed-grid DOI expose anonymous bytes under
CC BY 4.0. The raw file itself records EM120 model `120`, and the processing page
states that CTD sound-velocity profiles were applied.

This is not another rendering of EW0107/GMRT and not the TV-GIB survey used in the
published Spartel figure. Independence is established at the acquisition-family
level by cruise, platform, date, and sonar. The raw and processed SO175 products
remain dependent on one another and are never counted separately.

Acquisition independence is not interpretive blindness: Marc-André Gutscher is
listed among the SO175 cruise-report authors. The result is therefore an
independent physical measurement, not a blind replication of the Atlantis framing.

## Epistemic limits

PANGAEA reports MB-System 5.6 processing, roll correction, manual cleaning, and
a 40 m grid. It also explicitly reports no tide, pitch, or heave correction and
no total propagated uncertainty. The metadata does not state a normalized
vertical datum. Consequently:

- zero emergence at `-55 m` is a direct grid observation, but not a
  datum-normalized absolute palaeoshore conclusion;
- the single `-60 m` cell is too fragile to carry a habitable-island claim;
- the `-65 m` patches total only about `0.027 km²` inside the test circle and do
  not establish a usable island, settlement, polity, catastrophe, or Atlantis;
- a reprocessing from raw beams with tide/heave treatment, stated datum, and
  uncertainty could change metre-scale threshold classifications;
- an author-supplied TV-GIB surface could still show whether the two independent
  surveys agree at the original published shallowest cell rather than at the
  digitized arrow tip.

SeaDataNet CDI `3768492` describes a different 35 m lineage with modeled Levitus
profiles, a tide correction, and an unknown vertical CRS. Those versioned claims
are not imported into the downloaded PANGAEA 40 m file, whose own processing
record says no tide correction.

The negative result is denominator-bounded: all 712 finite SO175 grid nodes
inside the frozen 1 km circle were tested. It is not generalized to unmeasured
seabed, archaeology, or historical-text absence.

## Reproduction

The machine-readable result is
[`spartel-so175-independent-summit-audit.json`](spartel-so175-independent-summit-audit.json),
the mapped threshold nodes are
[`so175-spartel-summit.geojson`](../../spatial/phase2/so175-spartel-summit.geojson),
and the validator is
[`audit_so175_spartel.py`](../../scripts/audit_so175_spartel.py).

Primary data records:

- [SO175 raw EM120 dataset](https://doi.org/10.1594/PANGAEA.905699)
- [SO175 processed 40 m bathymetry](https://doi.org/10.1594/PANGAEA.905700)
- [Kongsberg legacy EM datagram specification, Tables 22 and 39](https://www.kongsberg.com/contentassets/2cc05f277a0f41aebc891b0c48a6691e/160692_em_datagram_formats.pdf)
- [SeaDataNet CDI 3768492 XML](https://cdi.seadatanet.org/report/3768492/v0/xml)
