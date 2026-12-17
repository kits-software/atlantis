# ORACC RINAP relation audit preregistration

## Decision boundary

This test asks whether one securely pre-Platonic Neo-Assyrian royal inscription
contains a genuinely joined analogue for the Atlantis dossier. It does not ask
whether several attractive words occur in one document.

A positive held-out result would establish only that an analogous relation
bundle existed in a pre-Platonic Assyrian text. It would not identify Atlantis,
prove historical truth, or establish that Plato knew the text. A negative
result is bounded to the English-indexed RINAP corpus.

## Frozen cohorts

- Development controls: RINAP 2 and 3. Sargon II 103 and Sennacherib 223 were
  known before this seal.
- Held out: RINAP 1, 4, and 5. Their target-relation contents must not be
  inspected until the JSON preregistration is hash-sealed.
- Unit: one ORACC Q-number composite text. Exemplars and derivative
  publications do not become independent evidence.

## Retrieval and review

The machine pass uses five frozen relation families: outer/offshore geography,
engineered water-linked center or plain, imperial war, natural water loss, and
durable transmission. It schedules, rather than decides, review.

Review every text matching at least three families, every natural-water-loss
hit, and both named development controls. A candidate passes only if manual
typed joins preserve one polity and compatible geography, construction, war,
catastrophe, sequence, mechanism, and record relation. Deliberate hydraulic
demolition, generic monument publication, and unrelated campaigns in the same
inscription fail.

## Epistemic boundary

If the known controls are not retrieved, held-out silence is uninterpretable.
If no joined candidate survives, the strongest permissible conclusion is a
bounded non-observation in RINAP. Broken text, translation synonymy, implicit
relations, lost inscriptions, and the rest of the pre-Platonic Near East remain
live missingness mechanisms.

The full terms, lexicons, join gates, outcome rules, and stopping rule are in
`oracc-rinap-relation-audit-preregistration.json`.
