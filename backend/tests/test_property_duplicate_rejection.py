# Feature: frankysense-game, Property 10: Already-answered questions are rejected

"""
Property 10: Already-answered questions are rejected.

Submitting the same question_index a second time must always return
{"error": "question_already_answered"}, must leave session.state
unchanged, and must not alter the running totals (correct_count +
wrong_count).

Validates: Requirements 10.3
"""

import threading
import time
import uuid

from hypothesis import given, settings, HealthCheck
from hypothesis import strategies as st

from session_manager import Session, Question
from answer_validator import validate_answer


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

TOPICS = ["variables", "data_types", "conditions", "loops", "functions", "lists"]


def make_session() -> Session:
    """
    Build a fresh 10-question session where correct_index is always 0.

    - selected_option=0  → correct answer
    - selected_option=1  → wrong answer
    """
    questions = [
        Question(
            index=i,
            text=f"Q{i}",
            options=["Correct", "Wrong", "C", "D"],
            correct_index=0,
            feedback="Study this topic.",
            topic=TOPICS[i % len(TOPICS)],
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


# ---------------------------------------------------------------------------
# Property test
# ---------------------------------------------------------------------------

@given(
    # First submission: any valid option (0-3)
    option_first=st.integers(min_value=0, max_value=3),
    # Second submission: any valid option (0-3), independently chosen
    option_second=st.integers(min_value=0, max_value=3),
)
@settings(max_examples=100, suppress_health_check=[HealthCheck.function_scoped_fixture])
def test_duplicate_submission_rejected(option_first, option_second):
    """
    **Validates: Requirements 10.3**

    Property 10 — Already-answered questions are rejected.

    For any combination of valid option values:
    1. The first call to validate_answer for question 0 must succeed
       (no "error" key in the response).
    2. A second call for the same question_index (0) must return
       {"error": "question_already_answered"}.
    3. session.state after the second call must equal session.state
       after the first call (unchanged).
    4. session.correct_count + session.wrong_count after the second
       call must equal the total after the first call (unchanged).
    """
    session = make_session()

    # --- First submission (question index 0) ---
    first_response = validate_answer(session, 0, option_first)

    assert "error" not in first_response, (
        f"First submission failed unexpectedly: {first_response}"
    )

    # Capture state immediately after the first (valid) submission.
    state_after_first = session.state
    total_after_first = session.correct_count + session.wrong_count

    # --- Second submission — same question index (0) ---
    second_response = validate_answer(session, 0, option_second)

    # The second call must be rejected with the duplicate error code.
    assert second_response == {"error": "question_already_answered"}, (
        f"Expected {{'error': 'question_already_answered'}}, "
        f"got {second_response!r} "
        f"(option_first={option_first}, option_second={option_second})"
    )

    # session.state must not have changed.
    assert session.state == state_after_first, (
        f"session.state changed from {state_after_first!r} to "
        f"{session.state!r} after duplicate submission "
        f"(option_first={option_first}, option_second={option_second})"
    )

    # Counts must not have changed.
    total_after_second = session.correct_count + session.wrong_count
    assert total_after_second == total_after_first, (
        f"Answer count changed from {total_after_first} to "
        f"{total_after_second} after duplicate submission "
        f"(option_first={option_first}, option_second={option_second})"
    )
