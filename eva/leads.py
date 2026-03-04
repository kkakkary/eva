"""
leads.py
Lead deduplication and merging logic.
"""

import re


def deduplicate(leads: list[dict]) -> list[dict]:
    """
    Merge duplicate leads by email address.
    If a person emailed multiple times, their records are collapsed into one
    and a 'touchpoints' count is added to track how many emails they sent.

    Falls back to name-based deduplication when no email is present.

    Args:
        leads: Raw list of lead dicts from extractor

    Returns:
        Deduplicated list of lead dicts with a 'touchpoints' field added
    """
    seen: dict[str, dict] = {}

    for lead in leads:
        key = (lead.get("email") or "").lower().strip()

        if not key:
            phone = re.sub(r"\D", "", lead.get("phone") or "")
            if phone:
                key = phone
            else:
                first = (lead.get("first_name") or "").lower().strip()
                last  = (lead.get("last_name")  or "").lower().strip()
                key   = f"{first}_{last}" or "unknown"

        if key in seen:
            existing = seen[key]
            # Fill in any missing fields from the duplicate record
            for field in ["first_name", "last_name", "phone", "case_type"]:
                if not existing.get(field) and lead.get(field):
                    existing[field] = lead[field]
            existing["touchpoints"] = existing.get("touchpoints", 1) + 1
        else:
            lead["touchpoints"] = 1
            seen[key] = lead

    return list(seen.values())
