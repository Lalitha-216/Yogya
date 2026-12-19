"""Focused tests for deterministic demo job matching."""

import pytest

from jobs.matching import (
    JobListing,
    canonical_skill_key,
    haversine_distance_km,
    load_demo_jobs,
    match_jobs,
    normalize_skill_name,
    rank_workers_for_job,
)


@pytest.fixture
def electrician_job():
    return JobListing(
        job_id="TEST-E-1",
        job_title="Electrician Test Listing",
        trade="Electrician",
        employer_name="Sample Demo Employer",
        location="Hyderabad",
        description="Sample listing.",
        required_skills=("Electrical safety", "Wiring repair"),
        preferred_skills=("Fan installation",),
        salary_min=18000,
        salary_max=28000,
        job_type="Full-time",
    )


@pytest.fixture
def plumber_job():
    return JobListing(
        job_id="TEST-P-1",
        job_title="Plumber Test Listing",
        trade="Plumber",
        employer_name="Sample Demo Employer",
        location="Hyderabad",
        description="Sample listing.",
        required_skills=("Pipe joint repair", "Leakage"),
        preferred_skills=("Tap installation",),
        salary_min=18000,
        salary_max=28000,
        job_type="Full-time",
    )


@pytest.fixture
def weighted_job():
    return JobListing(
        job_id="WEIGHTED-E-1",
        job_title="Weighted Match Test",
        trade="Electrician",
        employer_name="Sample",
        location="Test City",
        description="Test listing.",
        required_skills=("Electrical safety", "Wiring repair"),
        preferred_skills=(),
        salary_min=None,
        salary_max=None,
        job_type="Full-time",
        latitude=0.0,
        longitude=0.0,
        schedule=({"day": "monday", "start": "09:00", "end": "17:00"},),
        safety_critical=True,
    )


def test_normalize_skill_name_is_case_and_whitespace_insensitive():
    assert normalize_skill_name("  Wiring   REPAIR ") == "wiring repair"


@pytest.mark.parametrize(
    ("trade", "alias", "canonical"),
    [
        ("Plumber", "pipe connection repair", "Pipe joint repair"),
        ("Plumber", "  PIPE   CONNECTION REPAIR ", "Pipe joint repair"),
        ("Electrician", "identify electrical wires", "Wire identification"),
        ("Electrician", " Identify   Electrical Wires ", "Wire identification"),
    ],
)
def test_configured_aliases_match_demo_job_requirements(trade, alias, canonical):
    jobs = [
        job
        for job in load_demo_jobs()
        if job.trade == trade and canonical in job.required_skills
    ]

    matches = match_jobs(
        trade,
        [{"skill_name": alias, "evidence_level": "SELF_REPORTED"}],
        jobs,
    )

    assert matches
    for match in matches:
        assert [skill.skill_name for skill in match.matched_skills] == [canonical]
        assert all(
            skill.evidence_level == "SELF_REPORTED"
            for skill in match.matched_skills
        )


def test_unknown_skill_names_are_not_fuzzy_matched(plumber_job):
    matches = match_jobs(
        "Plumber",
        [{"skill_name": "pipe connection repairs", "evidence_level": "ASSESSED"}],
        [plumber_job],
    )

    assert matches[0].match_percentage == 0.0
    assert matches[0].matched_skills == ()
    assert matches[0].missing_skills == ("Pipe joint repair", "Leakage")
    assert canonical_skill_key("  Unlisted   Skill ") == "unlisted skill"


def test_job_alias_matches_canonical_worker_skill_and_keeps_job_label():
    job = JobListing(
        "TEST-ALIAS-LABEL",
        "Alias Label Test",
        "Plumber",
        "Sample",
        "Hyderabad",
        "Sample.",
        ("pipe connection repair",),
        (),
        10000,
        20000,
        "Contract",
    )

    matches = match_jobs(
        "Plumber",
        [{"skill_name": "Pipe joint repair", "evidence_level": "ASSESSED"}],
        [job],
    )
    missing = match_jobs("Plumber", [], [job])

    assert matches[0].match_percentage == 100.0
    assert matches[0].matched_skills[0].skill_name == "pipe connection repair"
    assert matches[0].matched_skills[0].evidence_level == "ASSESSED"
    assert missing[0].missing_skills == ("pipe connection repair",)


@pytest.mark.parametrize(
    "evidence_level",
    ["SELF_REPORTED", "ASSESSED", "INDEPENDENTLY_VERIFIED"],
)
def test_alias_matching_preserves_evidence_level(plumber_job, evidence_level):
    matches = match_jobs(
        "Plumber",
        [{"skill_name": "pipe connection repair", "evidence_level": evidence_level}],
        [plumber_job],
    )

    assert len(matches[0].matched_skills) == 1
    assert matches[0].matched_skills[0].skill_name == "Pipe joint repair"
    assert matches[0].matched_skills[0].evidence_level == evidence_level


