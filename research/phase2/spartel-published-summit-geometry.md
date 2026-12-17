# Spartel published-summit geometry audit

## Decision

The point previously used as the centre of the five-kilometre Spartel research
AOI is not an evidenced summit coordinate. It is the centre of an analyst
bounding box around the published 6.5 by 4 km palaeoisland.

Figure 4 of Gutscher (2005) separately marks a `52 m` high. A reproducible
digitization of that printed mark places it nominally at:

- longitude `-5.9805768`;
- latitude `35.9078611`.

That point is `1,589.98 m` from the prior AOI centre at
`-5.966667, 35.916667`. The two objects must not be treated as interchangeable.

## Derivation

The local reading-copy PDF has SHA-256
`10b58c3ca83e7f277678e4aa6315afdbb5749acac2dd719d827c78e4fa91083f`.
PDF page 4 was rendered at 300 dpi to `2550 × 3300` pixels. Figure 4 was
inspected in a crop beginning at page pixel `520, 2100`.

The frozen manual picks within that crop are:

| Printed object | Pixel pick | Mapped value |
|---|---:|---:|
| scale-bar start and end | x `384` to `1065` | 6,000 m |
| longitude tick | x `280` | 6°00′W |
| latitude tick | y `720` | 35°54′N |
| 52 m arrow tip | x `479`, y `621` | marked high |

The conversion assumes north-up, locally linear axes and equal plotted scale
in both directions. It uses local WGS84 metres per degree after converting the
printed scale to `8.81057 m/pixel`.

The source does not publish a numerical coordinate for the marked cell in the
article text. The result is therefore an analyst digitization, not an
author-supplied survey coordinate.

## Uncertainty and coverage rule

Two deliberately separate envelopes are frozen:

- `500 m` nominal digitization tolerance, wider than the visible pixel-pick
  ambiguity;
- `1,000 m` robustness envelope for rejecting survey-coverage claims.

The second is not a statistical confidence interval. It is an adversarial
challenge: a transit counts as summit-crossing only if a valid measurement
enters that entire conservative search radius. An author-supplied TV-GIB grid
or summit coordinate supersedes this digitization and forces every coverage
test to be rerun.

This correction says nothing about occupation, artificial structures,
catastrophe, Plato, or Atlantis. It only prevents an AOI-centre proxy from
silently answering a summit question.

## Reproducibility

- [Machine-readable geometry](spartel-published-summit-geometry.json)
- [Point and uncertainty envelopes](../../spatial/phase2/spartel-published-summit-geometry.geojson)
- [Digitization and geometry generator](../../scripts/audit_spartel_summit_geometry.py)
- [Regression tests](../../scripts/test_spartel_summit_geometry.py)

