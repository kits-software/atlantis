# Formal textual discriminator: unitary western source versus composite

## Decision

The reviewed pre-Platonic western witnesses do **not** support a unitary
Gades-Tartessos-Lixus dossier behind Plato's diagnostic Atlantis bundle.
Gades, Tartessos, Lixus, Erytheia, Atlas, western wealth, and outer-Ocean
geography remain the strongest independently attested western substrate, but
no secure western witness joins those low-specificity features to any of the
five high-specificity claims.

A predeclared four-family Greek composite remains the strongest inherited-
material model in the current controls. It covers 9 of 10 features exactly and
all 10 when structural analogues are admitted. That result does **not** reject
the literary null: the controls were resemblance-selected, manually coded,
and inspected before this calculation.

## Reproduction audit

The existing scans use PerseusDL `canonical-greekLit` at immutable commit
[`91595f89e15b4d3000cd93efcf8990720c8be2b9`](https://github.com/PerseusDL/canonical-greekLit/tree/91595f89e15b4d3000cd93efcf8990720c8be2b9).
Both committed results reproduced bit for bit:

| Scan | Size | Reproduced SHA-256 |
|---|---:|---|
| English translations | 62 works; 1,346,309 words | `f6e4869c1cb29c6acee0c7848d6712826c268bc8a9d1eedaad1f111fca784602` |
| Greek originals | 62 works; 891,370 tokens | `ce827698f31d1c8c22f9753de33cbe99eaa5e68f85a150c562ec9cde18fc8522` |

A conservative sensitivity removed all Isocrates because his date sits close
to Plato. It retained 46 works, 834,264 Greek tokens, and 1,260,351 English
words. The important zero results survived:

- western engineered center plus catastrophe: `0`;
- western engineered center plus erasure: `0`;
- western maritime polity plus war plus catastrophe in Greek: `0`;
- Egypt plus west plus engineered center: `0`; and
- the full nine-module lexical bundle: `0`.

This shows that the rare-join result is not an Isocratean dating artifact.
Lexical windows remain an exploratory screen, not proof of dependence.

## Unitary-western test

The deterministic pilot reads the existing
[transmission matrix](pre-platonic-transmission-matrix.json) without changing
its codes.

On 12 December the [papyrus comparison](western-name-audit.md) removed
one editorial title from the count. The nine qualifying passage groups
come from five author traditions, including five groups from Herodotus.
The later-added Pindar passage stays separate. Reinstating the old title
credit changes only the sample size. Across the nine groups:

- the maximum in one witness is `3/10` features;
- the maximum high-specificity count in one witness is `0/5`; and
- their complete union covers only Atlas/Atlantic naming, outer Ocean or
  Pillars, a western island, Gadeira-Tartessos-Lixus geography, and western
  wealth/metals/elephants/plain.

The five missing high-specificity features are:

1. naval polity or empire;
2. engineered ring-capital;
3. war against primordial Athens;
4. Egyptian custody/transmission through Solon; and
5. sudden submergence or disappearance.

Adding the date-uncertain Greek redaction of Hanno supplies only the naval-
polity feature. It does not supply the rings, Athenian war, Egyptian chain, or
disappearance. Hanno therefore cannot rescue a unitary western model.

## Predeclared composite test

The named four-family composite is:

1. Homeric Phaeacia;
2. Herodotean Ecbatana;
3. Persian-War memory; and
4. Thucydidean Orobiae-Atalante.

Using `exact = 1`, `structural similarity = 0.5`, and
`uncertain/negative = 0`, it scores:

| Measure | Result |
|---|---:|
| Exact union | `9/10` |
| Exact or structural union | `10/10` |
| Weighted union | `9.5/10` |
| Only non-exact feature | disappearance of inhabited land or city |

Leave-one-family-out weighted scores are `8.0` without Phaeacia, `8.5`
without Ecbatana, `7.0` without Persian-War memory, and `8.0` without
Orobiae-Atalante. The Persian-War plot contributes the most irreplaceable
structure; Ecbatana uniquely supplies the exact ring-capital code; Thucydides
supplies the exact earthquake-marine-inundation process.

## Null comparison

All 126 four-item subsets of the nine secure matched controls were enumerated.
Six tie the named composite's `9/10` exact coverage, four tie its `9.5/10`
weighted coverage, and 19 reach `10/10` when structural similarities are
allowed.

After requiring four distinct source-family blocks, the named composite ties
three of 40 subsets on exact and weighted coverage. The descriptive tail
fraction is `0.075`.

That is **not a p-value**. The pool was selected for resemblance, the features
were manually coded, and the named composite was known in advance. Exact full
coverage requires five controls, while structural coverage can be obtained
from three. Motif union is therefore too permissive to distinguish deliberate
source combination from Plato composing with generally available material.

## Strongest next test

The target, witness units, controls, and
[relation-level protocol](textual-relation-protocol.md) are now frozen. Its ten
groups code typed relations, shared actors, and temporal or causal order rather
than nearby words. The fixed ontology distinguishes:

```text
POLITY located-beyond PILLARS
CAPITAL has-alternating LAND_WATER_RINGS
POLITY maintains SHIPYARDS_HARBORS_AND_SHIPPING
POLITY attempts-enslavement-of GREEK_REGION
ATHENS preserves GREEK_FREEDOM
EARTHQUAKES cause-sinking-of ISLAND
ISLAND_SUBMERGENCE produces IMPASSABLE_MUD_BARRIER
ZEUS intends CHASTISEMENT
ZEUS assembles GODS
```

The hard-negative set prevents unexpressed relations from being smuggled into
the target: moral decline does not cause submergence in the surviving dialogue,
Zeus does not execute punishment, and no divine council decision or Zeus speech
survives. The packets, packet order, and pass-specific response schemas are now
sealed. The next gate is qualified two-reviewer Greek span, lexeme, morphology,
residue, and recognizability review, followed by disjoint delivery seals and
relation, coreference, and temporal-causal coding. Same-model AI passes remain
instrument checks, not independent coders; qualified Greek-competent human or
genuinely independent validation is required for a confirmatory result. Report
origin-family accounting, blocked matched calibration, and delete-one-author
sensitivity without calling the latter a holdout.

Pre-register these decisions:

- advance a unitary western model only if one secure western family joins
  western geography to at least three high-specificity relations concerning
  the same polity/event and exceeds matched western controls;
- advance the composite formally only if its relation/sequence score exceeds
  the predeclared blocked matched calibration, remains robust under
  delete-one-author sensitivity, and survives independent validation; and
- retain the literary/null model if relation, coreference, causal-order, and
  source-family penalties remove the composite's advantage.

## Frontier effect

- **Unitary western historical dossier:** strongly demoted.
- **Gades-Tartessos-Lixus:** retained as geographic and wealth substrate, not
  Atlantis.
- **Broader Greek composite:** leading inherited-material model.
- **Literary construction/null:** not rejected.
- **Atlantis:** not found.

Run:

```bash
/usr/bin/python3 scripts/run_formal_textual_pilot.py
```

The generated [machine-readable result](formal-textual-discriminator.json)
preserves every scored subset summary and witness-level count.

**Goal status:** active.  
**Fieldwork authorized:** no.
