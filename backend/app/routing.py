from __future__ import annotations

import re
from typing import Literal

from app.schemas import ExtractedFields

RecommendedRoute = Literal[
    "Fast-track",
    "Manual review",
    "Investigation Flag",
    "Specialist Queue",
]

MANDATORY_FIELD_KEYS: tuple[str, ...] = (
    "policyNumber",
    "policyholderName",
    "effectiveDates",
    "date",
    "time",
    "location",
    "description",
    "claimant",
    "thirdParties",
    "contactDetails",
    "assetType",
    "assetID",
    "estimatedDamage",
    "claimType",
    "attachments",
    "initialEstimate",
)

INVESTIGATION_KEYWORDS = ("fraud", "inconsistent", "staged")
FAST_TRACK_DAMAGE_THRESHOLD = 25_000


def _is_missing_string(value: object) -> bool:
    if value is None:
        return True
    if not isinstance(value, str):
        return True
    return not value.strip()


def _is_missing_number(value: object) -> bool:
    return value is None


def compute_missing_fields(fields: ExtractedFields) -> list[str]:
    data = fields.model_dump()
    missing: list[str] = []
    for key in MANDATORY_FIELD_KEYS:
        val = data.get(key)
        if key in ("estimatedDamage", "initialEstimate"):
            if _is_missing_number(val):
                missing.append(key)
        elif _is_missing_string(val):
            missing.append(key)
    return missing


def _description_flags_investigation(description: str) -> bool:
    lowered = description.lower()
    return any(k in lowered for k in INVESTIGATION_KEYWORDS)


def _claim_type_is_injury(claim_type: str) -> bool:
    normalized = claim_type.strip().lower()
    if not normalized:
        return False
    return bool(re.search(r"\binjury\b", normalized))


def decide_route(fields: ExtractedFields) -> tuple[RecommendedRoute, str]:
    missing = compute_missing_fields(fields)
    if missing:
        human = ", ".join(missing)
        return (
            "Manual review",
            f"Mandatory fields are missing ({human}), so the claim is routed to manual review.",
        )

    description = fields.description or ""
    if _description_flags_investigation(description):
        return (
            "Investigation Flag",
            'The incident description contains investigatory keywords (for example "fraud", '
            '"inconsistent", or "staged"), triggering an investigation flag.',
        )

    claim_type = fields.claimType or ""
    if _claim_type_is_injury(claim_type):
        return (
            "Specialist Queue",
            "Claim type indicates an injury-related claim, so it is routed to the specialist queue.",
        )

    damage = fields.estimatedDamage
    if damage is not None and damage < FAST_TRACK_DAMAGE_THRESHOLD:
        return (
            "Fast-track",
            f"Estimated damage (${damage:,.0f}) is below ${FAST_TRACK_DAMAGE_THRESHOLD:,}, "
            "so the claim qualifies for fast-track handling.",
        )

    damage_note = (
        f"Estimated damage is ${damage:,.0f}"
        if damage is not None
        else "Estimated damage is not numerically specified"
    )
    return (
        "Manual review",
        f"{damage_note} (at or above the fast-track threshold or indeterminate), "
        "so the claim is routed for manual review.",
    )
