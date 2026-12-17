# Neutral textual coder handbook

## Status

This handbook defines how a future coder records a response. It does not
authorize coding or delivery. The Greek identity-span, lexeme, morphology, and
residue reviews remain incomplete.

Contract ID: `atlantis-textual-coder-response-1.0.0`  
Contract-file SHA-256: `580b2355f4882be6da1f5152d2b413bca889ceeba5dfeea875383e7e2a46b72c`

## Text and evidence spans

The visible `maskedText` is Unicode NFC. Count Unicode code points from zero.
Every span is half-open: `start` is included and `end` is excluded. The `quote`
must be exactly equal to `maskedText[start:end]`. Do not use UTF-8 byte offsets,
screen columns, or grapheme-cluster counts.

## Three separate passes

- Relation responses record a sealed predicate, subject and object mentions or
  spans, relation status, and direct evidence spans.
- Coreference responses record clusters of at least two visible mention IDs.
  An alias never establishes identity, and one mention cannot enter two clusters.
- Temporal-causal responses first record evidence-bound events, then edges
  between those event IDs. Temporal and causal labels are not interchangeable.

Use only visible grammar and wording. A panel boundary gives no continuity and
no missing-distance information. `historicalTruth` stays `unassessed`; the task
codes what the passage expresses, not whether it happened.

## Abstention and recognition

Use `decision: abstain` only when no responsible decision is possible, give a
non-empty reason, and leave the pass payload empty. Recognition and prior-
exposure diagnostics are mandatory after every packet, including abstentions.
The coding payload must first be locked. Only then may the interface reveal the
choice map behind opaque `AUTHOR-nn` and `WORK-nn` labels and collect the
recognition fields; the coder cannot revise the locked annotations afterward.
Canonical Greek remains source-searchable, so source recognition is measured
as leakage and never treated as corroboration.

## Claim boundary

A valid response proves only that the JSON obeys the sealed recording contract.
Even a later positive coded result could support a conditional structured
textual resemblance; it could not establish borrowing, historicity, geography,
or the discovery of Atlantis.

**Delivery status:** blocked pending qualified, independent Greek review.
