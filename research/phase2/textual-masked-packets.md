# Masked textual coding packets

## Decision

Greek candidate and control texts have been extracted from the frozen witness
units, explicit capitalized entities have been replaced with neutral local IDs,
and each coding pass has an independently randomized packet order. The hidden
source crosswalk and order seed are stored separately. Manual leakage review is
still required. Canonical Greek remains source-searchable, so coding is not yet
authorized and the design must never be described as fully source-blind.
The full JSON is an assembly artifact, not a coder delivery: relation,
coreference, and temporal-causal passes require disjoint coder cohorts.

## Counts and automatic audit

- Relation packets: 49
- Coreference packets: 25
- Temporal-causal packets: 25
- Automatic audit: `pass` with 0 findings
- Greek-root diagnostics for manual review: 47
- Order-seed SHA-256: `e66f243d480cbef54b3f5b6d5651b2ea243fff0fc28f78684ed0952d69bfd8d7`
- Public-packet canonical SHA-256: `d632535edfffb107ee6f71b917717839cac9734007d956f620cf3a4d6896b1ae`

Relation packets contain one frozen witness unit. Coreference and temporal-
causal packets join only units already assigned to the same frozen witness
bundle, in source order, with an explicit neutral panel boundary. Continuity is
not assumed; aliases never establish identity across a boundary.

## Leakage boundary

The automatic audit checks for explicit metadata, source labels, and unmasked
capitalized Greek tokens. Root scanning also retains diagnostic matches for
manual judgment because mechanically masking substrings would erase unrelated
verbs and nouns. It cannot hide dialect, famous wording, plot order, rare
motifs, or passage length. Every coder must therefore record an author/work
guess and confidence after coding. Recognition is reported as leakage and never
treated as expertise or independent confirmation.
The common ontology also reveals that Atlantis-like relations are being tested;
it prevents packet-role leakage but cannot prevent target-story priming.

## Remaining gate

An auditor who will not serve as a metadata-masked coder must inspect the packets
and hidden mask map for over-masking, missed aliases, identity cues, broken
coreference, and packet-length leakage. Only after that review is recorded may
the packet status advance to coding-ready.

**Goal status:** active. These packets identify neither Atlantis nor its source
complex.
