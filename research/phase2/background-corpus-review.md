# Controlled pre-Platonic background-corpus review

## Question

Do the proposed Phaeacia, Ecbatana, Persian-War, and
earthquake–inundation parallels form a combination that is unusual in a
pre-Platonic Greek background corpus, or are they ordinary keyword overlap?

This test cannot prove that Plato borrowed from a source. It tests the weaker
and necessary proposition that the proposed source families are more coherent
than arbitrary passages returned by the same search rules.

## Reproducible corpus

The scan used the PerseusDL `canonical-greekLit` repository at commit
`91595f89e15b4d3000cd93efcf8990720c8be2b9`. One preferred English edition was
selected deterministically for 62 works by Homer, Hesiod, Pindar, Aeschylus,
Sophocles, Euripides, Herodotus, Thucydides, and Isocrates.

Only Isocratean works 1–16 were admitted. This excludes later speeches that
postdate the likely composition of the *Timaeus* and *Critias*. The selected
translations contain 1,346,309 words after editorial notes and bibliographic
elements are excluded.

The script examines overlapping 250-word windows at a 125-word stride. Nine
lexical modules approximate:

1. maritime polity;
2. engineered center;
3. imperial war;
4. Athens as saviour;
5. water catastrophe;
6. erased place;
7. moral judgment;
8. western geography; and
9. Egyptian archive.

The [scan script](../../scripts/scan_preplatonic_corpus.py) and
[machine-readable result](background-corpus-scan.json) record the corpus
selection, patterns, counts, evidence terms, excerpts, and immutable corpus
commit.

## Automatic result

| Measure | Result |
|---|---:|
| Eligible works | 62 |
| Translation words | 1,346,309 |
| Windows with at least three modules | 303 |
| Three-module windows | 257 |
| Four-module windows | 43 |
| Five-module windows | 3 |
| Windows with six to nine modules | 0 |
| Engineered center + west | 1 |
| Engineered center + west + catastrophe | 0 |
| Engineered center + west + erased place | 0 |
| Egypt + west + engineered center | 0 |
| Full nine-module lexical bundle | 0 |

Raw co-occurrence is common. The discriminating result lies in the rare joins:
no window combines a western engineered center with catastrophe or erasure,
and no window joins the Egyptian frame, west, and engineered center.

## Manual adjudication of every maximum

The three five-module windows were read in context rather than accepted as
semantic matches.

| Passage | Why the machine scored it | Manual decision |
|---|---|---|
| Pindar, *Isthmian* 4, offset 1,500 | sea/Poseidon, bronze, war, Athens, arrogance/gods, Pillars of Heracles | **Separated motifs.** The passage genuinely joins a western limit, Poseidon language, and martial praise, but the “shaker” is an epithet and the war deaths are not a marine catastrophe. No city, empire, or erasure occurs. |
| Thucydides 1.98–101, offset 31,125 | Athenian empire, Persian invasion, sea, river, “carried away,” city, freedom | **Historical but non-catastrophic.** “Carried away” means deported captives; the water terms name ordinary geography. This is evidence for the Athens/empire/war module, not a drowned city. |
| Thucydides 1.112–113, offset 33,875 | Athenians, war, sea-and-land victory, “delivered,” return, city, “carried away” | **Historical but non-catastrophic.** “Returned” describes a fleet and “carried away” again describes captives. The apparent water disaster is lexical noise. |

The single engineered-center + western-geography hit is also a false join.
Herodotus 1.163 places Tartessos and Arganthonios in the same 250-word window
as the circuit wall of **Phocaea**. The wall is not a Tartessian ring-city.

## Strongest coherent sub-bundle

Aeschylus' *Persians* at offset 3,000 scored only three lexical modules, yet it
is structurally more important than any five-module window. Its messenger
sequence coherently joins:

- an overwhelmingly large imperial fleet;
- Athens still standing;
- Greek resistance;
- the destruction of the invading host; and
- divine framing of imperial overreach.

Its “circle” is a military encirclement, not urban geometry, and no island or
city sinks. This independently supports the Persian-War source family as
Plato's closest pre-existing plot architecture while rejecting it as a literal
Atlantis report.

## Decision

The controlled scan strengthens, but does not complete, the composite-source
finding:

- arbitrary lexical windows can imitate three to five Atlantis modules;
- semantic review eliminates every maximum-scoring automatic hit;
- the best coherent controls remain the same separated source families
  identified before the scan; and
- Plato remains the first reviewed witness to combine the western polity,
  engineered capital, Athens war, moral fall, and physical disappearance.

This is evidence against naive single-motif location matching. It is not a
formal probability estimate and does not prove direct literary dependence.

## Limitations and reversal test

- English translations alter vocabulary and can include editorial notes.
- Overlapping windows are not statistically independent.
- Long works contribute more windows than short works.
- The author sample is broad but not the complete surviving Greek corpus.
- Keyword rules measure proximity, not narrative relations or Greek semantics.
- The comparison is exploratory and was not preregistered.

The conclusion should be reversed or weakened if metadata-masked, recognition-
monitored independent semantic coding of the Greek originals finds a pre-
Platonic passage that coherently joins the
western polity, engineered center, Athens war, and marine erasure, or if a
matched random-corpus model shows that the proposed structural source families
are no more coherent than ordinary controls.

## Sources

- PerseusDL,
  [`canonical-greekLit`](https://github.com/PerseusDL/canonical-greekLit),
  corpus snapshot at the commit recorded above.
- PerseusDL, [archived canonical Greek literature
  release](https://doi.org/10.5281/zenodo.20497122).
- Aeschylus, [*Persians*](https://www.perseus.tufts.edu/hopper/text?doc=Perseus:text:1999.01.0012).
- Herodotus,
  [1.163](https://www.perseus.tufts.edu/hopper/text?doc=Perseus:text:1999.01.0126:book=1).
- Pindar,
  [*Isthmian* 4](https://scaife.perseus.org/reader/urn:cts:greekLit:tlg0033.tlg004.perseus-eng2:4/).
- Thucydides,
  [1.98–113](https://www.perseus.tufts.edu/hopper/text?doc=Perseus:text:1999.01.0200:book=1).

**Goal status:** active.
