"""Tests for source-attributed wage guidance and its API contract."""

from datetime import date

import pytest
from fastapi.testclient import TestClient

import main
from jobs.wage_guidance import get_wage_guidance


SYNTHETIC_TEST_RECORD = {
    "trade": "Electrician",
    "area": "Hyderabad",
    "low": 700,
    "typical": 950,
    "high": 1300,
    "currency": "INR",
    "unit": "day",
    "source_name": "Synthetic test fixture (not production data)",
    "source_url": "https://example.invalid/synthetic-wage-fixture",
    "reference_date": "2026-01-15",
    "is_synthetic": True,
}

TELANGANA_SKILLED_RATES = {
"Telangana Zone I": 18500,
"Telangana Zone II": 17500,
"Telangana Zone III": 16500,
}


@pytest.mark.parametrize(
    ("trade", "area"),
    [
        ("Electrician", "Hyderabad"),
        ("Plumber", "Vijayawada"),
        ("Electrician", "Unknown area"),
    ],
)
def test_missing_source_data_returns_explicit_unavailable_without_values(trade, area):
    guidance = get_wage_guidance(trade, area, records=[])

    assert guidance["status"] == "unavailable"
    assert guidance["trade"] == trade
    assert guidance["area"] == area
    assert (guidance["low"], guidance["typical"], guidance["high"]) == (
        None,
        None,
        None,
    )
    assert guidance["source_name"] is None
    assert guidance["source_url"] is None
    assert guidance["reference_date"] is None


def test_available_source_record_returns_range_and_provenance_with_synthetic_label():
    guidance = get_wage_guidance(
        "Electrician",
        "  HYDERABAD ",
        records=[SYNTHETIC_TEST_RECORD],
    )

    assert guidance == {
        "status": "available",
        "trade": "Electrician",
        "area": "Hyderabad",
        "low": 700,
        "typical": 950,
        "high": 1300,
        "currency": "INR",
        "unit": "day",
        "source_name": "Synthetic test fixture (not production data)",
        "source_url": "https://example.invalid/synthetic-wage-fixture",
        "reference_date": "2026-01-15",
        "is_synthetic": True,
    }


@pytest.mark.parametrize("trade", ["Electrician", "Plumber"])
@pytest.mark.parametrize(
    ("area", "amount"), TELANGANA_SKILLED_RATES.items()
)
def test_telanganas_basic_monthly_rate_is_separate_from_market_ranges(
    trade, area, amount
):
    guidance = get_wage_guidance(
        trade,
        area,
        employment_context="other_code_covered_establishment",
        skill_category="skilled",
        designation_confirmed=True,
    )

    assert guidance["status"] == "available"
    assert guidance["wage_type"] == "statutory_minimum"
    assert guidance["statutory_minimum"] == amount
    assert guidance["currency"] == "INR"
    assert guidance["unit"] == "month"
    assert guidance["geographic_zone"] == area.replace("Telangana ", "")
    assert guidance["notification_date"] == "2026-05-30"
    assert guidance["effective_date"] == "2026-06-01"
    assert "before applicable" in guidance["rate_basis"]
    assert "VDA" in guidance["vda_note"]
    assert (guidance["low"], guidance["typical"], guidance["high"]) == (
        None,
        None,
        None,
    )
    assert guidance["market_rate_status"] == "unavailable"
    assert guidance["is_synthetic"] is False


def test_telanganas_trade_only_does_not_confirm_schedule_or_skill_coverage():
    guidance = get_wage_guidance(
        "Electrician",
        "Telangana Zone I",
        employment_context="other_code_covered_establishment",
        skill_category="skilled",
    )

    assert guidance["status"] == "unavailable"
    assert guidance["statutory_minimum"] is None
    assert "designation" in guidance["message"]


@pytest.mark.parametrize(
    ("trade", "area", "amount"),
    [
        ("Electrician", "Andhra Pradesh Zone I", 13467),
        ("Plumber", "Andhra Pradesh Zone I", 13467),
        ("Electrician", "Andhra Pradesh Zone II", 13249),
        ("Plumber", "Andhra Pradesh Zone II", 13249),
    ],
)
def test_ap_schedule_is_available_only_for_its_vda_period_and_scope(
    trade, area, amount
):
    guidance = get_wage_guidance(
        trade,
        area,
        employment_context="shops_commercial_establishment",
        skill_category="skilled",
        as_of=date(2026, 6, 1),
    )

    assert guidance["status"] == "available"
    assert guidance["wage_type"] == "statutory_minimum"
    assert guidance["statutory_minimum"] == amount
    assert guidance["unit"] == "month"
    assert guidance["notification_date"] == "2026-03-23"
    assert guidance["effective_date"] == "2026-04-01"
    assert guidance["valid_until"] == "2026-09-30"
    assert "basic" in guidance["rate_basis"]
    assert (guidance["low"], guidance["typical"], guidance["high"]) == (
        None,
        None,
        None,
    )


def test_ap_schedule_is_not_shown_for_household_or_independent_repair_work():
    guidance = get_wage_guidance(
        "Electrician",
        "Andhra Pradesh Zone I",
        employment_context="household_or_independent",
        skill_category="skilled",
        as_of=date(2026, 6, 1),
    )

    assert guidance["status"] == "unavailable"
    assert guidance["statutory_minimum"] is None
    assert "Shops and Commercial Establishments" in guidance["message"]


