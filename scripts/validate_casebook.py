from __future__ import annotations

from typing import Any


SOURCE_KINDS = {
    "primary-measurement",
    "authoritative-record",
    "contemporary-account",
    "secondary-summary",
    "lead-only",
}
ACCESS_BASES = {"public", "local-user-provided", "user-authorized"}


def validate_casebook(case: dict[str, Any]) -> list[str]:
    issues: list[str] = []
    authorization = case.get("authorization", {})
    allowed_platforms = {
        str(item).strip().lower()
        for item in authorization.get("authenticatedPlatforms", [])
        if str(item).strip()
    }
    seen: set[str] = set()
    for index, source in enumerate(case.get("sources", [])):
        source_id = str(source.get("sourceId", ""))
        if not source_id:
            issues.append(f"research/case.json: sources[{index}] has no sourceId")
        elif source_id in seen:
            issues.append(f"research/case.json: duplicate sourceId {source_id}")
        seen.add(source_id)
        if source.get("kind") not in SOURCE_KINDS:
            issues.append(f"research/case.json: sources[{index}].kind is invalid")
        access_basis = source.get("accessBasis")
        if access_basis not in ACCESS_BASES:
            issues.append(
                f"research/case.json: sources[{index}].accessBasis is invalid"
            )
        platform = str(source.get("platform") or "").strip().lower()
        if access_basis == "user-authorized" and platform not in allowed_platforms:
            issues.append(
                f"research/case.json: sources[{index}].platform is not authorized"
            )
        elif access_basis != "user-authorized" and platform in {
            "facebook",
            "instagram",
            "linkedin",
        }:
            issues.append(
                f"research/case.json: sources[{index}] requires user-authorized access"
            )
    return issues
