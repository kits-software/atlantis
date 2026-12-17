# Frozen Plato target for relation coding

## Decision

The target side of the planned relation test is now frozen. The current
PerseusDL snapshot contains Greek and English TEI editions of both *Timaeus*
and *Critias*, so the test no longer needs to reconstruct Plato's target graph
from secondary summaries.

This is a provenance advance, not a literary result. Candidate and control
passages and the relation protocol are now frozen in separate seals; masked
coding packets are not yet sealed, and no coding has begun.

## Source snapshot

- Repository: [PerseusDL canonical Greek literature](https://github.com/PerseusDL/canonical-greekLit)
- Commit: `790c84289edbdbe289dd7b752bfea29f0af4299d`
- Repository licence: CC BY-SA 4.0 in `license.md`
- *Timaeus* CTS work: `urn:cts:greekLit:tlg0059.tlg031`
- *Critias* CTS work: `urn:cts:greekLit:tlg0059.tlg032`
- Greek edition: John Burnet, *Platonis Opera* IV, 1905, Perseus `grc2`
- English coding aid: R. G. Bury, *Plato in Twelve Volumes* 9, 1929,
  Perseus `eng2`

The sparse local checkout contains only the two work directories and
repository metadata. The [machine-readable seal](plato-target-freeze.json)
records the repository commit, whole-file SHA-256 hashes, exact Stephanus
ranges, section labels, word counts, and normalized-text hashes for both
languages. The [freeze script](../../scripts/freeze_plato_target.py) refuses
to regenerate the artifact if the checkout commit drifts.

## Frozen target passages

### *Timaeus* `20d–26e`

- `20d–23e`: transmission and Egyptian-record frame;
- `24a–24d`: promised consultation of Solon's writings and Egyptian–Athenian
  institutional analogies; frozen as zero-weight report/context rather than a
  scored Atlantis relation;
- `24e–25d`: Atlantic geography, imperial attack, Athenian defence,
  earthquake, flood, and disappearance; and
- `25e–26e`: recollection and explicit adaptation of Socrates' designed city
  to the received story.

### *Critias* `108e–121c`

- `108e–113b`: narrative handoff, ancient Athens, and divine partition;
- `113c–115b`: island dynasty and territorial rule;
- `115c–117d`: capital geometry, water works, and materials;
- `117e–119b`: plain, infrastructure, and military resources; and
- `119c–121c`: law, governance, moral decline, and divine deliberation.

The fragments do not overlap. Their boundaries were chosen before relation
coding and are hash-bound in both languages.

The machine-readable seal also contains overlapping, exact relation anchors
for the ten fixed score groups. Those anchors deliberately overlap when one
passage supplies more than one required conjunct; duplicate retellings carry
zero weight so overlap cannot manufacture extra evidence.

## Epistemic consequences

1. The Greek text is the language authority; the English translation is a
   coding aid and masking source.
2. *Critias* ends with the gods assembled for Zeus to speak. It supports
   `moral decline precedes divine deliberation`, not a narrated
   `moral decline causes submergence` relation.
3. The war and physical disappearance are narrated together in *Timaeus*
   `24e–25d`; temporal proximity alone does not prove a moral causal chain.
4. Freezing the target prevents later target-edge tuning, but it does not cure
   post-selection of Phaeacia, Ecbatana, Persian-war, or inundation witnesses.
5. The witness freeze splits every textual witness by author, work, exact CTS
   range, and origin family. Aeschylean and Herodotean Persian-War passages are
   separate witnesses, while Thucydides' Atalante-status and inundation blocks
   remain one origin family rather than two independent votes.

**Goal status:** active. Atlantis is not identified by this source freeze.
