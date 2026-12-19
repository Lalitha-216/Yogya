"""Tests for deterministic, evidence-based assessment rubric evaluation."""

from dataclasses import replace

import pytest

from assessment.adaptive_engine import Difficulty, Trade
from assessment.question_bank import QUESTION_BANK
from assessment.rubric_evaluator import (
    _CONCEPT_CUES,
    _is_negated,
    _phrase_match,
)
from assessment.rubric_evaluator import (
    EvaluationResponseValidationError,
    InputValidationError,
    evaluate_answer,
)


QUESTION = QUESTION_BANK[Trade.ELECTRICIAN][Difficulty.FOUNDATIONAL][2]
TOOL_QUESTION = QUESTION_BANK[Trade.ELECTRICIAN][Difficulty.FOUNDATIONAL][0]
ELECTRICIAN_QUESTIONS = {
    question.question_id: question
    for difficulty_questions in QUESTION_BANK[Trade.ELECTRICIAN].values()
    for question in difficulty_questions
}
COMPLETE_ANSWER = (
    "I would isolate the supply and use a suitable tester "
    "to verify that no voltage is present."
)
ASSESSMENT_1_ANSWERS = {
    "E01": (
        "I would use an insulated screwdriver with the correct tip size to tighten "
        "the terminal screw securely. I would first switch off the power supply and "
        "verify that the circuit is not live before starting the work."
    ),
    "E02": (
        "A switch is used to turn the electrical supply to a light or appliance ON "
        "and OFF. A socket provides a safe connection point where we can plug in "
        "electrical appliances and receive power. Both are important for controlling "
        "and distributing electricity safely in a home."
    ),
    "E03": (
        "Before working on an electrical circuit, I must switch off the main power "
        "supply and isolate the circuit. Then I use a voltage tester or multimeter "
        "to confirm that no electricity is flowing. I also check for damaged wires, "
        "loose connections, and proper insulation before starting the repair."
    ),
    "E04": (
        "Wire colour alone is not always reliable because wires may be incorrectly "
        "connected, old installations may use different colour codes, or colours "
        "may fade. I would first check the circuit diagram and identify the wire "
        "connections, then use a suitable voltage tester or multimeter to verify "
        "whether the wire is live, neutral or earth. I would never assume a wire's "
        "function based only on its colour."
    ),
    "E05": (
        "Before installing a ceiling fan, I would check that the ceiling hook or "
        "support is strong enough to carry the fan's weight and that it is firmly "
        "fixed. I would switch off the main supply and verify that the wires are "
        "not live. I would also inspect the wiring, insulation, earthing connection "
        "and electrical supply voltage. Finally, I would ensure all connections "
        "are secure before restoring power and testing the fan."
    ),
}


def test_every_question_bank_concept_has_a_deterministic_evidence_rule():
    concepts = {
        concept
        for trade_questions in QUESTION_BANK.values()
        for difficulty_questions in trade_questions.values()
        for question in difficulty_questions
        for concept in question.expected_concepts
    }

    assert concepts == set(_CONCEPT_CUES)


def test_complete_rubric_evidence_scores_three_without_reasoning():
    result = evaluate_answer(QUESTION, COMPLETE_ANSWER, "en")

    assert result.question_id == QUESTION.question_id
    assert result.score == 3
    assert [item.demonstrated for item in result.concept_evaluations] == [True, True]
    assert [item.evidence for item in result.concept_evaluations] == [
        "isolate the supply",
        "verify that no voltage is present",
    ]
    assert result.safety_concerns == ()
    assert result.safety_critical_misconception is False


def test_complete_evidence_with_rubric_reasoning_scores_four():
    answer = (
        "I would isolate the supply and use a suitable tester to verify that "
        "no voltage is present because this prevents electric shock."
    )

    result = evaluate_answer(QUESTION, answer, "en")

    assert result.score == 4
    assert all(item.demonstrated for item in result.concept_evaluations)


def test_partial_evidence_is_not_treated_as_demonstrated():
    result = evaluate_answer(QUESTION, "I checked voltage with a tester.", "en")

    assert result.score == 1
    assert [item.demonstrated for item in result.concept_evaluations] == [False, False]


@pytest.mark.parametrize(
    "answer",
    [
        "",
        "   ",
        "I like going to the market.",
        "I would check it.",
    ],
)
def test_empty_unclear_and_irrelevant_answers_score_zero(answer):
    if not answer.strip():
        with pytest.raises(InputValidationError, match="non-empty"):
            evaluate_answer(QUESTION, answer, "en")
    else:
        assert evaluate_answer(QUESTION, answer, "en").score == 0


@pytest.mark.parametrize(
    ("answer", "language"),
    [
        (
            "సరఫరాను నిలిపి టెస్టర్‌తో వోల్టేజ్ లేదని పరీక్షించాలి.",
            "te",
        ),
        (
            "बिजली बंद करके टेस्टर से जाँचें कि वोल्टेज नहीं है।",
            "hi",
        ),
    ],
)
def test_telugu_and_hindi_explicit_rubric_evidence_is_recognized(answer, language):
    result = evaluate_answer(QUESTION, answer, language)

    assert result.score == 3
    assert all(item.demonstrated for item in result.concept_evaluations)


