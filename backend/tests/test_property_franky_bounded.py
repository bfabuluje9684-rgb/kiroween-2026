# Feature: frankysense-game, Property 3: Franky stage is bounded at 5

"""
Property test: Franky stage is always between 1 and 5 (inclusive),
no matter how many wrong answers are submitted in a session.

Validates: Requirements 4.1, 5.1
"""

import threading
import time
import uuid

import pytest
from hypothesis import given, settings, HealthCheck
from hypothesis import strategies as st

from session_manager import Session, Question
from answer_validator import validate_answer


def make_session():
    """
    Build a fresh 10-question session where every question has
    correct_index=0.  Submitting selected_option=1 always gives a
    wrong answer.
    """
    questions = [
        Question(
            index=i,
            text=f"Q{i}",
            options=["A", "B", "C", "D"],
            correct_index=0,
            feedback="OK",
            topic="variables",
            source="bank",
        )
        for i in range(10)
    ]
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


@given(n_submissions=st.integers(min_value=1, max_value=10))
@settings(max_examples=100, suppress_health_check=[HealthCheck.function_scoped_fixture])
def test_franky_stage_bounded_at_5(n_submissions):
    """
    Property 3 — Franky stage is bounded at 5.

    For any sequence of wrong-answer submissions (1 to 10 questions),
    every response must satisfy 1 <= franky_stage <= 5.

    Validates: Requirements 4.1, 5.1
    """
    session = make_session()

    for i in range(n_submissions):
        # Stop submitting once the session has ended; the validator
        # would reject any further submissions with "session_ended".
        if session.state != "active":
            break

        response = validate_answer(session, question_index=i, selected_option=1)

        # The submission must succeed (no error key).
        assert "error" not in response, (
            f"Unexpected error on question {i}: {response['error']}"
        )

        stage = response["franky_stage"]
        assert 1 <= stage <= 5, (
            f"franky_stage={stage} is out of bounds [1, 5] after {i + 1} wrong answer(s)"
        )
