"""Integrity and repeatability tests for the synthetic Top-3 benchmark."""

import json

import pytest

from jobs.benchmark_top3 import (
    EXPECTED_CASE_COUNT,
    load_benchmark_dataset,
    run_benchmark,
)


def test_benchmark_has_thirty_fixed_synthetic_cases_and_both_trades():
    dataset = load_benchmark_dataset()

    assert len(dataset["cases"]) == EXPECTED_CASE_COUNT == 30
    assert dataset["metadata"]["synthetic"] is True
    assert {case["trade"] for case in dataset["cases"]} == {
        "Electrician",
        "Plumber",
    }
    assert sum(case["trade"] == "Electrician" for case in dataset["cases"]) == 15
    assert sum(case["trade"] == "Plumber" for case in dataset["cases"]) == 15
    assert all(case["expected_eligible_worker_ids"] for case in dataset["cases"])


def test_benchmark_labels_follow_declared_eligibility_rule_before_ranking():
    dataset = load_benchmark_dataset()
    profiles = dataset["worker_profiles"]
    safety_exclusion_examples = []

    for case in dataset["cases"]:
        candidate_ids = set(case["candidate_worker_ids"])
        expected_ids = case["expected_eligible_worker_ids"]
        assert len(expected_ids) == len(set(expected_ids))
        assert set(expected_ids) <= candidate_ids
        for worker_id in expected_ids:
            profile = profiles[str(worker_id)]
            assert profile["trade"] == case["trade"]
            assert set(case["required_skills"]) <= set(profile["skills"])
            if case["schedule_day"] is not None:
                assert case["schedule_day"] in (profile["availability_days"] or [])
            if case["safety_critical"]:
                assert profile["safety_critical_failure"] is False
        if case["safety_critical"]:
            safety_exclusion_examples.extend(
                worker_id
                for worker_id in candidate_ids
                if profiles[str(worker_id)]["safety_critical_failure"]
                and set(case["required_skills"])
                <= set(profiles[str(worker_id)]["skills"])
                and (
                    case["schedule_day"] is None
                    or case["schedule_day"]
                    in (profiles[str(worker_id)]["availability_days"] or [])
                )
                and worker_id not in expected_ids
            )

    assert safety_exclusion_examples


def test_benchmark_uses_existing_engine_reports_metrics_and_is_repeatable():
    first = run_benchmark()
    second = run_benchmark()

    assert first == second
    assert first["synthetic"] is True
    assert first["total_cases"] == 30
    assert len(first["results"]) == 30
    assert first["successful_cases"] + first["failed_cases"] == 30
    assert first["hit_rate_at_3_percent"] == round(
        first["successful_cases"] * 100.0 / 30,
        2,
    )
    assert first["target_met"] is (first["successful_cases"] >= 24)
    assert first["per_trade"]["Electrician"]["total_cases"] == 15
    assert first["per_trade"]["Plumber"]["total_cases"] == 15
    assert first["missing_factor_case_count"] > 0
    assert first["safety_exclusion_violation_count"] == 0
    assert first["safety_exclusion_violations"] == []
    assert all(len(result["top3"]) <= 3 for result in first["results"])


def test_benchmark_rejects_a_dataset_with_other_than_thirty_cases(tmp_path):
    source = load_benchmark_dataset()
    source["cases"].pop()
    path = tmp_path / "short_benchmark.json"
    path.write_text(json.dumps(source), encoding="utf-8")

    with pytest.raises(ValueError, match="exactly 30"):
        run_benchmark(path)