def test_only_points_supported_by_the_question_rubric_are_counted():
    answer = (
        "I would use a screwdriver with a suitable tip because it fits the screw "
        "and helps prevent damage. I would also replace the whole circuit."
    )

    result = evaluate_answer(TOOL_QUESTION, answer, "en")

    assert result.score == 4
    assert all(item.demonstrated for item in result.concept_evaluations)
    assert all(item.evidence in answer for item in result.concept_evaluations)


@pytest.mark.parametrize(
    ("question_id", "expected_score", "expected_concepts"),
    [
        ("E01", 2, [True, False]),
        ("E02", 3, [True, True]),
        ("E03", 2, [True, False]),
        ("E04", 4, [True, True]),
        ("E05", 2, [True, False, True]),
    ],
)
def test_assessment_1_answers_match_expected_scores_and_concepts(
    question_id, expected_score, expected_concepts
):
    result = evaluate_answer(
        ELECTRICIAN_QUESTIONS[question_id],
        ASSESSMENT_1_ANSWERS[question_id],
        "en",
    )

    assert result.score == expected_score
    assert [
        item.demonstrated for item in result.concept_evaluations
    ] == expected_concepts
    assert result.safety_critical_misconception is False
    assert all(
        item.evidence in ASSESSMENT_1_ANSWERS[question_id]
        for item in result.concept_evaluations
        if item.demonstrated
    )


def test_assessment_1_answers_total_thirteen_out_of_twenty():
    scores = [
        evaluate_answer(ELECTRICIAN_QUESTIONS[question_id], answer, "en").score
        for question_id, answer in ASSESSMENT_1_ANSWERS.items()
    ]

    assert scores == [2, 3, 2, 4, 2]
    assert sum(scores) == 13


@pytest.mark.parametrize(
    "answer",
    [
        "I would use an insulated screwdriver, with the correct tip size.",
        "I would use an insulated screwdriver with the correct\n tip size.",
    ],
)
def test_curated_cues_accept_inline_punctuation_and_whitespace(answer):
    result = evaluate_answer(TOOL_QUESTION, answer, "en")

    assert result.concept_evaluations[0].demonstrated is True
    assert result.concept_evaluations[0].evidence in answer


def test_cue_matching_does_not_cross_sentence_boundaries():
    result = evaluate_answer(
        TOOL_QUESTION,
        "I would use an insulated screwdriver. With the correct tip size.",
        "en",
    )

    assert result.concept_evaluations[0].demonstrated is False


def test_negated_screwdriver_cue_is_not_demonstrated():
    result = evaluate_answer(
        TOOL_QUESTION,
        "I would not use an insulated screwdriver with the correct tip size.",
        "en",
    )

    assert result.concept_evaluations[0].demonstrated is False


def test_no_current_flow_does_not_count_as_verified_absence_of_voltage():
    result = evaluate_answer(
        ELECTRICIAN_QUESTIONS["E03"],
        "I isolate the circuit. I use a voltage tester to confirm that no "
        "electricity is flowing.",
        "en",
    )

    assert result.concept_evaluations[0].demonstrated is True
    assert result.concept_evaluations[1].demonstrated is False
    assert result.score == 2


def test_negated_tester_verification_does_not_count_as_no_voltage_evidence():
    result = evaluate_answer(
        ELECTRICIAN_QUESTIONS["E03"],
        "I would not use a voltage tester to verify that no voltage is present.",
        "en",
    )

    assert result.concept_evaluations[1].demonstrated is False


def test_supply_without_controls_does_not_demonstrate_combined_e05_concept():
    result = evaluate_answer(
        ELECTRICIAN_QUESTIONS["E05"],
        "I would inspect the electrical supply voltage before installing the fan.",
        "en",
    )

    assert result.concept_evaluations[1].demonstrated is False


def test_supply_and_controls_separated_into_unrelated_claims_do_not_complete_e05():
    result = evaluate_answer(
        ELECTRICIAN_QUESTIONS["E05"],
        "I inspect the supply voltage. The fan controls are not suitable.",
        "en",
    )

    assert result.concept_evaluations[1].demonstrated is False


def test_wire_fault_without_colour_context_does_not_demonstrate_e04_colour_concept():
    result = evaluate_answer(
        ELECTRICIAN_QUESTIONS["E04"],
        "Wires may be incorrectly connected.",
        "en",
    )

    assert result.concept_evaluations[0].demonstrated is False


def test_unsafe_e05_answer_does_not_demonstrate_circuit_isolation():
    result = evaluate_answer(
        ELECTRICIAN_QUESTIONS["E05"],
        "The support is strong enough to carry the fan's weight. I would install "
        "the fan while power is on.",
        "en",
    )

    assert result.concept_evaluations[0].demonstrated is True
    assert result.concept_evaluations[2].demonstrated is False
    assert result.safety_critical_misconception is True
    assert result.safety_concerns[0].evidence == "install the fan while power is on"


