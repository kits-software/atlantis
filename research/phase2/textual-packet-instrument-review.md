# Adversarial review of the textual packet instrument

## Decision

**Not coding-ready.** The current build is an honest metadata-masked,
source-searchable assembly with an automatic gate, not a blinded coder packet.
No relation, coreference, or temporal-causal coding is authorized yet.

The structural checks pass: the 49/25/25 packet inventory is exact, no Plato
target text is delivered, source order and hidden/public hashes reconcile,
automatic occurrence identifiers do not pre-solve coreference, speaker labels
are neutralized, and disjoint coder cohorts are required for the three passes.

## Why the gate remains closed

Capitalization is not a Greek named-entity parser. Lowercase proper and ethnic
forms can remain, while sentence-initial common words can be over-masked. The
conservative rebuild now gives every occurrence its own lexical alias; this
prevents invented identity, but it also removes repeated-lexeme and inflectional
evidence needed for some relation and coreference decisions. A complete,
two-reviewer span/lemma/morphology map is therefore a real requirement, not a
cosmetic review.

The output side is now sealed with pass-specific JSON Schemas for relation
arguments and statuses, coreference clusters, event mentions, temporal/causal
edges, and evidence spans. Text is NFC and spans use zero-based, half-open
Unicode code-point indices with exact quote agreement. A validator and five
focused tests enforce the contract. Recognition choices remain opaque until the
coding payload is locked. This closes the former output-schema and span-
convention defects; it does not authorize coding. Long purposive controls must
still be a declared sensitivity batch because their length leaks role.

Canonical Greek is intrinsically recognizable. A direct five-token retrieval
attack recovered all 49 atomic relation passages from the frozen corpus as the
top match. The method may be called **metadata-masked and recognition-monitored**;
it may not be called source-blind. The broad ontology also reveals that an
Atlantis-like relation package is being tested.

## Exact next gate

1. Two qualified reviewers independently mark all proper names, toponyms,
   ethnonyms/demonyms, patronymics, divine names/epithets, and speaker surfaces.
2. They adjudicate the 47 automatic root diagnostics across 36 packets and
   approve stable lexeme aliases plus case/number/gender without supplying
   entity clusters.
3. Materialize separate, hash-bound deliveries for disjoint coder cohorts,
   keeping long purposive controls in a declared sensitivity batch.
4. Collect author, work, exact-unit, role, exposure, confidence, and recognition
   channel diagnostics immediately after each packet.

Nine local regression tests cover one-branch TEI choice handling,
deletion/lacuna behavior, unique occurrence aliases, source-order bundle
sorting, all three response shapes, exact span slices, reference integrity,
abstention, and fail-closed fields. Those tests validate mechanics and contracts,
not the missing manual Greek map.

These checks are same-model instrument reviews by agents already exposed to the
source crosswalk. They do not count as independent coding or corroboration.

**Goal status:** active. Atlantis has not been found.
