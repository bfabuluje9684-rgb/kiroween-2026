# Feature: frankysense-game, Property 6: No duplicate questions per session
"""
Property 6: No duplicate questions per session
Validates: Requirements 13.1, 13.4

For any generated session, every question in the 10-question list has a
distinct `text` value.

The test mocks `ai_client.generate_question` so no real API calls are made.
Hypothesis generates varied sets of unique question texts and option strings,
feeding them through the full `generate_questions("ai_allowed")` pipeline to
confirm the deduplication pass holds under all generated inputs.
"""

from unittest.mock import patch

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

import question_generator


# ---------------------------------------------------------------------------
# Strategies
# ---------------------------------------------------------------------------

TOPICS = ["variables", "data_types", "conditions", "loops", "functions", "lists"]


def _unique_strings(min_size: int, min_len: int = 3) -> st.SearchStrategy:
    """Return a strategy that produces a list of `min_size` distinct strings."""
    return st.lists(
        st.text(
            alphabet=st.characters(
                whitelist_categories=("Ll", "Lu", "Nd"),
                whitelist_characters=" _",
            ),
            min_size=min_len,
            max_size=40,
        ),
        min_size=min_size,
        max_size=min_size,
        unique=True,
    )


@st.composite
def ai_response_strategy(draw) -> dict:
    """
    Generate a single valid AI response dict.

    The text is drawn from a shared pool so the caller can ensure uniqueness
    across all 10 slots (see `ten_unique_ai_responses`).
    """
    text = draw(st.text(min_size=5, max_size=80).filter(lambda s: s.strip()))
    options = draw(_unique_strings(4, min_len=2))
    correct_index = draw(st.integers(min_value=0, max_value=3))
    feedback = draw(st.text(min_size=5, max_size=100).filter(lambda s: s.strip()))
    topic = draw(st.sampled_from(TOPICS))

    return {
        "text": text,
        "options": options,
        "correct_index": correct_index,
        "feedback": feedback,
        "topic": topic,
    }


@st.composite
def ten_unique_ai_responses(draw) -> list[dict]:
    """
    Generate exactly 10 AI response dicts whose `text` values are all distinct.

    Using 10 unique texts means: if the generator returns all 10 from the AI
    without any bank fallback or dedup replacement, the texts must still be
    unique.  If some slots fall back to the bank (because the mock raises or
    returns invalid data) the bank itself guarantees uniqueness through the
    dedup pass — but here we always provide valid mocked responses so the AI
    path is exercised.
    """
    # Draw 10 distinct texts up front.
    texts = draw(
        st.lists(
            st.text(min_size=5, max_size=80).filter(lambda s: bool(s.strip())),
            min_size=10,
            max_size=10,
            unique=True,
        )
    )

    responses = []
    for text in texts:
        options = draw(_unique_strings(4, min_len=2))
        correct_index = draw(st.integers(min_value=0, max_value=3))
        feedback = draw(
            st.text(min_size=5, max_size=100).filter(lambda s: bool(s.strip()))
        )
        topic = draw(st.sampled_from(TOPICS))
        responses.append(
            {
                "text": text,
                "options": options,
                "correct_index": correct_index,
                "feedback": feedback,
                "topic": topic,
            }
        )

    return responses


# ---------------------------------------------------------------------------
# Property test
# ---------------------------------------------------------------------------


@settings(max_examples=100)
@given(ai_responses=ten_unique_ai_responses())
def test_no_duplicate_question_texts(ai_responses: list[dict]):
    """
    Property 6: No duplicate questions per session.

    For any list of 10 mocked AI responses with unique texts, calling
    `generate_questions("ai_allowed")` must return 10 Question objects whose
    `text` values are all distinct.

    Validates: Requirements 13.1, 13.4
    """
    # Build a counter so the mock returns successive responses as the
    # ThreadPoolExecutor calls `ai_client.generate_question` for each slot.
    # Because threads call the mock concurrently, we use a list as a
    # thread-safe pop source (list.pop is GIL-protected in CPython).
    response_pool = list(ai_responses)  # 10 items

    def mock_generate_question(topic: str) -> dict:  # noqa: ARG001
        # Return the next response regardless of topic; texts are unique across
        # the pool so whichever slot claims a response, the dedup pass still
        # finds all texts distinct.
        return response_pool.pop()

    with patch("question_generator.ai_client.generate_question", side_effect=mock_generate_question):
        questions = question_generator.generate_questions("ai_allowed")

    # --- Assertions ---
    assert len(questions) == 10, (
        f"Expected 10 questions, got {len(questions)}"
    )

    texts = [q.text for q in questions]
    unique_texts = set(texts)

    assert len(unique_texts) == len(texts), (
        f"Duplicate question texts found: "
        f"{[t for t in texts if texts.count(t) > 1]}"
    )