def test_e05_isolation_before_installation_is_demonstrated():
    result = evaluate_answer(
        ELECTRICIAN_QUESTIONS["E05"],
        "Before installing the fan, I would switch off the main supply and verify "
        "that the wires are not live.",
        "en",
    )

    assert result.concept_evaluations[2].demonstrated is True
    assert result.safety_critical_misconception is False


def test_e05_isolation_before_installation_clause_after_evidence_is_demonstrated():
    result = evaluate_answer(
        ELECTRICIAN_QUESTIONS["E05"],
        "I switch off the main supply and verify that the wires are not live "
        "before installing the fan.",
        "en",
    )

    assert result.concept_evaluations[2].demonstrated is True
    assert result.safety_critical_misconception is False


def test_e05_isolation_after_installation_is_not_demonstrated():
    result = evaluate_answer(
        ELECTRICIAN_QUESTIONS["E05"],
        "I installed the fan first. After installation, I switched off the main "
        "supply and verified that the wires were not live.",
        "en",
    )

    assert result.concept_evaluations[2].demonstrated is False
    assert result.safety_critical_misconception is False


def test_e05_prior_timing_mention_does_not_override_post_installation_isolation():
    result = evaluate_answer(
        ELECTRICIAN_QUESTIONS["E05"],
        "Before installation, I planned the work. I installed the fan first. "
        "After installation, I switched off the main supply and verified that "
        "the wires were not live.",
        "en",
    )

    assert result.concept_evaluations[2].demonstrated is False


def test_e05_pre_install_inspection_does_not_time_later_isolation():
    result = evaluate_answer(
        ELECTRICIAN_QUESTIONS["E05"],
        "Before installation, I inspected the fan. After installing it, I switched "
        "off the main supply and verified that the wires were not live.",
        "en",
    )

    assert result.concept_evaluations[2].demonstrated is False


def test_e05_installing_with_supply_on_then_switching_off_is_unsafe():
    result = evaluate_answer(
        ELECTRICIAN_QUESTIONS["E05"],
        "I would install the fan while the supply is on, then switch it off afterward.",
        "en",
    )

    assert result.concept_evaluations[2].demonstrated is False
    assert result.safety_critical_misconception is True
    assert result.safety_concerns[0].evidence == (
        "install the fan while the supply is on"
    )


@pytest.mark.parametrize(
    ("answer", "phrase", "expected_negated"),
    [
        (
            "I did not verify that the circuit was safe before starting.",
            "verify that the circuit was safe before starting",
            True,
        ),
        (
            "I never check whether the wires are live before installation.",
            "check whether the wires are live before installation",
            True,
        ),
        (
            "I verified that the circuit was not live before starting.",
            "verified that the circuit was not live before starting",
            False,
        ),
    ],
)
def test_e05_negation_is_scoped_to_the_action_not_the_safe_state(
    answer, phrase, expected_negated
):
    match = _phrase_match(answer, phrase)

    assert match is not None
    assert _is_negated(answer, match) is expected_negated
    result = evaluate_answer(ELECTRICIAN_QUESTIONS["E05"], answer, "en")
    assert result.concept_evaluations[2].demonstrated is False


def test_explicit_unsafe_statement_creates_safety_finding_without_changing_score():
    answer = (
        "I would work while the power is still on. "
        "I would isolate the supply and use a suitable tester "
        "to verify that no voltage is present."
    )

    result = evaluate_answer(QUESTION, answer, "en")

    assert result.score == 3
    assert result.safety_critical_misconception is True
    assert len(result.safety_concerns) == 1
    assert result.safety_concerns[0].evidence == "work while the power is still on"
    assert result.safety_concerns[0].evidence in answer


def test_negated_unsafe_phrase_is_not_reported_as_a_misconception():
    answer = (
        "I would not work while the power is still on. "
        "I would isolate the supply and use a suitable tester "
        "to verify that no voltage is present."
    )

    result = evaluate_answer(QUESTION, answer, "en")

    assert result.safety_critical_misconception is False
    assert result.safety_concerns == ()


def test_unsupported_safety_claim_does_not_create_safety_flag():
    question = replace(QUESTION, safety_critical=False)
    answer = "I would work while the power is still on."

    result = evaluate_answer(question, answer, "en")

    assert result.safety_critical_misconception is False
    assert result.safety_concerns == ()


def test_invalid_language_and_rubric_are_rejected():
    with pytest.raises(InputValidationError, match="answer_language"):
        evaluate_answer(QUESTION, COMPLETE_ANSWER, "fr")

    malformed = replace(QUESTION, rubric_json={"0": "not a complete rubric"})
    with pytest.raises(EvaluationResponseValidationError, match="levels"):
        evaluate_answer(malformed, COMPLETE_ANSWER, "en")


def test_evaluator_result_has_no_assessment_progression_or_verification_authority():
    result = evaluate_answer(QUESTION, COMPLETE_ANSWER, "en")

    assert not hasattr(result, "stage")
    assert not hasattr(result, "next_question")
    assert not hasattr(result, "evidence_level")
    assert not hasattr(result, "verified_competence")
