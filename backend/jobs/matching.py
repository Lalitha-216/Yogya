"""Deterministic, explainable matching between workers and demo jobs."""

from __future__ import annotations

from dataclasses import dataclass
import json
import math
from pathlib import Path
from typing import Iterable, Mapping, Sequence


SUPPORTED_TRADES = {"Electrician", "Plumber"}
MATCH_WEIGHTS = {
    "skill": 0.40,
    "distance": 0.25,
    "rating": 0.20,
    "availability": 0.15,
}
MAX_DISTANCE_KM = 50.0
SKILL_ALIASES = {
    "pipe connection repair": "pipe joint repair",
    "identify electrical wires": "wire identification",
}


@dataclass(frozen=True)
class JobListing:
    job_id: str
    job_title: str
    trade: str
    employer_name: str
    location: str
    description: str
    required_skills: tuple[str, ...]
    preferred_skills: tuple[str, ...]
    salary_min: int | None
    salary_max: int | None
    job_type: str
    latitude: float | None = None
    longitude: float | None = None
    schedule: tuple[Mapping[str, str], ...] = ()
    safety_critical: bool | None = None


@dataclass(frozen=True)
class MatchedSkill:
    skill_name: str
    evidence_level: str


@dataclass(frozen=True)
class JobMatch:
    listing: JobListing
    match_percentage: float
    matched_skills: tuple[MatchedSkill, ...]
    missing_skills: tuple[str, ...]
    component_scores: Mapping[str, float | None]
    effective_weights: Mapping[str, float]
    missing_components: tuple[str, ...]
    explanation: str


@dataclass(frozen=True)
class WorkerMatch:
    worker_id: int
    match_percentage: float
    matched_skills: tuple[MatchedSkill, ...]
    missing_skills: tuple[str, ...]
    component_scores: Mapping[str, float | None]
    effective_weights: Mapping[str, float]
    missing_components: tuple[str, ...]
    explanation: str


def normalize_skill_name(skill_name: str) -> str:
    """Normalize case and whitespace for deterministic skill comparison."""
    if not isinstance(skill_name, str):
        return ""
    return " ".join(skill_name.strip().casefold().split())


def canonical_skill_key(skill_name: str) -> str:
    """Return a normalized skill key with only explicitly configured aliases resolved."""
    normalized = normalize_skill_name(skill_name)
    return SKILL_ALIASES.get(normalized, normalized)


def load_demo_jobs(path: str | Path | None = None) -> tuple[JobListing, ...]:
    """Load and validate the curated demo job dataset."""
    if path is None:
        path = Path(__file__).resolve().parents[1] / "data" / "jobs.json"
    else:
        path = Path(path)

    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"Could not load demo job data: {exc}") from exc
    if not isinstance(payload, list):
        raise ValueError("Demo job data must be a JSON array.")

    listings: list[JobListing] = []
    seen_ids: set[str] = set()
    for item in payload:
        if not isinstance(item, dict):
            raise ValueError("Every demo job must be a JSON object.")
        required_fields = (
            "job_id",
            "job_title",
            "trade",
            "employer_name",
            "location",
            "description",
            "required_skills",
            "preferred_skills",
            "salary_min",
            "salary_max",
            "job_type",
        )
        if any(field not in item for field in required_fields):
            raise ValueError("Demo job is missing required fields.")
        if item["trade"] not in SUPPORTED_TRADES:
            raise ValueError(f"Unsupported demo job trade: {item['trade']!r}.")
        if not isinstance(item["required_skills"], list) or not isinstance(
            item["preferred_skills"], list
        ):
            raise ValueError("Job skill lists must be JSON arrays.")
        if not all(isinstance(skill, str) and skill.strip() for skill in item["required_skills"]):
            raise ValueError("Required skill names must be non-empty strings.")
        if not all(isinstance(skill, str) and skill.strip() for skill in item["preferred_skills"]):
            raise ValueError("Preferred skill names must be non-empty strings.")
        if item["salary_min"] is not None and type(item["salary_min"]) is not int:
            raise ValueError("Job salary_min must be an integer or null.")
        if item["salary_max"] is not None and type(item["salary_max"]) is not int:
            raise ValueError("Job salary_max must be an integer or null.")
        latitude = item.get("latitude")
        longitude = item.get("longitude")
        if not _valid_coordinates(latitude, longitude):
            latitude = None
            longitude = None
        schedule = item.get("schedule", [])
        if not isinstance(schedule, list):
            raise ValueError("Job schedule must be a JSON array.")
        safety_critical = item.get("safety_critical")
        if safety_critical is not None and type(safety_critical) is not bool:
            raise ValueError("Job safety_critical must be a Boolean or null.")
        if item["job_id"] in seen_ids:
            raise ValueError(f"Duplicate demo job ID: {item['job_id']!r}.")
        seen_ids.add(item["job_id"])

        listings.append(
            JobListing(
                job_id=item["job_id"],
                job_title=item["job_title"],
                trade=item["trade"],
                employer_name=item["employer_name"],
                location=item["location"],
                description=item["description"],
                required_skills=tuple(item["required_skills"]),
                preferred_skills=tuple(item["preferred_skills"]),
                salary_min=item["salary_min"],
                salary_max=item["salary_max"],
                job_type=item["job_type"],
                latitude=latitude,
                longitude=longitude,
                schedule=tuple(schedule),
                safety_critical=safety_critical,
            )
        )
    return tuple(listings)


