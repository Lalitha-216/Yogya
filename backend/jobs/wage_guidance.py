"""Source-attributed wage guidance kept separate from job matching."""

from __future__ import annotations

from datetime import date
import json
import math
from pathlib import Path
import re
from typing import Any, Mapping, Sequence
from urllib.parse import urlparse


SUPPORTED_TRADES = {"Electrician", "Plumber"}
SUPPORTED_CONTEXTS = {
    "shops_commercial_establishment",
    "other_code_covered_establishment",
    "household_or_independent",
    "unknown",
}
SUPPORTED_SKILL_CATEGORIES = {
    "unskilled",
    "semi-skilled",
    "skilled",
    "highly-skilled",
    "unknown",
}
_DATA_PATH = Path(__file__).resolve().parents[1] / "data" / "wage_guidance.json"
_CURRENCY_PATTERN = re.compile(r"^[A-Z]{3}$")


def _normalized_area(area: str) -> str:
    return " ".join(area.strip().casefold().split())


def _load_wage_records() -> list[Mapping[str, object]]:
    try:
        payload = json.loads(_DATA_PATH.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"Could not load wage guidance data: {exc}") from exc
    if not isinstance(payload, dict) or not isinstance(payload.get("records"), list):
        raise ValueError("Wage guidance data must contain a records array.")
    return payload["records"]


def _iso_date(value: object, field: str, *, optional: bool = False) -> str | None:
    if optional and value is None:
        return None
    if not isinstance(value, str):
        raise ValueError(f"Wage guidance {field} must be an ISO date.")
    try:
        date.fromisoformat(value)
    except ValueError as exc:
        raise ValueError(f"Wage guidance {field} must be an ISO date.") from exc
    return value


def _validate_source(record: Mapping[str, object]) -> tuple[str, str, bool]:
    currency = record.get("currency")
    source_url = record.get("source_url")
    if not isinstance(currency, str) or not _CURRENCY_PATTERN.fullmatch(currency):
        raise ValueError("Wage guidance currency must be a three-letter ISO code.")
    if not isinstance(source_url, str):
        raise ValueError("Wage guidance source_url must be an HTTPS URL.")
    parsed_url = urlparse(source_url)
    if parsed_url.scheme != "https" or not parsed_url.netloc:
        raise ValueError("Wage guidance source_url must be an HTTPS URL.")
    is_synthetic = record.get("is_synthetic", False)
    if type(is_synthetic) is not bool:
        raise ValueError("Wage guidance is_synthetic must be a Boolean.")
    return currency, source_url, is_synthetic


