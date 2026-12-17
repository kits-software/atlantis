from __future__ import annotations

import hashlib
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
TARGET_PATH = ROOT / "research/phase2/plato-target-freeze.json"
WITNESS_PATH = ROOT / "research/phase2/textual-witness-freeze.json"
JSON_OUT = ROOT / "research/phase2/textual-relation-protocol.json"
MD_OUT = ROOT / "research/phase2/textual-relation-protocol.md"


def digest_bytes(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def canonical_digest(value: object) -> str:
    payload = json.dumps(
        value,
        sort_keys=True,
        ensure_ascii=False,
        separators=(",", ":"),
    )
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


GROUPS = [
    {
        "id": "B01_TRANSMISSION",
        "anchors": ["T 20d-23e", "T 25d-26c", "C 113a-113b"],
        "requirements": [
            ["ACCOUNT", "recorded-in", "CLAIMED_TEMPLE_ARCHIVE", "asserted", "state", "claimed_archive"],
            ["PRIEST", "orally-reports", "ACCOUNT_TO_SOLON", "asserted", "realized", "embedded_oral_report"],
            ["SOLON", "transmits-account-or-writings", "CRITIAS_FAMILY", "asserted", "realized", "family_recollection"],
        ],
        "join": "The same account must survive all three custody links.",
        "limit": "No physical Egyptian document handoff to Solon is expressed.",
    },
    {
        "id": "B02_OUTER_GEOGRAPHY",
        "anchors": ["T 24e-25a"],
        "requirements": [
            ["ISLAND", "located-beyond", "PILLARS", "asserted", "state", "embedded_oral_report"],
            ["ROUTE", "passes-via-islands-toward", "OPPOSITE_CONTINENT", "asserted", "state", "embedded_oral_report"],
        ],
        "join": "Both relations must concern one reported outer route.",
        "limit": "This is narrative geography, not an externally verified map position.",
    },
    {
        "id": "B03_IMPERIAL_ASSAULT",
        "anchors": ["T 25a-25b", "C 114c"],
        "requirements": [
            ["POLITY", "rules", "OTHER_ISLANDS_AND_INNER_TERRITORIES", "asserted", "state", "speaker_assertion"],
            ["POLITY", "attempts-enslavement-of", "GREEK_REGION", "asserted", "attempted", "embedded_oral_report"],
        ],
        "join": "Territorial rule and attempted enslavement must share one polity.",
        "limit": "The enslavement is attempted, not accomplished.",
    },
    {
        "id": "B04_ATHENIAN_OUTCOME",
        "anchors": ["T 25b-25c"],
        "requirements": [
            ["ATHENS", "defeats", "INVADERS", "asserted", "realized", "embedded_oral_report"],
            ["ATHENS", "liberates-or-preserves", "UNENSLAVED_PEOPLES", "asserted", "realized", "embedded_oral_report"],
        ],
        "join": "One Athenian actor must perform both outcome relations.",
        "limit": "Story-world assertion only; external historicity is unassessed.",
    },
    {
        "id": "B05_CATASTROPHE",
        "anchors": ["T 25c-25d", "C 108e-109a"],
        "requirements": [
            ["CATASTROPHE", "occurs-after", "WAR", "asserted", "realized", "speaker_assertion"],
            ["EARTH", "swallows", "ATHENIAN_FORCE", "asserted", "realized", "embedded_oral_report"],
            ["EARTHQUAKES", "cause-sinking-of", "ISLAND", "asserted", "realized", "speaker_assertion"],
        ],
        "join": "Keep Athenian-force loss distinct from island sinking.",
        "limit": "Timaeus does not explicitly make earthquake and flood jointly cause polity disappearance.",
    },
    {
        "id": "B06_SUBMERGENCE_RESULT",
        "anchors": ["T 25d", "C 108e-109a"],
        "requirements": [
            ["ISLAND_SUBMERGENCE", "produces", "IMPASSABLE_MUD_BARRIER", "asserted", "realized", "speaker_assertion"],
        ],
        "join": "The two retellings are one relation and score once.",
        "limit": "Critias retelling is duplicate evidence within Plato, not corroboration.",
    },
    {
        "id": "B07_RING_CAPITAL",
        "anchors": ["C 113c-113e", "C 115c-116a"],
        "requirements": [
            ["RINGS", "alternate-land-and-sea-around", "CENTRE", "asserted", "state", "speaker_assertion"],
            ["CHANNELS_AND_BRIDGES", "connect", "RINGS_AND_SEA", "asserted", "realized", "speaker_assertion"],
        ],
        "join": "Origin rings and later engineering must share one capital centre.",
        "limit": "Two land and three sea rings are not seven walls and not generic concentricity.",
    },
    {
        "id": "B08_NAVAL_CAPACITY",
        "anchors": ["C 117d-119b"],
        "requirements": [
            ["POLITY", "maintains", "SHIPYARDS_HARBORS_AND_SHIPPING", "asserted", "state", "speaker_assertion"],
            ["DISTRICTS", "owe", "FLEET_OBLIGATION", "asserted", "state", "speaker_assertion"],
        ],
        "join": "Infrastructure and fleet obligation must concern the same polity.",
        "limit": "Naval capacity is not identical to territorial empire.",
    },
    {
        "id": "B09_ENGINEERED_PLAIN",
        "anchors": ["C 118a-118e"],
        "requirements": [
            ["PLAIN", "bounded-by", "MOUNTAINS_AND_SEA", "asserted", "state", "speaker_assertion"],
            ["TRENCH_AND_CANALS", "modify", "PLAIN", "asserted", "realized", "credibility_hedge"],
        ],
        "join": "Natural setting and reported engineering must share one plain.",
        "limit": "The narrator explicitly hedges the extraordinary dimensions.",
    },
    {
        "id": "B10_DECLINE_DELIBERATION",
        "anchors": ["C 120e-121c"],
        "requirements": [
            ["DIVINE_SHARE", "weakens-before", "LAWLESS_AMBITION", "asserted", "realized", "speaker_assertion"],
            ["ZEUS", "observes", "DECLINE", "asserted", "realized", "speaker_assertion"],
            ["ZEUS", "intends", "CHASTISEMENT", "asserted", "intended", "speaker_assertion"],
            ["ZEUS", "assembles", "GODS", "asserted", "realized", "speaker_assertion"],
        ],
        "join": "The ordered chain ends at assembly; no punishment execution may be inferred.",
        "limit": "The dialogue breaks before Zeus's speech or any divine decision.",
    },
]


HARD_NEGATIVES = [
    "MORAL_DECLINE causes SUBMERGENCE",
    "ZEUS executes PUNISHMENT",
    "DIVINE_COUNCIL decides PUNISHMENT",
    "ZEUS_SPEECH has-content X",
    "EARTHQUAKE_AND_FLOOD jointly-cause POLITY_DISAPPEARANCE",
    "EGYPTIAN_DOCUMENT physically-transmitted-to SOLON",
    "POLITY possesses NAVAL_EMPIRE",
    "SOCRATIC_DESIGNED_CITY historically-identical-to ANCIENT_ATHENS",
    "GODS acquire-land-by STRIFE",
    "SHIPS_EXIST during POSEIDON_RING_CREATION",
    "OTHER_NINE_MILITARY_SYSTEMS described",
]


STATUS_SCHEMA = {
    "expression": ["asserted", "negated", "not_expressed"],
    "modality": ["state", "realized", "attempted", "intended", "hypothetical", "counterfactual", "projected", "omitted"],
    "reportMode": ["speaker_assertion", "embedded_oral_report", "claimed_archive", "family_recollection", "credibility_hedge", "metanarrative_adaptation"],
    "historicalTruth": ["unassessed"],
    "temporalRelation": ["before", "after", "co_temporal", "intended_after", "none"],
    "causalRelation": ["explicit_cause", "explicit_result", "proposed_pretext", "none"],
    "scoreRole": ["primary", "required_conjunct", "duplicate_zero_weight", "context_zero_weight", "hard_negative"],
}


JOIN_CHECKS = [
    "J01 same account across claimed archive, oral report, Solon, and family",
    "J02 same polity across territorial rule and attempted enslavement",
    "J03 same Athenian actor across defeat and liberation outcome",
    "J04 same capital across alternating rings and later connections",
    "J05 same polity across naval infrastructure and fleet obligation",
]


ORDER_CHECKS = [
    "O01 imperial attempt precedes Athenian defeat and liberation",
    "O02 war precedes catastrophe",
    "O03 earthquakes explicitly cause island sinking in Critias",
    "O04 submergence explicitly produces the mud barrier",
    "O05 decline leads to observation, intended chastisement, and assembly but not execution",
]


def target_anchor_groups(target: dict) -> set[str]:
    groups = set()
    for work in target["works"]:
        for edition in work["editions"]:
            if edition["language"] != "greek":
                continue
            groups.update(anchor["groupId"] for anchor in edition["relationAnchors"])
    return groups


def build() -> dict:
    target = json.loads(TARGET_PATH.read_text(encoding="utf-8"))
    witnesses = json.loads(WITNESS_PATH.read_text(encoding="utf-8"))
    expected_groups = {group["id"] for group in GROUPS}
    available_groups = target_anchor_groups(target)
    if expected_groups - available_groups:
        missing = sorted(expected_groups - available_groups)
        raise ValueError(f"Target anchors missing score groups: {missing}")
    if witnesses["codingStatus"] != "witnesses_frozen_ready_for_packet_generation":
        raise ValueError("Witness freeze has an unexpected coding status")
    core = {
        "statusSchema": STATUS_SCHEMA,
        "scoreBearingGroups": GROUPS,
        "hardNegatives": HARD_NEGATIVES,
        "joinChecks": JOIN_CHECKS,
        "orderChecks": ORDER_CHECKS,
    }
    return {
        "schemaVersion": "1.0.0",
        "createdAt": "2026-08-13",
        "goalStatus": "active",
        "claimBoundary": (
            "This protocol can test structured textual resemblance under a frozen "
            "conditional design. It cannot prove borrowing, historicity, or location."
        ),
        "inputs": {
            "platoTarget": str(TARGET_PATH.relative_to(ROOT)),
            "platoTargetSha256": digest_bytes(TARGET_PATH),
            "witnessFreeze": str(WITNESS_PATH.relative_to(ROOT)),
            "witnessFreezeSha256": digest_bytes(WITNESS_PATH),
        },
        "ontologySha256": canonical_digest(core),
        **core,
        "codingPasses": ["relation", "coreference", "temporal_causal"],
        "coderVisiblePacketSchema": {
            "schemaVersion": "string",
            "ontologyHash": "sha256",
            "packetId": "neutral random identifier",
            "maskedText": "Unicode NFC source wording with unique mention IDs, opaque lexeme aliases, and neutral panel boundaries",
            "maskedTextSha256": "sha256",
            "entities": [{"localId": "unique mention ID", "coarseType": "UNKNOWN"}],
            "candidatePredicateIds": "one globally sealed shuffled broad ontology per coder and pass",
            "pass": "relation | coreference | temporal_causal",
            "gapPolicy": "neutral continuity warning; aliases never establish identity",
            "requiredOutput": {
                "binding": "each packet names the external response-contract hash and pass-specific schema ID",
                "passSchemas": ["relation", "coreference", "temporal_causal"],
                "spanConvention": "zero-based half-open Unicode code-point indices over NFC maskedText",
                "recognitionStage": "lock coding payload before revealing opaque author/work choice map",
            },
        },
        "hiddenSeal": [
            "author, work, title, date, CTS range, and origin family",
            "Greek and translation hashes plus mask map",
            "target, candidate, purposive-control, or random-control role",
            "score role, expected statuses, bundle membership, and weights",
            "packet order seed, score key, and adjudication key",
        ],
        "scoring": {
            "primaryInput": "strict intersection of separately sealed coder outputs before adjudication",
            "groupRule": "A group scores once only if every required conjunct, status, polarity, actor join, and order constraint matches.",
            "components": {
                "E": {"maximum": 10, "meaning": "complete score-bearing group coverage"},
                "J": {"maximum": 5, "meaning": "declared coreference joins"},
                "O": {"maximum": 5, "meaning": "declared temporal and causal checks"},
            },
            "statistic": "T = (E/10 + J/5 + O/5) / 3",
            "confidenceUse": "diagnostic only, never a score weight",
            "decoyUse": "instrument-quality diagnostic only",
        },
        "calibration": {
            "primary": "author-work matched seeded or enumerated passage ensembles with frozen exclusions and buffers",
            "interpretation": "conditional descriptive empirical rank, not a population p-value or probability",
            "sensitivity": "delete-one-author analysis; never call this a true holdout",
            "recognition": "post-coding author/work guess and confidence reported as leakage",
        },
        "independence": {
            "sameModelPasses": "instrument checks, not independent coders",
            "confirmatoryMinimum": "qualified Greek-competent human or genuinely independent validation under metadata-masked, recognition-monitored delivery",
            "adjudication": "third reviewer sees evidence spans but not the hidden source crosswalk or score key",
            "delivery": "disjoint coder cohorts; no coder may receive more than one pass",
        },
        "decisionRules": [
            "A positive result may support structured literary inheritance only.",
            "Direct borrowing, historical truth, and geographic identity remain unproved.",
            "Failure retains the literary-construction null but does not prove pure invention.",
            "No result from this protocol can complete the Atlantis goal alone.",
        ],
        "packetStatus": "protocol_sealed_ready_for_packet_generation",
    }


def render_markdown(result: dict) -> str:
    lines = [
        "# Sealed textual relation protocol",
        "",
        "## Decision",
        "",
        "The target ontology and scoring rules are fixed before candidate/control",
        "coding. The seal corrects modality, report status, coreference, temporal",
        "order, and causal overreach. This protocol alone does not authorize coding;",
        "generated packets must also pass manual leakage and recognizability gates.",
        "",
        f"Ontology SHA-256: `{result['ontologySha256']}`",
        "",
        "## Score-bearing groups",
        "",
        "| Group | Exact target anchors | Governing limit |",
        "|---|---|---|",
    ]
    for group in result["scoreBearingGroups"]:
        lines.append(
            f"| `{group['id']}` | {', '.join(group['anchors'])} | {group['limit']} |"
        )
    lines.extend(
        [
            "",
            "## Non-negotiable epistemic corrections",
            "",
            "- `not_expressed` is not `negated`; `attempted` is not `realized`; `intended` is not executed.",
            "- *Critias* ends at divine assembly. Moral decline causing submergence is a hard negative.",
            "- Claimed archive, oral report, family recollection, and metanarrative adaptation are distinct report modes.",
            "- A repeated Platonic retelling scores once; one author-work family never becomes several independent votes.",
            "- `T` is a frozen comparison statistic, not a probability of Atlantis or of borrowing.",
            "",
            "## Masking, recognizability, and independence",
            "",
            "Coders receive only neutral packet IDs, metadata-masked source wording, unique",
            "mention IDs, opaque lexeme aliases, one broad predicate order, and one pass at a",
            "time. The hidden crosswalk, role, range, score key, and mask map remain sealed.",
            "Canonical wording remains searchable and may be recognized, so source guesses",
            "are mandatory diagnostics. Same-model passes are instrument tests—not independent",
            "coders. Confirmatory use requires qualified Greek-competent human or genuinely",
            "independent validation under recognition-monitored delivery.",
            "",
            "## Remaining gate",
            "",
            "Packets and pass-specific response contracts now exist. Qualified reviewers must",
            "still audit Greek identity spans, lexemes, morphology, residues, and recognizability;",
            "then seal disjoint coder/pass deliveries and verify that no editorial normalization,",
            "coordinate, filename, speaker label, or CTS identifier leaks. Until those gates",
            "pass, no coding is authorized.",
            "",
            "**Goal status:** active. This protocol identifies neither Atlantis nor its source complex.",
            "",
        ]
    )
    return "\n".join(lines)


def main() -> None:
    result = build()
    JSON_OUT.write_text(
        json.dumps(result, ensure_ascii=False, separators=(",", ":")) + "\n",
        encoding="utf-8",
    )
    MD_OUT.write_text(render_markdown(result), encoding="utf-8")
    print(JSON_OUT)
    print(MD_OUT)


if __name__ == "__main__":
    main()
