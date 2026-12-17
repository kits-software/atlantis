# Doñana B-228881: marine calibration sensitivity

**The shell can overlap Valencina’s 2300–2200 BCE activity decline, but it does not securely synchronize the two contexts.** On the same measured age, published curve-specific Marine20 regional corrections put **5.6%–35.3%** of the modeled shell-date mass in that window. A Marine20 run that deliberately reuses the older Marine13 offset nearly reproduces Romero et al.’s published ranges, including on five other shell dates. That is evidence for a numerical explanation, not a record of what the authors entered.

## What the sources report

The target is one Beta Analytic AMS result, **B-228881, 4060 ± 40 radiocarbon years BP**, from a marine mollusk shell. Pozo et al. identify it as PLN-7 in TSU-1. Romero et al. list it at 10.8 m in core PN, within their 11.4–9.3 m high-energy layer. Their [site description and Figure 1](https://www.mdpi.com/2075-163X/15/8/801) are the spatial reference: the core is reported near Palacio de Las Nuevas, Doñana, but the reviewed text does not give a surveyed core point. This is a date analysis, not a new mapped feature. Species, habitat and the sampled material’s relationship to deposition are not resolved by these date rows.

| Source | Calibration as reported | Range as printed (cal BP, labeled 2σ) |
| --- | --- | ---: |
| [Rodríguez-Ramírez et al. 2015, Table 2](https://www.ancientportsantiques.com/wp-content/uploads/Documents/ETUDESarchivees/Tsunamis/TsunamisTartessos-Rodriguez2015.pdf#page=7) ([publication](https://doi.org/10.1016/j.yqres.2014.08.005)) | Table caption: CALIB rev. 6.0; Marine04. Row: ΔR +100 ± 100 ¹⁴C yr | 3665–4269 |
| [Pozo et al. 2020, §3.4 and Table 2](https://www.mdpi.com/2075-163X/10/11/956) | CALIB 7.1; Marine13; ΔR −108 ± 31 ¹⁴C yr | 4400–4090 |
| [Romero Aguilar et al. 2025, §2.4 and Table 1](https://www.mdpi.com/2075-163X/15/8/801) | CALIB 8.2 with a regional reservoir correction; curve and numerical ΔR input not specified | 3845–4256 |

Those publications share one measurement origin for B-228881. The [2015 general methods](https://www.ancientportsantiques.com/wp-content/uploads/Documents/ETUDESarchivees/Tsunamis/TsunamisTartessos-Rodriguez2015.pdf#page=5) instead say CALIB 7.0 and cite the Stuiver et al. (1998) calibration dataset. This conflicts with the Table 2 caption. The historical control tests the caption and row, not a confirmed record of the 2015 run.

The 2025 paper cites [Martins and Soares 2013](https://www.cambridge.org/core/journals/radiocarbon/article/abs/marine-radiocarbon-reservoir-effect-in-southern-atlantic-iberian-coast/E5B8C3ABD6183573973B10E9BF10EBC8), which reports −108 ± 31 ¹⁴C yr for the Andalusian coast over the last 3,000 years. A citation is not the run input. [The CALIB 8 release family includes Marine20](https://www.nabohome.org/links/radiocarbon-calibration/calib/), but the paper does not name its selected file, its ΔR or the output settings. Its data availability statement directs readers to request data; CALIB’s public home page did not respond to the read-only check. No author or laboratory was contacted.

The comparison window comes from [the DAI fieldwork report](https://publications.dainst.org/journals/efb/article/view/3984). With no calendar year zero, 2300–2200 BCE is 4249–4149 cal BP. **All three printed envelopes contain the full 100-year window.** Romero’s older bound lies only seven years beyond its older edge; that is a statement about where the window falls inside the envelope, not how much density falls in it. The reported rows give endpoints, not year-by-year densities, so the mass in the window and any gaps in the original CALIB output cannot be read from them.

## Recomputed shell-date distributions

| Scenario | ΔR (¹⁴C yr, mean ± 1σ) | 95.45% HPD (cal BP, old → young) | Median (cal BP) | Mass in 2300–2200 BCE |
| --- | ---: | ---: | ---: | ---: |
| Marine04, Rodríguez-Ramírez’s Table 2 settings | +100 ± 100 | 4270.50–3664.00 | 3959.51 | 7.53% |
| Marine13, Pozo’s stated settings | −108 ± 31 | 4396.50–4093.00 | 4247.49 | 39.45% |
| Marine20, Andalusian all-pairs mean | −216 ± 38 | 4404.50–3983.00 | 4197.83 | 35.28% |
| Marine20, Andalusian low-offset subset | −270 ± 43 | 4495.75–4057.25 | 4268.30 | 29.06% |
| Marine20, Andalusian high-offset subset | −23 ± 81 | 4230.00–3655.25 | 3940.10 | 5.57% |
| Marine20 with old Marine13 offset — **invalid carryover control** | −108 ± 31 | 4257.00–3844.50 | 4050.17 | 14.18% |

The historically documented settings give endpoints within 1.5 years of Rodríguez-Ramírez’s printed interval and round to Pozo’s printed decades. The three Marine20 regional cases are published by [Soares and Valério 2025, Table 1 and §§4.1–4.2](https://recyt.fecyt.es/index.php/CUGEO/article/download/117029/85880#page=6), after the July 2025 Romero paper. They use regional paired terrestrial/marine determinations, not B-228881. The authors report changing reservoir conditions and recommend a close geographic and chronological analogue where available. Their Papa Uvas B10 comparison, for example, has Δ₂₀R +170 ± 214 and spans 5211–3931 cal BP; that broad analogue does not identify a PN correction. The table above uses the published grouped errors as scenario inputs, not as validated prediction errors for this shell or as weights to average the scenarios.

The effect is visible even though every tested 95.45% highest-posterior-density (HPD) set has some window overlap: the high-offset Marine20 case contains only 81 of the window’s 100 years at that level, while the other HPD sets contain the full window. In the high-offset case the integrated mass is only 5.57%. All modeled 95.45% HPD sets here happen to be contiguous; the code preserves gaps when present. Its sub-year endpoints reflect grid spacing, not archaeological precision. The JSON also reports each scenario’s mass inside each **printed envelope** for comparison. That is model output, not mass recovered from a publication.

## Does the numerical match repeat?

Use the six fixed target/literature scenarios above without tuning them on the other shell ages. All five other rows from Romero’s Table 1 are eligible: three PN and two CM. No row was omitted. The printed intervals were visible during source review, so this is a held-aside check of the calculation, not a blinded test. Do not pool the samples as dates of TSU-1.

| Lab code (core) | ¹⁴C age BP (all ±40) | Romero 2σ envelope (cal BP, old → young) | Marine20 carryover HPD (cal BP, old → young) | Carryover minus print (old, young years) |
| --- | ---: | ---: | ---: | ---: |
| B-228880 (PN) | 3550 | 3580–3215 | 3580.25–3214.25 | +0.25, −0.75 |
| B-228885 (PN) | 4200 | 4433–4026 | 4433.75–4025.00 | +0.75, −1.00 |
| B-228882 (PN) | 6090 | 6619–6270 | 6620.00–6269.75 | +1.00, −0.25 |
| B-228873 (CM) | 2030 | 1714–1370 | 1714.50–1369.25 | +0.50, −0.75 |
| B-228876 (CM) | 2830 | 2704–2349 | 2709.75–2348.00 | +5.75, −1.00 |

Nine of ten held-aside endpoints agree within a year, as do both endpoints of B-228881. The older B-228876 edge misses by 5.75 years; its cause is unidentified. Across the other five fixed scenarios, even the smallest worst-edge discrepancy is 156.75 years (Marine20 with the all-pairs offset). The [JSON cross-check](donana-calibration-sensitivity.json) records every scenario’s signed endpoint differences. The pattern is consistent with a shared Marine20/−108 ± 31 computation and much closer than the tested curve-matched local corrections, but it cannot uniquely recover the original settings or prove a calibration error. [Marine20’s authors explain why ΔR must be recomputed for the changed curve](https://www.cambridge.org/core/journals/radiocarbon/article/response-to-community-questions-on-the-marine20-radiocarbon-age-calibration-curve-marine-reservoir-ages-and-the-calibration-of-14c-samples-from-the-oceans/941A1F4B2C43208088CF266915A8AF16). Treat the carryover as a diagnostic only, never as the preferred age estimate.

## Method and reproduction

Public sources and curve downloads were checked on 2026-12-12 UTC. The [IntCal group’s curve index](https://intcal.org/curves.html) links the analysis inputs as plain-text files for calibration; the index supplies citation links rather than a separate data reuse license. The exact downloaded bytes stay in the ignored local cache. No publisher PDF or figure is redistributed here.

| Input | SHA-256 |
| --- | --- |
| [Marine04](https://intcal.org/curves/marine04.14c) | `8da32e9908264f887eddbccac2ce093efe34ddc40f9692552b59e396774985f2` |
| [Marine13](https://intcal.org/curves/marine13.14c) | `28f520cbc5d5ff882b4f27cf2d925cce534d7d6cb4434193c9a06cc25627fb17` |
| [Marine20](https://intcal.org/curves/marine20.14c) | `3ce3741050016b6febeced357c334df39cf75356c28d4ae8e1c935be5ee3f168` |

At a calendar age `t`, interpolate the published curve’s radiocarbon mean `μ(t)` and standard deviation `s_curve(t)`. Following [Heaton et al.’s correction convention](https://research-repository.st-andrews.ac.uk/bitstream/handle/10023/20464/Heaton_2020_Radiocarbon_Marine20_CC.pdf?sequence=1#page=3), subtract ΔR from the measured age and add independent variances. The normalized density under a flat calendar-age prior is proportional to:

```text
a = measured radiocarbon age − ΔR
V(t) = s_lab² + s_ΔR² + s_curve(t)²
w(t) = exp(−(a − μ(t))² / (2 V(t))) / sqrt(V(t))
```

Use equal 0.25-year cells across the entire tabulated curve and evaluate `w(t)` at cell midpoints. Sort cells by density until at least 95.45% of total mass is covered (the probability of ±2σ for a normal distribution), and join only contiguous cells. Integrate all model mass in the DAI window, including below-HPD density. A 1-year grid changes any target-window mass by less than 0.000003 and any target HPD set by at most 0.5 year of symmetric difference. Tests include a continuous Gaussian control, an artificial split HPD, an independent native-knot trapezoidal integration, SHA-256 rejection, and exact JSON regeneration. This is not a calibration with a stratigraphic or age-depth model.

Run from the repository root with Python 3.10+ and no third-party packages. Download the curve files if the ignored cache is missing:

```sh
mkdir -p sources/cache/open-data
curl -fLsS https://intcal.org/curves/marine04.14c -o sources/cache/open-data/intcal-marine04.14c
curl -fLsS https://intcal.org/curves/marine13.14c -o sources/cache/open-data/intcal-marine13.14c
curl -fLsS https://intcal.org/curves/marine20.14c -o sources/cache/open-data/intcal-marine20.14c
python3 scripts/donana_calibration.py --output research/phase2/donana-calibration-sensitivity.json
python3 -m unittest discover -s scripts -p 'test_donana_calibration.py'
```

## What would change the judgment?

The dated object is a shell, not a wave. A shell can predate redeposition; local marine/estuarine carbon and old dissolved carbonate can shift its radiocarbon age, and the lithofacies mix does not identify the dated shell’s habitat. No reworking lag, carbon mixture, or event age was assumed. The scenarios quantify the conditional age of shell carbon, **not** the probability that a tsunami occurred, that these contexts were synchronous, or that one caused the other.

The most useful next records are the archived CALIB 8.2 inputs and full range output (curve filename, ΔR and uncertainty, reporting options and all subranges), the lab certificate and sample/context log (taxon, material and taphonomy), and independently dated terrestrial material that brackets or directly dates the same deposit. Those address three separate questions: what was run, what carbon was dated, and when the bed formed. Until then, retain **temporal compatibility under explicit scenarios**, not an event-to-occupation synchronization claim.