def test_duplicate_canonical_skills_keep_strongest_evidence_level(plumber_job):
    matches = match_jobs(
        "Plumber",
        [
            {"skill_name": "Pipe joint repair", "evidence_level": "SELF_REPORTED"},
            {"skill_name": "pipe connection repair", "evidence_level": "ASSESSED"},
            {
                "skill_name": " PIPE   CONNECTION REPAIR ",
                "evidence_level": "INDEPENDENTLY_VERIFIED",
            },
        ],
        [plumber_job],
    )

    assert matches[0].matched_skills[0].skill_name == "Pipe joint repair"
    assert matches[0].matched_skills[0].evidence_level == "INDEPENDENTLY_VERIFIED"


def test_skill_aliases_are_not_used_for_location_filtering():
    job = JobListing(
        "TEST-LOCATION",
        "Location Filter Test",
        "Plumber",
        "Sample",
        "Pipe joint repair",
        "Sample.",
        ("Pipe joint repair",),
        (),
        10000,
        20000,
        "Contract",
    )

    matches = match_jobs(
        "Plumber",
        [],
        [job],
        location="Pipe connection repair",
    )

    assert matches == ()


def test_electrician_match_percentage_and_missing_skills(electrician_job):
    matches = match_jobs(
        "Electrician",
        [{"skill_name": " electrical SAFETY ", "evidence_level": "ASSESSED"}],
        [electrician_job],
    )

    assert len(matches) == 1
    assert matches[0].match_percentage == 50.0
    assert [skill.skill_name for skill in matches[0].matched_skills] == ["Electrical safety"]
    assert matches[0].missing_skills == ("Wiring repair",)
    assert matches[0].listing.preferred_skills == ("Fan installation",)


def test_preferred_skills_are_not_counted_as_required(electrician_job):
    matches = match_jobs(
        "Electrician",
        [{"skill_name": "Fan installation", "evidence_level": "ASSESSED"}],
        [electrician_job],
    )

    assert matches[0].match_percentage == 0.0
    assert matches[0].missing_skills == (
        "Electrical safety",
        "Wiring repair",
    )


def test_plumber_matching_and_case_insensitive_comparison(plumber_job):
    matches = match_jobs(
        "Plumber",
        [{"skill_name": "PIPE JOINT repair", "evidence_level": "SELF_REPORTED"}],
        [plumber_job],
    )

    assert matches[0].match_percentage == 50.0
    assert matches[0].matched_skills[0].evidence_level == "SELF_REPORTED"
    assert matches[0].missing_skills == ("Leakage",)


def test_trade_filtering(electrician_job, plumber_job):
    matches = match_jobs(
        "Electrician",
        [{"skill_name": "Electrical safety", "evidence_level": "ASSESSED"}],
        [plumber_job, electrician_job],
    )

    assert len(matches) == 1
    assert matches[0].listing.trade == "Electrician"


def test_location_filtering(electrician_job):
    matches = match_jobs(
        "Electrician",
        [],
        [electrician_job],
        location="hyderabad",
    )
    assert len(matches) == 1

    nonmatching = match_jobs(
        "Electrician",
        [],
        [electrician_job],
        location="Chennai",
    )
    assert nonmatching == ()


def test_empty_required_skills_has_safe_zero_percentage():
    job = JobListing(
        job_id="TEST-EMPTY",
        job_title="General Listing",
        trade="Electrician",
        employer_name="Sample Employer",
        location="Hyderabad",
        description="Sample.",
        required_skills=(),
        preferred_skills=("Basic electrical tools",),
        salary_min=10000,
        salary_max=20000,
        job_type="Contract",
    )

    matches = match_jobs("Electrician", [], [job])

    assert matches[0].match_percentage == 0.0
    assert matches[0].matched_skills == ()
    assert matches[0].missing_skills == ()


def test_sorting_is_descending_with_job_id_tiebreaker():
    high = JobListing(
        "TEST-H",
        "High",
        "Electrician",
        "Sample",
        "Hyderabad",
        "Sample",
        ("Electrical safety",),
        (),
        10000,
        20000,
        "Full-time",
    )
    low = JobListing(
        "TEST-L",
        "Low",
        "Electrician",
        "Sample",
        "Hyderabad",
        "Sample",
        ("Electrical safety", "Wiring repair"),
        (),
        10000,
        20000,
        "Full-time",
    )

    matches = match_jobs(
        "Electrician",
        [{"skill_name": "Electrical safety", "evidence_level": "ASSESSED"}],
        [low, high],
    )

    assert [match.listing.job_id for match in matches] == ["TEST-H", "TEST-L"]


def test_haversine_distance_uses_great_circle_distance():
    distance = haversine_distance_km(0.0, 0.0, 0.0, 1.0)

    assert 111.1 < distance < 111.3


def test_distance_ranking_uses_coordinates_when_available(weighted_job):
    skills = [{"skill_name": "Electrical safety", "evidence_level": "ASSESSED"}]
    matches = [
        match_jobs(
            "Electrician",
            skills,
            [weighted_job],
            worker_factors={"latitude": 0.0, "longitude": 0.0},
        )[0],
        match_jobs(
            "Electrician",
            skills,
            [weighted_job],
            worker_factors={"latitude": 0.0, "longitude": 1.0},
        )[0],
    ]

    assert matches[0].component_scores["distance"] == 100.0
    assert matches[1].component_scores["distance"] == 0.0
    assert matches[0].match_percentage > matches[1].match_percentage


