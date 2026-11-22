"""Patient data masking module for Concord.

Enforces server-side PII protection:
- Names are masked preserving the first letter (e.g. 'John Doe' -> 'J••• D••')
- Dates of birth have day and month masked (e.g. '1985-04-12' -> '1985-••-••')
- Phone numbers have middle/prefix digits masked (e.g. '+1-555-019-2834' -> '+•-•••-•••-2834')
- Emails have the local-part masked (e.g. 'john.doe@hospital.org' -> 'j•••@hospital.org')
- Street addresses have street names masked (e.g. '123 Main Street, Boston' -> '••• •••• Street, Boston')
- Postal codes have trailing characters masked (e.g. '02115' -> '021••')

Raw patient identifiers and unmasked PII are NEVER logged.
"""
from __future__ import annotations

import re
from datetime import date
from typing import Any


def _dots(n: int) -> str:
    """Return n dot characters, at least 2."""
    return "•" * max(2, n)


def mask_name(v: str | None) -> str | None:
    """Mask a name preserving only the first letter of each word."""
    if not v:
        return v
    words = v.strip().split()
    masked_words = []
    for w in words:
        if len(w) <= 1:
            masked_words.append(w)
        else:
            masked_words.append(w[0] + _dots(len(w) - 1))
    return " ".join(masked_words)


def mask_dob(v: date | str | None) -> str | None:
    """Mask date of birth to year only: 'YYYY-••-••'."""
    if v is None:
        return None
    s = v.isoformat() if isinstance(v, date) else str(v).strip()
    # Match YYYY-MM-DD
    m = re.match(r"^(\d{4})[-/.]\d{1,2}[-/.]\d{1,2}", s)
    if m:
        return f"{m.group(1)}-••-••"
    # Match MM/DD/YYYY or DD/MM/YYYY
    m2 = re.match(r"^\d{1,2}[-/.]\d{1,2}[-/.]([12]\d{3})", s)
    if m2:
        return f"••-••-{m2.group(1)}"
    return "••••-••-••"


def mask_phone(v: str | None) -> str | None:
    """Mask phone number keeping only the last 3-4 digits."""
    if not v or v.lower() == "not recorded":
        return v
    digits = [c for c in v if c.isdigit()]
    if len(digits) == 0:
        return "•••"
    if len(digits) <= 4:
        # For short numbers (<= 4 digits), expose at most the final 1-2 digits
        non_masked_count = max(1, min(2, len(digits) - 1)) if len(digits) > 1 else 0
        cutoff = len(digits) - non_masked_count
        masked_digits = ["•" if i < cutoff else digits[i] for i in range(len(digits))]
        return "•••" + "".join(masked_digits)
    # Mask all but the last 4 digits
    non_masked_count = 4
    masked_chars = []
    digits_seen = 0
    total_digits = len(digits)
    cutoff = total_digits - non_masked_count
    for c in v:
        if c.isdigit():
            if digits_seen < cutoff:
                masked_chars.append("•")
            else:
                masked_chars.append(c)
            digits_seen += 1
        else:
            masked_chars.append(c)
    return "".join(masked_chars)


def mask_email(v: str | None) -> str | None:
    """Mask email local-part: 'john.doe@example.com' -> 'j•••@example.com'."""
    if not v:
        return v
    if "@" not in v:
        # Malformed email without @: mask all but the first character
        s = v.strip()
        if len(s) <= 1:
            return "•"
        return s[0] + _dots(len(s) - 1)
    local, domain = v.split("@", 1)
    if len(local) <= 1:
        masked_local = "•"
    else:
        masked_local = local[0] + _dots(len(local) - 1)
    return f"{masked_local}@{domain}"


def mask_address(v: str | None) -> str | None:
    """Mask address street tokens while preserving structural separators."""
    if not v or v.lower() == "not recorded":
        return v
    parts = v.strip().split(",")
    if len(parts) > 1:
        # Mask street part (first item), keep city/state structure
        street = parts[0].strip().split()
        masked_street = " ".join(_dots(len(w)) for w in street)
        return ", ".join([masked_street] + [p.strip() for p in parts[1:]])
    words = v.strip().split()
    return " ".join(_dots(len(w)) if i < len(words) - 1 else w for i, w in enumerate(words))


def mask_postal_code(v: str | None) -> str | None:
    """Mask postal code to first 3 characters: '02115' -> '021••'."""
    if not v:
        return v
    s = v.strip()
    if len(s) <= 3:
        return _dots(len(s))
    return s[:3] + "••"


def mask_patient_dict(data: dict[str, Any]) -> dict[str, Any]:
    """Return a masked copy of a patient data dictionary."""
    masked = dict(data)
    if "first_name" in masked:
        masked["first_name"] = mask_name(masked["first_name"])
    if "last_name" in masked:
        masked["last_name"] = mask_name(masked["last_name"])
    if "middle_name" in masked and masked["middle_name"]:
        masked["middle_name"] = mask_name(masked["middle_name"])
    if "date_of_birth" in masked:
        masked["date_of_birth"] = mask_dob(masked["date_of_birth"])
    if "phone" in masked and masked["phone"]:
        masked["phone"] = mask_phone(masked["phone"])
    if "email" in masked and masked["email"]:
        masked["email"] = mask_email(masked["email"])
    if "address" in masked and masked["address"]:
        masked["address"] = mask_address(masked["address"])
    if "postal_code" in masked and masked["postal_code"]:
        masked["postal_code"] = mask_postal_code(masked["postal_code"])
    masked["is_masked"] = True
    return masked