def evidence_level_map(
    worker_skills: Iterable[Mapping[str, object]],
) -> dict[str, str]:
    """Build normalized evidence levels without assigning independent verification."""
    evidence: dict[str, str] = {}
    precedence = {
        "SELF_REPORTED": 1,
        "ASSESSED": 2,
        "INDEPENDENTLY_VERIFIED": 3,
    }
    for skill in worker_skills:
        name = skill.get("skill_name")
        level = skill.get("evidence_level")
        if not isinstance(name, str) or not isinstance(level, str):
            continue
        if level not in precedence:
            continue
        canonical = canonical_skill_key(name)
        if not canonical:
            continue
        if canonical not in evidence or precedence[level] > precedence[evidence[canonical]]:
            evidence[canonical] = level
    return evidence


def match_jobs(
    trade: str,
    worker_skills: Sequence[Mapping[str, object]],
    jobs: Sequence[JobListing],
    *,
    location: str | None = None,
    worker_factors: Mapping[str, object] | None = None,
    safety_critical_failure: bool = False,
) -> tuple[JobMatch, ...]:
    """Rank jobs for a worker using available, explicitly disclosed factors."""
    if trade not in SUPPORTED_TRADES:
        raise ValueError(f"Unsupported worker trade: {trade!r}.")

    location_filter = normalize_skill_name(location) if location is not None else ""
    matches: list[JobMatch] = []

    for job in jobs:
        if job.trade != trade:
            continue
        if job.safety_critical is True and safety_critical_failure:
            continue
        if location_filter:
            if location_filter not in normalize_skill_name(job.location):
                continue

        matches.append(_score_job(
            job,
            worker_skills,
            worker_factors or {},
        ))

    matches.sort(
        key=lambda match: (
            -match.match_percentage,
            match.listing.job_id,
        )
    )
    return tuple(matches)


def rank_workers_for_job(
    job: JobListing,
    workers: Sequence[Mapping[str, object]],
) -> tuple[WorkerMatch, ...]:
    """Rank eligible workers for one job using the same pair-scoring function."""
    matches: list[WorkerMatch] = []
    for worker in workers:
        worker_id = worker.get("worker_id")
        if type(worker_id) is not int or worker_id <= 0:
            raise ValueError("Every worker candidate must have a positive worker_id.")
        safety_failure = worker.get("safety_critical_failure", False)
        if type(safety_failure) is not bool:
            raise ValueError("safety_critical_failure must be a Boolean.")
        if job.safety_critical is True and safety_failure:
            continue
        skills = worker.get("skills", ())
        if not isinstance(skills, Sequence) or isinstance(skills, (str, bytes)):
            raise ValueError("Worker skills must be a sequence.")

        result = _score_job(job, skills, worker)
        matches.append(
            WorkerMatch(
                worker_id=worker_id,
                match_percentage=result.match_percentage,
                matched_skills=result.matched_skills,
                missing_skills=result.missing_skills,
                component_scores=result.component_scores,
                effective_weights=result.effective_weights,
                missing_components=result.missing_components,
                explanation=result.explanation,
            )
        )

    matches.sort(key=lambda match: (-match.match_percentage, match.worker_id))
    return tuple(matches)


def haversine_distance_km(
    latitude_a: float,
    longitude_a: float,
    latitude_b: float,
    longitude_b: float,
) -> float:
    """Calculate great-circle distance between two validated coordinate pairs."""
    if not all(_valid_coordinates(lat, lon) for lat, lon in (
        (latitude_a, longitude_a),
        (latitude_b, longitude_b),
    )):
        raise ValueError("Haversine inputs must be valid latitude/longitude pairs.")
    earth_radius_km = 6371.0088
    lat_a, lat_b = math.radians(latitude_a), math.radians(latitude_b)
    delta_lat = math.radians(latitude_b - latitude_a)
    delta_lon = math.radians(longitude_b - longitude_a)
    haversine = (
        math.sin(delta_lat / 2) ** 2
        + math.cos(lat_a) * math.cos(lat_b) * math.sin(delta_lon / 2) ** 2
    )
    return 2 * earth_radius_km * math.asin(math.sqrt(min(1.0, haversine)))


def _valid_coordinates(latitude: object, longitude: object) -> bool:
    if (
        isinstance(latitude, bool)
        or isinstance(longitude, bool)
        or not isinstance(latitude, (int, float))
        or not isinstance(longitude, (int, float))
    ):
        return False
    return (
        math.isfinite(latitude)
        and math.isfinite(longitude)
        and -90 <= latitude <= 90
        and -180 <= longitude <= 180
    )


