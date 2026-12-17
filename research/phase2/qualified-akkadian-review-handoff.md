# Qualified Akkadian three-lock review handoff

## Status and purpose

This is a prepared human-review instrument, not a review result. No qualified
Akkadian reviewer has used it. It tests whether six RINAP comparator passages
have been classified correctly at source-language level and whether the
proposed cross-text relationships survive physical-exemplar and composition
review. It cannot locate Atlantis, prove that a narrated event happened, or
establish Plato's access, borrowing, or transmission.

The design is metadata-masked, not blind. Rulers, places, formulae, and unusual
passages can be recognized. Recognition is therefore measured at every lock
and treated as a confound diagnostic.

## Frozen files

| Delivery | SHA-256 | Handling |
|---|---|---|
| `qualified-akkadian-source-packets.json` | `455b9803622428d96f99a6849beabb87dcbab7e3652daa55e128dc1c010bc419` | Release first; Akkadian surface only |
| `qualified-akkadian-translation-packets.json` | `c6814ddb404e48a2672f5ce9b9329c7124c71dcdd037bc1aeb6a8d199322b9ea` | Withhold until both source-only responses lock |
| `qualified-akkadian-lineage-cards.json` | `8fbfade7e58631a9d45f4a0e8d145b46a9255c0734ad646ac1f1623635abd5ed` | Withhold until both translation comparisons lock |
| `qualified-akkadian-lineage-control-key.json` | `97aa1029781d6d468bf58991186f5ea51abd9992c27293bc2e7ef96c296efd79` | Withhold until both lineage responses lock |
| `qualified-akkadian-review-schema.json` | `8488e2c179be380d3722224416a1eed75dbfe4bdfd9e4db67db31fb427b77293` | Give to reviewers at all stages |
| packet generator | `a0c5e04fa1c091f6d49f7a405480f153b85dc4b685bcc37586182488817a8a44` | Freeze with the instrument; do not regenerate after review starts |

Hash verification is necessary but not sufficient. The administrator must put
the four staged data files in separate access-controlled locations. Giving a
reviewer the repository or a folder containing later files invalidates the
independence break even if the reviewer says that they did not open them.

## Reviewer requirements

Use two qualified reviewers who work independently through all initial
responses. Both need advanced Akkadian competence and experience with
Neo-Assyrian royal inscriptions. At least one must have demonstrable experience
with textual criticism, composition, recensions, and physical-exemplar
genealogy. A RINAP editor may clarify an edition, but participation by an editor
does not create an independent evidence origin.

Reviewers must disclose prior familiarity, conflicts with the editorial teams,
all lexica or external resources consulted, and the first moment at which each
passage was recognized. They may not search packet strings, Q identifiers, this
repository, or the current audit interpretation. They may not later code the
expanded ORACC relation search.

## Lock 1: source-language reading

Give each reviewer only the source packet, schema, validator instructions, and
an empty response template. The official English, source identity, date,
citation, object, exemplars, URLs, existing comparator labels, and expected
mechanisms remain unavailable.

For every opaque packet, require:

1. independent clause segmentation and translation;
2. exact evidence lines and quotes;
3. material lemmata and morphology;
4. grammatical agents, patients, places, and event sequence;
5. separately coded proximate mechanism, intentionality, physicality, divine
   causal frame, and water role;
6. damage, restoration, and composite-edition sensitivity;
7. a recognition report and a genuine abstention path.

The historical truth of royal rhetoric is not adjudicable from grammar alone.
The response contract therefore does not offer a `historical_event_confirmed`
choice.

When both responses are final, record their byte-exact SHA-256 values and a
timestamp. Do not reconcile them and do not allow edits after translation
release.

## Lock 2: published-translation comparison

After both first-stage hashes lock, release the translation packet. For every
packet, each reviewer compares the published English against their immutable
source-language analysis. Added or omitted agency, changed mechanism,
intentionality, physicality, event order, certainty, and hidden restoration
must be recorded explicitly. Any revised judgment is a new comparison-stage
field; the earlier response remains unchanged.

Record and hash both comparison responses before releasing source identities.

## Lock 3: composition and exemplar lineage

Release the lineage cards only after the second lock. Reviewers distinguish:

- the edited ORACC Q-composite;
- the ancient composition and any recension;
- every physical object or fragment represented by the exemplar list;
- event, composition, copy, and object dates;
- reconstructed readings and parallel editions;
- shared ruler, royal program, formula, editor, archive, and digital
  distribution lineage.

All fifteen unordered pairs among the six comparators must be assessed. Event
identity uses non-compensatory gates for polity/place, chronology, actors,
sequence, physical mechanism, composition history, and exemplar relation.
`Same historical event` never entails `direct literary dependence`.

The two extra control pairs have opaque control IDs. Their committed key is not
released until both lineage responses lock. Failure to recover the known
parallel or to reject the unrelated pair invalidates strong lineage inferences.

## Reconciliation

Keep the two complete response chains separate through initial analysis. A
third qualified adjudicator may reconcile exact disagreements only after all
locks. Reconciliation must preserve unresolved disagreements and the original
responses; it is not a majority vote. If either reviewer saw a later-stage file
early, searched an excerpt, cannot support material morphology, or fails the
controls, mark the affected packet or stage invalid rather than repairing it.

## Passage-boundary safeguards

- Q003333 ends at ii 9a. The packet excludes `ia-a-ti`, which begins ii 9b even
  though both halves share the same numeric TEI line reference.
- Q003478 includes the singleton line 75, the causal bridge between flood
  damage and river diversion.
- Q004028 separates 50b-54a, 54b-57a, and 57b-60 as three sentence units. This
  prevents proximity from manufacturing a Babylon-demolition/Nineveh-stela
  custody join.
- Q003702 ends at vi 41; vi 42 begins the unrelated Teumman-head episode.
- Q006555 runs through vi 42 so that the final sentence is not clipped at line
  40.

## Interpretation boundary

A valid review may confirm, demote, or overturn the semantic classification of
the six passages. It may support or remove the proposed Babylon
destruction/divine-flood transformation as a historically compatible
relationship, and it may strengthen or weaken these passages as false-join
controls. A genuinely missed same-polity, same-event relation would reopen the
bounded RINAP interpretation under a new preregistration.

It cannot identify Atlantis, establish source transmission to Plato, convert
royal narrative into physical-event proof, turn reviewer agreement into an
independent historical origin family, or extend a six-passage result to the
wider Near East.

## Mechanical verification

Run `python3 scripts/validate_qualified_akkadian_review.py` to verify the frozen
artifacts. Validate a response with `--input`. Locks 2 and 3 also require
`--prior-response` pointing to the same reviewer's exact preceding response.
The validator checks schema, hashes, inventories, evidence quotes, line and
translation references, pair coverage, control coverage, and lock timing. It
does not judge Akkadian or textual history.
