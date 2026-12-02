"""
Property-based tests for question_generator.py — Property 8.

# Feature: frankysense-game, Property 8: Every session covers all six topics

For any session of 10 questions, the set of `topic` values across all
questions contains all six Python topics:
    {"variables", "data_types", "conditions", "loops", "functions", "lists"}

Validates: Requirements 7.1, 7.2
"""

from unittest.mock import patch, MagicMock

import pytest
from hypothesis import given, settings, HealthCheck
from hypothesis import strategies as st

import question_generator

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

_ALL_TOPICS = ["variables", "data_types", "conditions", "loops", "functions", "lists"]
_EXPECTED_TOPIC_SET = set(_ALL_TOPICS)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _make_ai_response(topic: str, seed: int) -> dict:
    """
    Build a minimal valid AI response dict for a given topic.

    The question text includes both the topic and a seed so that
    each call produces a distinct text value, satisfying the dedup
    check in generate_questions without consuming real bank entries.
    """
    return {
        "text": f"What is a {topic} question #{seed}?",
        "options": [
            f"{topic}_option_A_{seed}",
            f"{topic}_option_B_{seed}",
            f"{topic}_option_C_{seed}",
            f"{topic}_option_D_{seed}",
        ],
        "correct_index": 0,
        "feedback": f"Because {topic} works this way (seed={seed}).",
        "topic": topic,
    }


# ---------------------------------------------------------------------------
# Strategy
# ---------------------------------------------------------------------------

# A strategy that generates an integer seed used to vary the mock AI
# responses across Hypothesis runs, keeping each generated question text
# unique while still being deterministic within a single example.
_seed_strategy = st.integers(min_value=0, max_value=10_000)


# ---------------------------------------------------------------------------
# Property 8 — ai_allowed mode
# ---------------------------------------------------------------------------

@given(seed=_seed_strategy)
@settings(max_examples=100, suppress_health_check=[HealthCheck.function_scoped_fixture])
def test_property8_all_six_topics_covered_ai_allowed(seed):
    """
    # Feature: frankysense-game, Property 8: Every session covers all six topics

    For any call to generate_questions("ai_allowed") with mocked AI responses,
    the set of topic values across the returned 10 questions equals exactly
    {"variables", "data_types", "conditions", "loops", "functions", "lists"}.

    Validates: Requirements 7.1, 7.2
    """
    # Track a per-call counter so each individual ai_client.generate_question
    # invocation returns a question with a unique text string.
    call_count = {"n": 0}

    def mock_generate_question(topic: str) -> dict:
        call_count["n"] += 1
        return _make_ai_response(topic, seed * 1000 + call_count["n"])

    # Patch ai_client.generate_question inside question_generator's namespace
    # so the ThreadPoolExecutor workers call our mock instead of the real API.
    with patch("question_generator.ai_client.generate_question", side_effect=mock_generate_question):
        questions = question_generator.generate_questions("ai_allowed")

    # Property assertion: exactly all six topics must appear.
    topic_set = {q.topic for q in questions}
    assert topic_set == _EXPECTED_TOPIC_SET, (
        f"Expected topics {_EXPECTED_TOPIC_SET}, got {topic_set}. "
        f"seed={seed}"
    )
    # Confirm we got exactly 10 questions.
    assert len(questions) == 10, f"Expected 10 questions, got {len(questions)}"


# ---------------------------------------------------------------------------
# Property 8 — bank_only mode
# ---------------------------------------------------------------------------

@given(seed=_seed_strategy)
@settings(max_examples=100, suppress_health_check=[HealthCheck.function_scoped_fixture])
def test_property8_all_six_topics_covered_bank_only(seed):
    """
    # Feature: frankysense-game, Property 8: Every session covers all six topics

    For any call to generate_questions("bank_only"), the set of topic values
    across the returned 10 questions equals exactly
    {"variables", "data_types", "conditions", "loops", "functions", "lists"}.

    Bank-only mode uses the same slot-assignment algorithm as ai_allowed, so
    all-topic coverage is guaranteed regardless of the question source.

    Validates: Requirements 7.1, 7.2
    """
    # In bank_only mode no AI calls are made, but we still want stable
    # results; we don't patch ai_client here to prove it is never called.
    questions = question_generator.generate_questions("bank_only")

    topic_set = {q.topic for q in questions}
    assert topic_set == _EXPECTED_TOPIC_SET, (
        f"Expected topics {_EXPECTED_TOPIC_SET}, got {topic_set}. "
        f"seed={seed} (bank_only)"
    )
    assert len(questions) == 10, f"Expected 10 questions, got {len(questions)}"