def test_ap_vda_record_is_not_returned_as_current_after_its_period_ends():
    guidance = get_wage_guidance(
        "Plumber",
        "Andhra Pradesh Zone II",
        employment_context="shops_commercial_establishment",
        skill_category="skilled",
        as_of=date(2026, 10, 1),
    )

    assert guidance["status"] == "unavailable"
    assert guidance["statutory_minimum"] is None
    assert guidance["reference_status"] == "expired"
    assert guidance["valid_until"] == "2026-09-30"
    assert "no later source has been verified" in guidance["message"]


def test_geographic_zone_is_not_inferred_from_a_city_name():
    guidance = get_wage_guidance(
        "Electrician",
        "Vijayawada",
        employment_context="shops_commercial_establishment",
        skill_category="skilled",
    )

    assert guidance["status"] == "unavailable"
    assert guidance["statutory_minimum"] is None


def test_area_lookup_is_exact_after_case_and_whitespace_normalization():
    guidance = get_wage_guidance(
        "Electrician",
        "Hyderabad outskirts",
        records=[SYNTHETIC_TEST_RECORD],
    )

    assert guidance["status"] == "unavailable"
    assert guidance["low"] is None


@pytest.mark.parametrize(
    ("changes", "message"),
    [
        ({"low": 1000, "typical": 900}, "low <= typical <= high"),
        ({"source_url": "http://example.invalid/source"}, "HTTPS URL"),
        ({"reference_date": "not-a-date"}, "ISO date"),
    ],
)
def test_invalid_source_record_is_rejected(changes, message):
    record = {**SYNTHETIC_TEST_RECORD, **changes}

    with pytest.raises(ValueError, match=message):
        get_wage_guidance("Electrician", "Hyderabad", records=[record])


@pytest.fixture
def api_client(tmp_path, monkeypatch):
    monkeypatch.setattr(main, "DB_PATH", tmp_path / "wage-guidance.db")
    with TestClient(main.app) as client:
        yield client


def test_wage_guidance_api_returns_unavailable_without_curated_source(api_client):
    response = api_client.get(
        "/api/wages/guidance",
        params={"trade": "Electrician", "location": "Hyderabad"},
    )

    assert response.status_code == 200
    assert response.json()["status"] == "unavailable"
    assert response.json()["low"] is None
    assert response.json()["source_name"] is None


def test_wage_guidance_api_returns_available_data_and_provenance(
    api_client, monkeypatch
):
    monkeypatch.setattr(
        main,
        "get_wage_guidance",
        lambda trade, location, **kwargs: get_wage_guidance(
            trade,
            location,
            records=[SYNTHETIC_TEST_RECORD],
        ),
    )

    response = api_client.get(
        "/api/wages/guidance",
        params={"trade": "Electrician", "location": "Hyderabad"},
    )

    assert response.status_code == 200
    assert response.json()["status"] == "available"
    assert response.json()["low"] == 700
    assert response.json()["typical"] == 950
    assert response.json()["high"] == 1300
    assert response.json()["source_name"] == SYNTHETIC_TEST_RECORD["source_name"]
    assert response.json()["source_url"] == SYNTHETIC_TEST_RECORD["source_url"]
    assert response.json()["reference_date"] == "2026-01-15"
    assert response.json()["is_synthetic"] is True


def test_wage_guidance_api_returns_scoped_telanganas_basic_rate(api_client):
    response = api_client.get(
        "/api/wages/guidance",
        params={
            "trade": "Electrician",
            "location": "Telangana Zone I",
            "employment_context": "other_code_covered_establishment",
            "skill_category": "skilled",
            "designation_confirmed": "true",
        },
    )

    assert response.status_code == 200
    assert response.json()["status"] == "available"
    assert response.json()["statutory_minimum"] == 18500
    assert response.json()["unit"] == "month"
    assert response.json()["low"] is None
    assert response.json()["typical"] is None
    assert response.json()["high"] is None
    assert response.json()["market_rate_status"] == "unavailable"


def test_wage_guidance_api_does_not_assume_ap_household_coverage(api_client):
    response = api_client.get(
        "/api/wages/guidance",
        params={
            "trade": "Plumber",
            "location": "Andhra Pradesh Zone I",
            "employment_context": "household_or_independent",
            "skill_category": "skilled",
        },
    )

    assert response.status_code == 200
    assert response.json()["status"] == "unavailable"
    assert response.json()["statutory_minimum"] is None


def test_worker_job_api_exposes_profile_area_for_wage_lookup(api_client):
    with main.db() as connection:
        cursor = connection.execute(
            """
            INSERT INTO workers (
                name, language, location, raw_transcript, trade,
                experience_years, evidence_level
            ) VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                "Test Worker",
                "en",
                "Hyderabad",
                "Synthetic wage UI integration fixture.",
                "Electrician",
                2,
                "SELF_REPORTED",
            ),
        )
        worker_id = cursor.lastrowid

    response = api_client.get(f"/api/workers/{worker_id}/jobs")

    assert response.status_code == 200
    assert response.json()["worker_location"] == "Hyderabad"
