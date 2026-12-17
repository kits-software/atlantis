# Qualified Ancient Greek review handoff

## Decision

The next highest-information test is the already frozen Ancient Greek
relation experiment, not another automated corpus scan. It is the only ready
lane that directly tests whether the named inherited-material composite
outperforms the literary-construction null after actors, relations, and order
are coded independently.

This handoff does not authorize coding. It defines a fail-closed human gate.
The combined assembly remains metadata-masked, source-searchable, and unsuitable
for direct coder delivery.

## Independence contract

Recruit two qualified Ancient Greek reviewers who:

- can adjudicate proper names, ethnonyms, demonyms, patronymics, divine
  epithets, morphology, and discourse-level reference in the frozen dialects;
- have not seen the hidden source crosswalk, score key, packet roles, expected
  answers, or this project's preferred composite;
- work independently before reconciliation;
- do not serve as relation, coreference, or temporal-causal coders later; and
- disclose prior familiarity with the passages and any repository search.

The study cannot be honestly source-blind: all 49 atomic Greek passages are
recoverable from the frozen corpus. Reviewers and later coders must not search
the corpus during their assigned work, while post-task source and role
recognition remain mandatory diagnostics.

## Frozen inputs

| Artifact | SHA-256 |
|---|---|
| `textual-witness-freeze.json` | `b8fabc668ebc64b351660f94e34eb8422e681bf061949391b4abd176059bbbeb` |
| `textual-relation-protocol.json` | `648b587e1f5e7f002923fad3d3fb60ac8c55e5df8abf8f696b48ad88b765f94c` |
| `textual-masked-packets.json` | `9db1305b50ab5e5110c13f8c0794e8aeb88e5d569403557f19d1ca71980be505` |
| `textual-coder-response-contract.json` | `580b2355f4882be6da1f5152d2b413bca889ceeba5dfeea875383e7e2a46b72c` |
| packet generator | `d010bbd0b2552551d7324dff395589805a3c8c07621c1a2c9d4c71a6e7dce8bd` |
| `qualified-greek-review-schema.json` | `10f245def6d173467c29dc60ce95e5265174bedf2fdbeae2a1f1f5874cb1c8e0` |
| `qualified-greek-review-packets.json` | `d0b86f28254e437256812c8ca8c2e231685c0cf21d154a9351f6c1ff1766cd2f` |

Any changed hash creates a new instrument version and requires a fresh review.

## Required reviewer outputs

Each reviewer must receive a reviewer-only occurrence file derived from the
hidden seal. It may expose packet ID, original NFC Greek, original text hash,
and `mentionId → original surface` for the relation pass only. It must omit
author, work, citation, role, origin family, bundle, score key, and source path.
Its hash is added to the reviewer response before commissioning. Reviewers
must return one JSON object conforming to
`qualified-greek-review-schema.json`; the response covers all 49 atomic
relation packets and every automatically masked occurrence.

For each packet, record:

1. every identity-bearing span in the frozen source text, including lowercase
   and multi-token forms;
2. the stable lexeme identifier and surface morphology of every approved
   masked occurrence, without assigning entity or coreference clusters;
3. every remaining diagnostic residue, classified as identity leak, ordinary
   language/false positive, uncertain, or source-recognition cue;
4. whether masking preserves enough case, number, gender, and syntax for later
   relation and coreference coding;
5. a recognizability judgment and reasons; and
6. `approve`, `reject`, or `uncertain`, with a repair note where needed.

Offsets are zero-based, half-open Unicode code-point indices into each
reviewer-only packet's `originalText`, normalized to Unicode NFC. Every quote
must equal the indexed text exactly.

## Non-compensatory gates

The instrument may advance only when all of these are true:

- `P0-MANUAL-SPAN-MAP`: both reviewers cover all 49 packets, reconcile every
  identity-bearing occurrence, and leave no unresolved identity span;
- `P0-LEXEME-MORPHOLOGY`: stable lexeme and morphology annotations preserve
  necessary grammar without supplying entity clusters;
- `P1-RESIDUE-LEDGER`: all 17 diagnostics on the 49 atomic relation packets
  and all reviewer-added residues receive reconciled classifications; the 47
  repeated diagnostics across all three pass views must regenerate from that
  reconciled atomic map;
- recognizability remains measured and reported rather than described as
  blindness; and
- both reviewers approve the reconciled instrument.

A failed or unresolved gate stops the experiment. It says the instrument is
invalid; it says nothing about Atlantis, borrowing, or the literary null.

## Work allowed after approval

Only after the human gate passes may automation:

1. apply the reconciled occurrence map to a new packet version;
2. run the existing packet and response-contract tests;
3. materialize separate, hash-bound relation, coreference, and
   temporal-causal deliveries for disjoint coder cohorts;
4. place long purposive controls in a declared length-sensitivity batch; and
5. lock each coding payload before collecting recognition diagnostics.

The named-composite comparison must remain source-family blocked. A robust
within-freeze advantage would conditionally support that composite over the
declared controls. A tie, loss, or sensitivity collapse would demote the named
composite and relatively strengthen literary construction. Recognition that
predicts coding makes the result leakage-confounded. No result establishes
borrowing, Plato's access, historical truth, a geographic location, or
Atlantis.

**Status:** protocol and reviewer-only occurrence file ready; both qualified
human reviews and their reconciliation remain unperformed.
**Goal status:** active.
