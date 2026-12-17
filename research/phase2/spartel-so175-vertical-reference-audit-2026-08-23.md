# SO175 vertical-reference audit — 2026-08-23

## Outcome

The later public SO175 processing branch strengthens the shape-fragility result,
but it does not solve the absolute shoreline. Both published grids have zero
cells at or above `-55 m` within the frozen one-kilometre circle. Each has one
`-60 m` cell, but it is a different cell in each version. Neither version has a
complete 3×3 `-65 m` core.

| Product | Finite cells | ≥ −55 m | ≥ −60 m | ≥ −65 m | 3×3 median at −65 m | 3×3 core |
|---|---:|---:|---:|---:|---:|---:|
| [PANGAEA 905700 v1](https://doi.pangaea.de/10.1594/PANGAEA.905700) | 712 | 0 | 1 | 17 | 11 | 0 |
| [PANGAEA 921872 v2](https://doi.pangaea.de/10.1594/PANGAEA.921872) | 496 | 0 | 1 | 15 | 5 | 0 |

The v2 singleton is `-58.555492 m`; its within-cell standard deviation is
`3.527314 m`. That dispersion is not total uncertainty or an absolute-datum
error bar. Across 493 shared cells, v2 minus v1 ranges from `-1.7169 m` to
`+6.2170 m`, with a `+0.8961 m` median. The difference combines sound-velocity,
modeled-tide, editing, and software changes, so it cannot be used as a tide
estimate.

## Why v2 is not a datum solution

The [v2 record](https://doi.pangaea.de/10.1594/PANGAEA.921872) reports modeled
Levitus/DelGrosso sound velocity and modeled OTPS tide. It still supplies no
total propagated uncertainty. Its text also conflicts over CTD sufficiency,
calls a demonstrably 40 m grid 35 m, and differs from v1 over swath width and
tide processing. SeaDataNet calls the vertical datum “sea level” with scope
“not known.”

The [raw target file](https://hs.pangaea.de/bathy/so175/EM120_raw/0610_SO175_EM120_20031215_082205.all?download=1)
contains waterline-referenced transducer depths and real-time motion/sound-speed
corrections, but no tide or height-at-vertical-datum datagrams. Its GGA height
field is physically inconsistent with the configured antenna-to-waterline lever
arm and cannot serve as calibrated mean-sea-level or ellipsoidal height.

Public gauge controls do not close the gap: the current [Tarifa 2003 catalogue](https://opendap.puertos.es/thredds/catalog/tidegauge_tari/2003/catalog.xml)
has no 15 December observation, Gibraltar's research-quality series reports 0%
coverage in 2003, and the [target-day HAMSOM field](https://opendap.puertos.es/thredds/fileServer/nivmar_large_nivmar/2003/12/RES-20031215-HC.nc)
is only a modeled weather residual—not astronomical tide or datum.

## Epistemic boundary

V1 and v2 are reprocessings of one SO175 acquisition and count as one observation
family. Their agreement rejects a robust `-55 m` cap within both published grid
levels and their disagreement exposes processing sensitivity. It does not assign
the shoal an absolute `-55/-60/-65 m` class, prove habitability, or provide
archaeology. The exact machine-readable record is in
[the vertical-reference audit](spartel-so175-vertical-reference-audit-2026-08-23.json).