def _rating_score(value: object) -> float | None:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    if not math.isfinite(value) or not 1 <= value <= 5:
        return None
    return round((value - 1) * 25, 2)


def _parse_schedule(
    schedule: object,
) -> tuple[tuple[str, int, int], ...] | None:
    if not isinstance(schedule, Sequence) or isinstance(schedule, (str, bytes)):
        return None
    if not schedule:
        return None

    day_aliases = {
        "mon": "monday", "monday": "monday",
        "tue": "tuesday", "tues": "tuesday", "tuesday": "tuesday",
        "wed": "wednesday", "wednesday": "wednesday",
        "thu": "thursday", "thur": "thursday", "thurs": "thursday",
        "thursday": "thursday",
        "fri": "friday", "friday": "friday",
        "sat": "saturday", "saturday": "saturday",
        "sun": "sunday", "sunday": "sunday",
    }

    def minutes(value: object) -> int | None:
        if not isinstance(value, str):
            return None
        parts = value.split(":")
        if len(parts) != 2 or not all(part.isdecimal() for part in parts):
            return None
        hour, minute = (int(part) for part in parts)
        if not 0 <= hour <= 23 or not 0 <= minute <= 59:
            return None
        return hour * 60 + minute

    normalized = []
    for slot in schedule:
        if not isinstance(slot, Mapping):
            return None
        day = slot.get("day")
        if not isinstance(day, str) or day.casefold() not in day_aliases:
            return None
        start = minutes(slot.get("start"))
        end = minutes(slot.get("end"))
        if start is None or end is None or end <= start:
            return None
        normalized.append((day_aliases[day.casefold()], start, end))
    return tuple(normalized)


def _availability_score(
    worker_availability: object,
    job_schedule: object,
) -> float | None:
    worker_slots = _parse_schedule(worker_availability)
    job_slots = _parse_schedule(job_schedule)
    if worker_slots is None or job_slots is None:
        return None
    covered = all(
        any(
            worker_day == job_day
            and worker_start <= job_start
            and worker_end >= job_end
            for worker_day, worker_start, worker_end in worker_slots
        )
        for job_day, job_start, job_end in job_slots
    )
    return 100.0 if covered else 0.0


def _score_job(
    job: JobListing,
    worker_skills: Sequence[Mapping[str, object]],
    worker_factors: Mapping[str, object],
) -> JobMatch:
    evidence = evidence_level_map(worker_skills)
    required_names = [skill.strip() for skill in job.required_skills]
    required_normalized = [canonical_skill_key(skill) for skill in required_names]
    matched: list[MatchedSkill] = []
    missing: list[str] = []
    for original, normalized in zip(required_names, required_normalized):
        if normalized in evidence:
            matched.append(
                MatchedSkill(
                    skill_name=original,
                    evidence_level=evidence[normalized],
                )
            )
        else:
            missing.append(original)

    skill_score = (
        round(len(matched) * 100.0 / len(required_normalized), 2)
        if required_normalized
        else 0.0
    )
    distance_score: float | None = None
    worker_latitude = worker_factors.get("latitude")
    worker_longitude = worker_factors.get("longitude")
    if (
        _valid_coordinates(worker_latitude, worker_longitude)
        and _valid_coordinates(job.latitude, job.longitude)
    ):
        distance = haversine_distance_km(
            worker_latitude,
            worker_longitude,
            job.latitude,
            job.longitude,
        )
        distance_score = round(
            max(0.0, 100.0 * (1.0 - distance / MAX_DISTANCE_KM)),
            2,
        )

    component_scores: dict[str, float | None] = {
        "skill": skill_score,
        "distance": distance_score,
        "rating": _rating_score(worker_factors.get("rating")),
        "availability": _availability_score(
            worker_factors.get("availability"),
            job.schedule,
        ),
    }
    available_components = [
        name for name, score in component_scores.items() if score is not None
    ]
    available_weight = sum(MATCH_WEIGHTS[name] for name in available_components)
    effective_weights = {
        name: MATCH_WEIGHTS[name] / available_weight
        for name in available_components
    }
    total_score = round(
        sum(
            component_scores[name] * effective_weights[name]
            for name in available_components
        ),
        2,
    )
    missing_components = tuple(
        name for name, score in component_scores.items() if score is None
    )
    score_details = ", ".join(
        f"{name} {component_scores[name]:.2f} ({effective_weights[name] * 100:.0f}% weight)"
        for name in available_components
    )
    missing_details = (
        f"; missing data: {', '.join(missing_components)}"
        if missing_components
        else ""
    )
    explanation = (
        f"Score {total_score:.2f}/100 from {score_details}"
        f"{missing_details}. Missing components are excluded and remaining "
        "weights are normalized."
    )
    return JobMatch(
        listing=job,
        match_percentage=total_score,
        matched_skills=tuple(matched),
        missing_skills=tuple(missing),
        component_scores=component_scores,
        effective_weights=effective_weights,
        missing_components=missing_components,
        explanation=explanation,
    )
