# SO175 vertical and morphology sensitivity

## Result

The independent SO175 survey confirms a real rugged shoal, but it does **not** resolve absolute emergence at -55/-60/-65 m. At zero offset, -60 m is one 40 m cell and fails every declared shape control. The -65 m result has 17 cells and survives the full 3x3 median (11 cells in 2 components), but it has no full 3x3 core.

- -55 m: 0 raw cells. A uniform +2.9375 m shift would create the first raw cell.
- -60 m: 1 raw cell; 0 remain after the two-cell control. A shift below -2.0625 m removes it.
- -65 m: 17 raw cells in 3 components; 16 survive the two-cell control, 11 survive the median, and 0 form a complete 3x3 core.

The official 2003 Puertos del Estado/IMEDEA HAMSOM field gives a target-day meteorological residual from -0.0777 to -0.0276 m; it is -0.0579 m at the nearest decoded beam time. This is weather-only residual, not astronomical tide, chart datum, total water level, or a grid uncertainty estimate.

The official Tarifa 2003 public catalogue lists only month 01 and one dataset covering 2003-01-01T00:00:00Z through 2003-01-01T23:59:59.500000Z; it exposes no 15 December observation. That is route-bounded catalogue silence, not proof that no observation, tide prediction, harmonic constants, or archived record exists elsewhere. Its exposed reference is Harbour Local Datum, not a demonstrated SO175 grid datum.

## Epistemic boundary

These are sensitivity controls selected after the original threshold counts were known. They diagnose fragility; they are not a calibrated uncertainty model or independent preregistration. Raw and component controls searched all 712 finite AOI nodes. Complete-neighborhood controls searched 621 and retained 91 as unsearchable because a finite 3x3 source neighborhood was absent; no values were imputed.

The cruise report documents CTD ray-bending and ship-motion correction, but supplies no tide correction, normalized vertical datum, or propagated uncertainty for the downloaded 40 m grid. The grid header records MB-System 5.5.2334 while the PANGAEA record says 5.6; both versions are preserved.

The result can demote an overconfident Spartel emergence claim. It cannot establish a habitable island, occupation, destruction, Plato transmission, or Atlantis.

## Reproduction

`python3 scripts/audit_so175_vertical_sensitivity.py --core-audit research/phase2/spartel-so175-independent-summit-audit.json --coordinate-range-cache sources/cache/open-data/so175-grid-coordinate-header.bin --row-range-cache sources/cache/open-data/so175-grid-summit-rows.bin --hamsom sources/cache/open-data/puertos-hamsom-RES-20031215-HC.nc --tarifa-year-catalog sources/cache/open-data/puertos-tarifa-2003-catalog.xml --tarifa-month-catalog sources/cache/open-data/puertos-tarifa-2003-01-catalog.xml --tarifa-dataset-das sources/cache/open-data/puertos-tarifa-20030101.das --cruise-report sources/cache/open-data/so175-cruise-report.pdf --out research/phase2/spartel-so175-vertical-sensitivity.json --markdown research/phase2/spartel-so175-vertical-sensitivity.md`