def _validate_record(record: object) -> dict[str, Any]:
    if not isinstance(record, Mapping):
        raise ValueError("Every wage guidance record must be an object.")
    trade = record.get("trade")
    area = record.get("area")
    if trade not in SUPPORTED_TRADES:
        raise ValueError(f"Unsupported wage guidance trade: {trade!r}.")
    if not isinstance(area, str) or not area.strip():
        raise ValueError("Wage guidance area must be a non-empty string.")

    record_type = record.get("record_type", "market")
    if record_type == "statutory_minimum":
        amount = record.get("statutory_minimum")
        if (
            isinstance(amount, bool)
            or not isinstance(amount, (int, float))
            or not math.isfinite(amount)
            or amount <= 0
        ):
            raise ValueError("Statutory minimum must be positive and finite.")
        currency, source_url, is_synthetic = _validate_source(record)
        unit = record.get("unit")
        if unit != "month":
            raise ValueError("Statutory minimum wage references must use the month unit.")
        source_title = record.get("source_title")
        if not isinstance(source_title, str) or not source_title.strip():
            raise ValueError("Statutory wage source_title must be a non-empty string.")
        zone = record.get("zone")
        zone_definition = record.get("zone_definition")
        rate_basis = record.get("rate_basis")
        applicability_note = record.get("applicability_note")
        contexts = record.get("applicable_contexts")
        skill_category = record.get("required_skill_category")
        confirmation_required = record.get("requires_designation_confirmation")
        if not all(
            isinstance(value, str) and value.strip()
            for value in (zone, zone_definition, rate_basis, applicability_note)
        ):
            raise ValueError("Statutory wage zone, basis, and applicability details are required.")
        if (
            not isinstance(contexts, list)
            or not contexts
            or any(context not in SUPPORTED_CONTEXTS for context in contexts)
        ):
            raise ValueError("Statutory wage applicable_contexts must be supported contexts.")
        if skill_category not in SUPPORTED_SKILL_CATEGORIES - {"unknown"}:
            raise ValueError("Statutory wage required_skill_category must be supported.")
        if type(confirmation_required) is not bool:
            raise ValueError("requires_designation_confirmation must be a Boolean.")
        dates = {
            field: _iso_date(record.get(field), field)
            for field in ("notification_date", "effective_date")
        }
        dates["valid_until"] = _iso_date(
            record.get("valid_until"), "valid_until", optional=True
        )
        if dates["valid_until"] and dates["valid_until"] < dates["effective_date"]:
            raise ValueError("Statutory wage valid_until cannot precede effective_date.")
        source_landing_url = record.get("source_landing_url")
        if source_landing_url is not None:
            if not isinstance(source_landing_url, str):
                raise ValueError("source_landing_url must be an HTTPS URL.")
            parsed_landing_url = urlparse(source_landing_url)
            if parsed_landing_url.scheme != "https" or not parsed_landing_url.netloc:
                raise ValueError("source_landing_url must be an HTTPS URL.")
        return {
            "record_type": record_type,
            "trade": trade,
            "area": area.strip(),
            "statutory_minimum": amount,
            "currency": currency,
            "unit": unit,
            "source_title": source_title.strip(),
            "source_url": source_url,
            "source_landing_url": source_landing_url,
            **dates,
            "zone": zone.strip(),
            "zone_definition": zone_definition.strip(),
            "rate_basis": rate_basis.strip(),
            "applicability_note": applicability_note.strip(),
            "applicable_contexts": tuple(contexts),
            "required_skill_category": skill_category,
            "requires_designation_confirmation": confirmation_required,
            "vda_note": record.get("vda_note"),
            "is_synthetic": is_synthetic,
        }

    if record_type != "market":
        raise ValueError(f"Unsupported wage guidance record_type: {record_type!r}.")

    values = {}
    for key in ("low", "typical", "high"):
        value = record.get(key)
        if (
            isinstance(value, bool)
            or not isinstance(value, (int, float))
            or not math.isfinite(value)
            or value <= 0
        ):
            raise ValueError(f"Wage guidance {key} value must be positive and finite.")
        values[key] = value
    if not values["low"] <= values["typical"] <= values["high"]:
        raise ValueError("Wage guidance values must satisfy low <= typical <= high.")

    currency, source_url, is_synthetic = _validate_source(record)
    unit = record.get("unit")
    source_name = record.get("source_name")
    reference_date = _iso_date(record.get("reference_date"), "reference_date")
    if not isinstance(unit, str) or not unit.strip():
        raise ValueError("Wage guidance unit must be a non-empty string.")
    if not isinstance(source_name, str) or not source_name.strip():
        raise ValueError("Wage guidance source_name must be a non-empty string.")
    return {
        "record_type": "market",
        "trade": trade,
        "area": area.strip(),
        **values,
        "currency": currency,
        "unit": unit.strip(),
        "source_name": source_name.strip(),
        "source_url": source_url,
        "reference_date": reference_date,
        "is_synthetic": is_synthetic,
    }


