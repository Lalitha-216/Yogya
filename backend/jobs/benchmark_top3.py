"""Reproducible Hit Rate@3 benchmark for the existing worker-matching engine."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from jobs.matching import JobListing, rank_workers_for_job


EXPECTED_CASE_COUNT = 30
TOP_K = 3
_DATASET_PATH = (
    Path(__file__).resolve().parents[1]
    / "data"
    / "top3_matching_benchmark.json"
)


def load_benchmark_dataset(path: str | Path = _DATASET_PATH) -> dict[str, Any]:
    try:
        dataset = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"Could not load Top-3 benchmark dataset: {exc}") from exc
    if not isinstance(dataset, dict):
        raise ValueError("Top-3 benchmark dataset must be a JSON object.")
    if dataset.get("metadata", {}).get("synthetic") is not True:
        raise ValueError("Top-3 benchmark data must be explicitly marked synthetic.")
    cases = dataset.get("cases")
    if not isinstance(cases, list) or len(cases) != EXPECTED_CASE_COUNT:
        raise ValueError(
            f"Top-3 benchmark must contain exactly {EXPECTED_CASE_COUNT} cases."
        )
    return dataset


def _job_for_case(case: dict[str, Any], coordinates: dict[str, list[float]]) -> JobListing:
    latitude, longitude = coordinates[case["location"]]
    day = case["schedule_day"]
    schedule = (
        ({"day": day, "start": "10:00", "end": "12:00"},)
        if day is not None
        else ()
    )
    return JobListing(
        job_id=case["case_id"],
        job_title=f"Synthetic {case['trade']} scenario {case['case_id']}",
        trade=case["trade"],
        employer_name="Synthetic benchmark",
        location=case["location"],
        description="Synthetic benchmark scenario; not a real job.",
        required_skills=tuple(case["required_skills"]),
        preferred_skills=(),
        salary_min=None,
        salary_max=None,
        job_type="Benchmark",
        latitude=latitude,
        longitude=longitude,
        schedule=schedule,
        safety_critical=case["safety_critical"],
    )


def _availability_for_profile(
    profile: dict[str, Any],
) -> list[dict[str, str]] | None:
    days = profile["availability_days"]
    if days is None:
        return None
    return [
        {"day": day, "start": "09:00", "end": "17:00"}
        for day in days
    ]


def _worker_for_profile(
    worker_id: int,
    profile: dict[str, Any],
    coordinates: dict[str, list[float]],
) -> dict[str, Any]:
    location = profile["location"]
    latitude, longitude = coordinates[location] if location is not None else (None, None)
    return {
        "worker_id": worker_id,
        "skills": [
            {"skill_name": skill, "evidence_level": "ASSESSED"}
            for skill in profile["skills"]
        ],
        "latitude": latitude,
        "longitude": longitude,
        "rating": profile["rating"],
        "availability": _availability_for_profile(profile),
        "safety_critical_failure": profile["safety_critical_failure"],
    }


def _expected_labels(
    case: dict[str, Any],
    profiles: dict[str, dict[str, Any]],
) -> list[int]:
    """Apply the benchmark's declared ground-truth rule, before ranking."""
    expected: list[int] = []
    required = set(case["required_skills"])
    schedule_day = case["schedule_day"]
    for raw_id in case["candidate_worker_ids"]:
        worker_id = int(raw_id)
        profile = profiles[str(worker_id)]
        if profile["trade"] != case["trade"]:
            continue
        if not required.issubset(set(profile["skills"])):
            continue
        if schedule_day is not None and schedule_day not in (profile["availability_days"] or []):
            continue
        if case["safety_critical"] and profile["safety_critical_failure"]:
            continue
        expected.append(worker_id)
    return expected


def run_benchmark(path: str | Path = _DATASET_PATH) -> dict[str, Any]:
    """Validate fixed labels, then rank every scenario with the production engine."""
    dataset = load_benchmark_dataset(path)
    profiles: dict[str, dict[str, Any]] = dataset["worker_profiles"]
    coordinates: dict[str, list[float]] = dataset["location_coordinates"]
    cases = dataset["cases"]
    case_ids = [case["case_id"] for case in cases]
    if len(set(case_ids)) != EXPECTED_CASE_COUNT:
        raise ValueError("Top-3 benchmark case IDs must be unique.")

    results: list[dict[str, Any]] = []
    for case in cases:
        expected = [int(worker_id) for worker_id in case["expected_eligible_worker_ids"]]
        independently_expected = _expected_labels(case, profiles)
        if expected != independently_expected:
            raise ValueError(
                f"Ground-truth labels do not match the declared rule for {case['case_id']}: "
                f"dataset={expected}, rule={independently_expected}."
            )

        candidates = []
        for raw_id in case["candidate_worker_ids"]:
            worker_id = int(raw_id)
            profile = profiles[str(worker_id)]
            if profile["trade"] != case["trade"]:
                raise ValueError(
                    f"{case['case_id']} contains a candidate from another trade."
                )
            candidates.append(
                _worker_for_profile(worker_id, profile, coordinates)
            )

        job = _job_for_case(case, coordinates)
        ranked = rank_workers_for_job(job, candidates)
        safety_violations = [
            match.worker_id
            for match in ranked
            if case["safety_critical"]
            and profiles[str(match.worker_id)]["safety_critical_failure"]
        ]
        top_matches = ranked[:TOP_K]
        top_ids = [match.worker_id for match in top_matches]
        hit = bool(set(expected).intersection(top_ids))
        missing_components = sorted(
            {
                component
                for match in ranked
                for component in match.missing_components
            }
        )
        results.append(
            {
                "case_id": case["case_id"],
                "trade": case["trade"],
                "expected_eligible_worker_ids": expected,
                "top3": [
                    {
                        "worker_id": match.worker_id,
                        "score": match.match_percentage,
                    }
                    for match in top_matches
                ],
                "hit": hit,
                "missing_components": missing_components,
                "safety_exclusion_violations": safety_violations,
            }
        )

    successful = sum(result["hit"] for result in results)
    per_trade: dict[str, dict[str, int | float]] = {}
    for trade in sorted({result["trade"] for result in results}):
        trade_results = [result for result in results if result["trade"] == trade]
        trade_hits = sum(result["hit"] for result in trade_results)
        per_trade[trade] = {
            "successful_cases": trade_hits,
            "failed_cases": len(trade_results) - trade_hits,
            "total_cases": len(trade_results),
            "hit_rate_at_3_percent": round(trade_hits * 100.0 / len(trade_results), 2),
        }
    missing_results = [
        result for result in results if result["missing_components"]
    ]
    safety_violations = [
        {
            "case_id": result["case_id"],
            "worker_id": worker_id,
        }
        for result in results
        for worker_id in result["safety_exclusion_violations"]
    ]
    return {
        "dataset": dataset["metadata"]["name"],
        "synthetic": True,
        "total_cases": len(results),
        "successful_cases": successful,
        "failed_cases": len(results) - successful,
        "hit_rate_at_3_percent": round(successful * 100.0 / len(results), 2),
        "target_cases": 24,
        "target_met": successful >= 24,
        "per_trade": per_trade,
        "missing_factor_case_count": len(missing_results),
        "missing_factor_case_ids": [result["case_id"] for result in missing_results],
        "safety_exclusion_violation_count": len(safety_violations),
        "safety_exclusion_violations": safety_violations,
        "results": results,
    }


def main() -> None:
    result = run_benchmark()
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
