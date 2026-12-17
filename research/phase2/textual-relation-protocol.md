# Sealed textual relation protocol

## Decision

The target ontology and scoring rules are fixed before candidate/control
coding. The seal corrects modality, report status, coreference, temporal
order, and causal overreach. This protocol alone does not authorize coding;
generated packets must also pass manual leakage and recognizability gates.

Ontology SHA-256: `7cfaa9d9cab96a95dea4e3bc43305a90d3a62868cc9a5fea96824ce59e36abcb`

## Score-bearing groups

| Group | Exact target anchors | Governing limit |
|---|---|---|
| `B01_TRANSMISSION` | T 20d-23e, T 25d-26c, C 113a-113b | No physical Egyptian document handoff to Solon is expressed. |
| `B02_OUTER_GEOGRAPHY` | T 24e-25a | This is narrative geography, not an externally verified map position. |
| `B03_IMPERIAL_ASSAULT` | T 25a-25b, C 114c | The enslavement is attempted, not accomplished. |
| `B04_ATHENIAN_OUTCOME` | T 25b-25c | Story-world assertion only; external historicity is unassessed. |
| `B05_CATASTROPHE` | T 25c-25d, C 108e-109a | Timaeus does not explicitly make earthquake and flood jointly cause polity disappearance. |
| `B06_SUBMERGENCE_RESULT` | T 25d, C 108e-109a | Critias retelling is duplicate evidence within Plato, not corroboration. |
| `B07_RING_CAPITAL` | C 113c-113e, C 115c-116a | Two land and three sea rings are not seven walls and not generic concentricity. |
| `B08_NAVAL_CAPACITY` | C 117d-119b | Naval capacity is not identical to territorial empire. |
| `B09_ENGINEERED_PLAIN` | C 118a-118e | The narrator explicitly hedges the extraordinary dimensions. |
| `B10_DECLINE_DELIBERATION` | C 120e-121c | The dialogue breaks before Zeus's speech or any divine decision. |

## Non-negotiable epistemic corrections

- `not_expressed` is not `negated`; `attempted` is not `realized`; `intended` is not executed.
- *Critias* ends at divine assembly. Moral decline causing submergence is a hard negative.
- Claimed archive, oral report, family recollection, and metanarrative adaptation are distinct report modes.
- A repeated Platonic retelling scores once; one author-work family never becomes several independent votes.
- `T` is a frozen comparison statistic, not a probability of Atlantis or of borrowing.

## Masking, recognizability, and independence

Coders receive only neutral packet IDs, metadata-masked source wording, unique
mention IDs, opaque lexeme aliases, one broad predicate order, and one pass at a
time. The hidden crosswalk, role, range, score key, and mask map remain sealed.
Canonical wording remains searchable and may be recognized, so source guesses
are mandatory diagnostics. Same-model passes are instrument tests—not independent
coders. Confirmatory use requires qualified Greek-competent human or genuinely
independent validation under recognition-monitored delivery.

## Remaining gate

Packets and pass-specific response contracts now exist. Qualified reviewers must
still audit Greek identity spans, lexemes, morphology, residues, and recognizability;
then seal disjoint coder/pass deliveries and verify that no editorial normalization,
coordinate, filename, speaker label, or CTS identifier leaks. Until those gates
pass, no coding is authorized.

**Goal status:** active. This protocol identifies neither Atlantis nor its source complex.
