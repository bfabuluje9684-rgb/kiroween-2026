# Feature: frankysense-game, Property 11: Feedback fallback is always non-empty
"""
Property 11: Feedback fallback is always non-empty.

validate_answer() must always return a non-empty string in the "feedback"
field, regardless of whether the question's stored feedback is None, an
empty string, or a real string.  The DEFAULT_FEEDBACK constant in
answer_validator.py covers the None/empty cases.

Validates: Requirements 3.5
"""

import threading
import time
import uuid

from hypothesis import given, settings
from hypothesis import strategies as st

from answer_validator import validate_answer
from session_manager import Question, Session


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def make_question(index: int, correct_index: int, feedback) -> Question:
    return Question(
        index=index,
        text=f"Question {index}",
        options=["A", "B", "C", "D"],
        correct_index=correct_index,
        feedback=feedback,
        topic="variables",
        source="bank",
    )


def make_session(questions: list) -> Session:
    return Session(
        session_id=str(uuid.uuid4()),
        questions=questions,
        current_index=0,
        franky_stage=1,
        correct_count=0,
        wrong_count=0,
        state="active",
        answered=set(),
        missed_topics=[],
        last_activity=time.time(),
        lock=threading.Lock(),
    )


# ---------------------------------------------------------------------------
# Property 11: feedback in the response is always a non-empty string
# ---------------------------------------------------------------------------

@given(
    feedback=st.one_of(st.none(), st.just(""), st.text(min_size=1)),
    selected_option=st.integers(min_value=0, max_value=3),
    correct_index=st.integers(min_value=0, max_value=3),
)
@settings(max_examples=100)
def test_feedback_is_always_non_empty(feedback, selected_option, correct_index):
    """
    For any combination of question feedback (None, empty string, or real
    text) and any valid selected_option, the "feedback" key in a successful
    validate_answer response must be a non-empty string (len > 0).

    This covers the DEFAULT_FEEDBACK fallback path (Requirement 3.5).
    """
    questions = [make_question(i, correct_index, feedback) for i in range(10)]
    session = make_session(questions)

    result = validate_answer(session, 0, selected_option)

    # validate_answer should always succeed for a fresh active session with
    # a valid selected_option (0–3).
    assert "error" not in result, (
        f"Unexpected error from validate_answer: {result.get('error')}"
    )

    returned_feedback = result.get("feedback")

    assert isinstance(returned_feedback, str), (
        f"Expected feedback to be a str, got {type(returned_feedback).__name__!r}. "
        f"Question feedback was {feedback!r}."
    )

    assert len(returned_feedback) > 0, (
        f"Expected non-empty feedback string, got an empty string. "
        f"Question feedback was {feedback!r}."
    )