def test_rating_ranking_normalizes_one_to_five_stars(weighted_job):
    skills = [{"skill_name": "Electrical safety", "evidence_level": "ASSESSED"}]
    low = match_jobs(
        "Electrician",
        skills,
        [weighted_job],
        worker_factors={"rating": 1.0},
    )[0]
    high = match_jobs(
        "Electrician",
        skills,
        [weighted_job],
        worker_factors={"rating": 5.0},
    )[0]

    assert low.component_scores["rating"] == 0.0
    assert high.component_scores["rating"] == 100.0
    assert high.match_percentage > low.match_percentage


def test_availability_is_checked_against_every_requested_job_window(weighted_job):
    skills = [{"skill_name": "Electrical safety", "evidence_level": "ASSESSED"}]
    available = match_jobs(
        "Electrician",
        skills,
        [weighted_job],
        worker_factors={
            "availability": [
                {"day": "Monday", "start": "08:00", "end": "18:00"}
            ]
        },
    )[0]
    unavailable = match_jobs(
        "Electrician",
        skills,
        [weighted_job],
        worker_factors={
            "availability": [
                {"day": "Tuesday", "start": "08:00", "end": "18:00"}
            ]
        },
    )[0]

    assert available.component_scores["availability"] == 100.0
    assert unavailable.component_scores["availability"] == 0.0
    assert available.match_percentage > unavailable.match_percentage


def test_combined_ranking_uses_configured_component_weights(weighted_job):
    result = match_jobs(
        "Electrician",
        [{"skill_name": "Electrical safety", "evidence_level": "ASSESSED"}],
        [weighted_job],
        worker_factors={
            "latitude": 0.0,
            "longitude": 0.0,
            "rating": 5.0,
            "availability": [
                {"day": "Monday", "start": "09:00", "end": "17:00"}
            ],
        },
    )[0]

    assert result.component_scores == {
        "skill": 50.0,
        "distance": 100.0,
        "rating": 100.0,
        "availability": 100.0,
    }
    assert result.match_percentage == 80.0
    assert result.effective_weights == {
        "skill": 0.4,
        "distance": 0.25,
        "rating": 0.2,
        "availability": 0.15,
    }
    assert "Score 80.00/100" in result.explanation


def test_missing_factors_are_null_and_remaining_weights_are_normalized(weighted_job):
    result = match_jobs(
        "Electrician",
        [{"skill_name": "Electrical safety", "evidence_level": "ASSESSED"}],
        [weighted_job],
    )[0]

    assert result.component_scores == {
        "skill": 50.0,
        "distance": None,
        "rating": None,
        "availability": None,
    }
    assert result.match_percentage == 50.0
    assert result.effective_weights == {"skill": 1.0}
    assert result.missing_components == ("distance", "rating", "availability")
    assert "missing data: distance, rating, availability" in result.explanation


def test_invalid_rating_and_partial_coordinates_are_reported_as_missing(weighted_job):
    result = match_jobs(
        "Electrician",
        [{"skill_name": "Electrical safety", "evidence_level": "ASSESSED"}],
        [weighted_job],
        worker_factors={
            "latitude": 0.0,
            "rating": 6.0,
        },
    )[0]

    assert result.component_scores["distance"] is None
    assert result.component_scores["rating"] is None
    assert "distance" in result.missing_components
    assert "rating" in result.missing_components


def test_safety_critical_failure_hard_excludes_job_and_worker(weighted_job):
    assert match_jobs(
        "Electrician",
        [],
        [weighted_job],
        safety_critical_failure=True,
    ) == ()
    assert rank_workers_for_job(
        weighted_job,
        [
            {
                "worker_id": 1,
                "skills": [],
                "safety_critical_failure": True,
            }
        ],
    ) == ()


def test_worker_ranking_orders_by_final_score_and_worker_id(weighted_job):
    workers = [
        {
            "worker_id": 2,
            "skills": [{"skill_name": "Electrical safety", "evidence_level": "ASSESSED"}],
            "rating": 1.0,
        },
        {
            "worker_id": 1,
            "skills": [{"skill_name": "Electrical safety", "evidence_level": "ASSESSED"}],
            "rating": 5.0,
        },
    ]

    matches = rank_workers_for_job(weighted_job, workers)

    assert [match.worker_id for match in matches] == [1, 2]


def test_loaded_demo_dataset_contains_electrician_and_plumber_jobs():
    jobs = load_demo_jobs()

    assert len(jobs) == 10
    assert sum(job.trade == "Electrician" for job in jobs) == 5
    assert sum(job.trade == "Plumber" for job in jobs) == 5


def test_unsupported_trade_is_rejected():
    with pytest.raises(ValueError, match="Unsupported worker trade"):
        match_jobs("Carpenter", [], [])
