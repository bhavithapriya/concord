"""Isolated test suite for Task 13 Phase 3D: Fix T-06 (PII Masking Edge Cases).

Verifies:
1. Malformed email without '@' does not bypass masking.
2. Short phone numbers (<= 4 digits) do not expose all digits.
3. Normal email and phone masking behavior remains consistent.
4. Boundaries: None, empty strings, single-character inputs, unusual characters.
"""
import pytest

from app.core.masking import (
    mask_email,
    mask_phone,
    mask_name,
    mask_dob,
    mask_address,
    mask_postal_code,
    mask_patient_dict,
)


def test_malformed_email_without_at_is_masked():
    """Malformed email strings lacking '@' must not return raw PII unchanged."""
    raw = "john.doe.hospital.org"
    masked = mask_email(raw)
    assert masked != raw
    assert masked.startswith("j")
    assert "•" in masked
    assert "hospital.org" not in masked or "•" in masked


def test_empty_and_single_char_email():
    """Boundary conditions for email masking."""
    assert mask_email(None) is None
    assert mask_email("") == ""
    assert mask_email("a") == "•"
    assert mask_email("ab") == "a••"


def test_valid_email_masking_consistent():
    """Valid emails retain first letter and domain while masking local part."""
    masked = mask_email("eleanor.vance@example.org")
    assert masked.startswith("e")
    assert "@example.org" in masked
    assert "eleanor" not in masked


def test_short_phone_numbers_do_not_expose_all_digits():
    """Phone numbers with 4 or fewer digits must not expose all digits."""
    res_4 = mask_phone("1234")
    assert res_4 != "•••1234"
    assert res_4 != "1234"
    assert "•" in res_4

    res_3 = mask_phone("911")
    assert res_3 != "•••911"
    assert res_3 != "911"

    res_1 = mask_phone("5")
    assert res_1 != "•••5"
    assert res_1 != "5"


def test_empty_and_special_phone_numbers():
    """Boundary conditions for phone masking."""
    assert mask_phone(None) is None
    assert mask_phone("") == ""
    assert mask_phone("not recorded") == "not recorded"
    assert mask_phone("NOT RECORDED") == "NOT RECORDED"


def test_valid_phone_masking_consistent():
    """Standard phone numbers retain only last 4 digits."""
    masked = mask_phone("555-867-5309")
    assert masked.endswith("5309")
    assert "555" not in masked
    assert "867" not in masked