def _unavailable(
    trade: str,
    area: str,
    message: str = "No source-verified wage guidance is available for this trade and area.",
    *,
    reference: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    result = {
        "status": "unavailable",
        "trade": trade,
        "area": area.strip(),
        "low": None,
        "typical": None,
        "high": None,
        "currency": None,
        "unit": None,
        "source_name": None,
        "source_url": None,
        "reference_date": None,
        "is_synthetic": False,
        "wage_type": None,
        "statutory_minimum": None,
        "market_rate_status": "unavailable",
        "market_rate_message": "Typical local market rates have not been independently sourced.",
        "message": message,
    }
    if reference is not None:
        result.update(
            {
                "reference_status": "expired",
                "source_name": reference["source_title"],
                "source_url": reference["source_url"],
                "reference_date": reference["notification_date"],
                "notification_date": reference["notification_date"],
                "effective_date": reference["effective_date"],
                "valid_until": reference["valid_until"],
                "geographic_zone": reference["zone"],
                "zone_definition": reference["zone_definition"],
                "unit": reference["unit"],
            }
        )
    return result


def _statutory_response(
    trade: str,
    area: str,
    record: Mapping[str, Any],
) -> dict[str, Any]:
    return {
        "status": "available",
        "trade": trade,
        "area": area.strip(),
        "low": None,
        "typical": None,
        "high": None,
        "currency": record["currency"],
        "unit": record["unit"],
        "source_name": record["source_title"],
        "source_url": record["source_url"],
        "reference_date": record["notification_date"],
        "is_synthetic": record["is_synthetic"],
        "wage_type": "statutory_minimum",
        "statutory_minimum": record["statutory_minimum"],
        "rate_basis": record["rate_basis"],
        "notification_date": record["notification_date"],
        "effective_date": record["effective_date"],
        "valid_until": record["valid_until"],
        "geographic_zone": record["zone"],
        "zone_definition": record["zone_definition"],
        "applicability_status": "scope_matched",
        "applicability_note": record["applicability_note"],
        "vda_note": record["vda_note"],
        "market_rate_status": "unavailable",
        "market_rate_message": "Typical local market rates have not been independently sourced.",
        "message": "This is a statutory reference, not a typical local market wage.",
    }


def get_wage_guidance(
    trade: str,
    area: str,
    *,
    employment_context: str = "unknown",
    skill_category: str = "unknown",
    designation_confirmed: bool = False,
    records: Sequence[Mapping[str, object]] | None = None,
    as_of: date | None = None,
) -> dict[str, Any]:
    """Return source-matched market or statutory guidance without inferring coverage."""
    if trade not in SUPPORTED_TRADES:
        raise ValueError(f"Unsupported wage guidance trade: {trade!r}.")
    if not isinstance(area, str):
        raise ValueError("Wage guidance area must be a string.")
    if employment_context not in SUPPORTED_CONTEXTS:
        raise ValueError(f"Unsupported employment context: {employment_context!r}.")
    if skill_category not in SUPPORTED_SKILL_CATEGORIES:
        raise ValueError(f"Unsupported skill category: {skill_category!r}.")
    if type(designation_confirmed) is not bool:
        raise ValueError("designation_confirmed must be a Boolean.")

    supplied_records = _load_wage_records() if records is None else records
    if not isinstance(supplied_records, Sequence) or isinstance(
        supplied_records, (str, bytes)
    ):
        raise ValueError("Wage guidance records must be a sequence.")

    matched_record = None
    seen_keys: set[tuple[str, str]] = set()
    for source_record in supplied_records:
        record = _validate_record(source_record)
        key = (record["trade"], _normalized_area(record["area"]))
        if key in seen_keys:
            raise ValueError(
                f"Duplicate wage guidance record for {record['trade']} in {record['area']}."
            )
        seen_keys.add(key)
        if record["trade"] == trade and key[1] == _normalized_area(area):
            matched_record = record

    if matched_record is None:
        return _unavailable(trade, area)
    if matched_record["record_type"] == "market":
        return {
            "status": "available",
            **{
                key: value
                for key, value in matched_record.items()
                if key != "record_type"
            },
        }

    record = matched_record
    if employment_context not in record["applicable_contexts"]:
        return _unavailable(
            trade,
            area,
            "The published schedule does not match the selected employment context. "
            + record["applicability_note"],
        )
    if skill_category != record["required_skill_category"]:
        return _unavailable(
            trade,
            area,
            "The published rate is for the skilled category; the applicable skill "
            "classification has not been confirmed.",
        )
    if record["requires_designation_confirmation"] and not designation_confirmed:
        return _unavailable(
            trade,
            area,
            "The exact designation must be confirmed against the cited schedule before "
            "this statutory amount can be shown.",
        )

    effective_date = date.fromisoformat(record["effective_date"])
    expiry_date = (
        date.fromisoformat(record["valid_until"])
        if record["valid_until"] is not None
        else None
    )
    today = as_of or date.today()
    if today < effective_date:
        return _unavailable(trade, area, "This published rate is not yet effective.")
    if expiry_date is not None and today > expiry_date:
        return _unavailable(
            trade,
            area,
            f"The published VDA period ended on {record['valid_until']}; no later "
            "source has been verified, so this historical amount is not shown as current.",
            reference=record,
        )
    return _statutory_response(trade, area, record)
