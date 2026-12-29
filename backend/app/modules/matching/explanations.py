"""Explainability helpers: tagged reasons and perspective-safe redaction.

Reasons are stored with an explicit visibility tag so a seller viewing a
matching opportunity never receives restricted buyer information (intended
application, buyer property requirements, permits, exact delivery coordinates
or buyer organisation identity).
"""

from __future__ import annotations

from typing import Any

VISIBILITY_BOTH = "BOTH"
VISIBILITY_BUYER_ONLY = "BUYER_ONLY"


def tagged_reason(text: str, *, visibility: str = VISIBILITY_BOTH) -> dict[str, str]:
    return {"text": text, "visibility": visibility}


def tag_reasons(
    reasons: list[str],
    *,
    buyer_only_tokens: tuple[str, ...] = (),
    buyer_only_codes: set[str] | None = None,
    code: str | None = None,
) -> list[dict[str, str]]:
    visibility = (
        VISIBILITY_BUYER_ONLY
        if (code is not None and buyer_only_codes and code in buyer_only_codes)
        else VISIBILITY_BOTH
    )
    result = [tagged_reason(text, visibility=visibility) for text in reasons]
    if buyer_only_tokens:
        for item in result:
            if any(token and token in item["text"] for token in buyer_only_tokens):
                item["visibility"] = VISIBILITY_BUYER_ONLY
    return result


def visible_reasons(items: list[Any] | None, *, perspective: str) -> list[str]:
    """Return plain reason strings allowed for the given perspective."""
    output: list[str] = []
    for item in items or []:
        if isinstance(item, dict):
            if (
                item.get("visibility") == VISIBILITY_BUYER_ONLY
                and perspective == "SELLER"
            ):
                continue
            text = item.get("text")
        else:
            text = item
        if text:
            output.append(str(text))
    return output


def redact_suitability_summary_for_seller(
    summary: dict[str, Any],
) -> dict[str, Any]:
    """Strip restricted buyer technical context from a suitability summary."""
    redacted = dict(summary)
    redacted["application_id"] = None
    redacted["application_name"] = None
    redacted["demand_property_requirements"] = []
    return redacted


def redact_evidence_inspector_for_seller(
    items: list[Any] | None,
) -> list[Any]:
    """Remove buyer-specific evidence entries from a seller-facing response."""
    return [
        item
        for item in (items or [])
        if not (
            isinstance(item, dict)
            and item.get("source") in {"BUYER_PROPERTY_REQUIREMENT"}
        )
    ]
