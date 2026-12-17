# Pre-Platonic Greek-original concordance review

## Purpose

The English background scan could be distorted by translation vocabulary and
editorial wording. This second concordance repeats the rare-join test on the
Greek editions in the same PerseusDL corpus snapshot.

It is accent-insensitive stem matching, not lemmatized semantic coding. Its
purpose is to find passages for human review and test whether the English
diagnostic absences disappear in the source language.

## Corpus and method

- Repository commit:
  `91595f89e15b4d3000cd93efcf8990720c8be2b9`
- Works: 62
- Authors: Homer, Hesiod, Pindar, Aeschylus, Sophocles, Euripides, Herodotus,
  Thucydides, and Isocrates
- Isocrates: works 1–16 only
- Greek tokens after note removal: 891,370
- Windows: 250 tokens with 125-token stride
- Modules: the same nine conceptual families as the English scan

The [Greek concordance script](../../scripts/scan_preplatonic_greek_concordance.py)
records its stem rules. The
[machine-readable result](preplatonic-greek-concordance.json) records counts,
evidence forms, excerpts, and the exact corpus commit.

## Automatic result

| Measure | Result |
|---|---:|
| Windows with at least three modules | 254 |
| Three-module windows | 230 |
| Four-module windows | 22 |
| Five-module windows | 1 |
| Six-module windows | 1 |
| Seven- to nine-module windows | 0 |
| Engineered center + west | 6 |
| Engineered center + west + catastrophe | 0 |
| Engineered center + west + erased place | 0 |
| Western maritime polity + Greek war + catastrophe | 0 |
| Egypt + west + engineered center | 0 |
| Full nine-module bundle | 0 |

The two diagnostic English absences therefore survive the language change: no
Greek window joins western engineered-center language to catastrophe or
erasure, and none joins the Egyptian archive frame to both west and engineered
center.

## Manual review of the two maxima

### Thucydides 5.111–114 — six modules

The highest-scoring window is the end of the Melian Dialogue and the beginning
of the siege:

- Melos has been inhabited for 700 years and defends its freedom;
- the Athenians demand submission;
- the Melians ask them to “withdraw” (`ἀναχωρῆσαι`) from their land;
- the Athenians call hoped-for things “unseen” (`ἀφανῆ`); and
- after talks fail, they wall the Melians in “in a circle”
  (`περιετείχισαν κύκλῳ`).

The algorithm falsely converts “withdraw” near an ordinary sea term into water
catastrophe and “unseen” into physical erasure. Nothing sinks.

The passage is nevertheless a valuable **reversal control**: an island city,
imperial Athens, freedom, encirclement, siege, and eventual civic destruction
occur together, but historical Athens is the aggressor. Plato's Atlantis war
reverses those moral roles and replaces military destruction with geological
disappearance.

### Thucydides 3.18–19 — five modules

Athens walls Mytilene in a circle, blockades it by land and sea, and sends
money-collecting ships to finance the siege. The lexical conjunction is real,
but it is siege infrastructure and imperial finance. No western geography,
marine catastrophe, or physically erased city occurs.

## Manual review of all six center + west hits

None is a western ring-capital:

1. Euripides' *Ion* places Atlas genealogy near a circular infant basket and
   Athens.
2. Two overlapping *Orestes* windows say Ocean circles the earth near a lament
   for Troy.
3. *Iliad* 18 describes Ocean and two crafted cities on the circular Shield of
   Achilles.
4. Herodotus 1.202–203 places people sitting in a circle near the first
   surviving Greek use of “Atlantic” sea.
5. Herodotus 4.36 mocks maps that draw Ocean around a lathe-circular earth.

Cosmic circles, performance blocking, containers, and military encirclement
are not engineered concentric water-and-land capitals.

## Decision

The Greek concordance corroborates the English scan's rare-join result without
turning lexical absence into proof:

- the complete Atlantis conjunction remains unattested outside Plato in the
  reviewed corpus;
- all maxima fail as literal reports after reading the syntax and referents;
- the western circle hits are demonstrably non-urban; and
- the Melian Dialogue is promoted as a reversal control for the war's moral
  architecture, not as a place candidate.

This narrows the composite-source model. Plato's construction is better
explained as a deliberate reassembly and inversion of available structures
than as a hidden transcription of one independently attested city.

## Limits and next discriminator

- The stems are hand-built and neither lemmatized nor exhaustive.
- Homographs and inflectional ambiguity remain.
- Overlapping windows and unequal work lengths preclude a p-value.
- The corpus is substantial but not the complete surviving pre-Platonic
  record.
- Manual review followed lexical retrieval and was not blinded.

The next textual discriminator is metadata-masked, recognition-monitored
relation-level coding of matched Greek passages, including randomly sampled
windows, using predeclared roles:
actor, polity, geography, built form, conflict direction, mechanism, outcome,
and moral sequence.

## Primary sources

- Thucydides,
  [3.18–19](https://scaife.perseus.org/reader/urn:cts:greekLit:tlg0003.tlg001.perseus-eng6:3.18-3.19/)
  and
  [5.111–114](https://scaife.perseus.org/reader/urn:cts:greekLit:tlg0003.tlg001.perseus-eng6:5.111-5.114/).
- Homer,
  [*Iliad* 18.478–608](https://www.perseus.tufts.edu/hopper/text?doc=Perseus:text:1999.01.0134:book=18).
- Herodotus,
  [1.202–203](https://www.perseus.tufts.edu/hopper/text?doc=Perseus:text:1999.01.0126:book=1)
  and
  [4.36](https://www.perseus.tufts.edu/hopper/text?doc=Perseus:text:1999.01.0126:book=4).
- Euripides,
  [*Ion*](https://scaife.perseus.org/reader/urn:cts:greekLit:tlg0006.tlg010.perseus-eng2/)
  and
  [*Orestes*](https://scaife.perseus.org/reader/urn:cts:greekLit:tlg0006.tlg016.perseus-eng2/).

**Goal status:** active.
