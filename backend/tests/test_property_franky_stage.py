# Feature: frankysense-game, Property 2: Franky stage increments only on wrong answers

"""
Property 2: Franky stage increments only on wrong answers.

After each answer submission, franky_stage must equal 1 + number of wrong
answers submitted so far, capped at 5.

Validates: Requirements 4.1, 4.4
"""

import threading
import time
import uuid

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from answer_validator import validate_answer
from session_manager import Question, Session


# ---------------------------------------------------------------------------
# Helper
# ---------------------------------------------------------------------------

def make_session(n_questions: int = 10) -> Session:
    """Build a fresh in-memory session with n_questions dummy questions."""
    questions = [
        Question(
            index=i,
            text=f"Q{i}",
            options=["A", "B", "C", "D"],
            correct_index=0,   # option index 0 ("A") is always correct
            feedback="OK",
            topic="variables",
            source="bank",
        )
        for i in range(n_questions)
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
    # A list of booleans: True = correct answer (option 0), False = wrong (option 1).
    # We generate between 1 and 10 entries so we always have at least one submission.
    answers=st.lists(st.booleans(), min_size=1, max_size=10),
)
@settings(max_examples=200)
def test_franky_stage_increments_only_on_wrong_answers(answers):
    """
    **Validates: Requirements 4.1, 4.4**

    Property: after every submission, franky_stage == 1 + wrong_count_so_far,
    capped at 5.  Correct answers must leave the stage unchanged.
    """
    session = make_session(n_questions=10)
    wrong_so_far = 0

    for q_index, is_correct in enumerate(answers):
        # Once the session ends (game_over reached), validate_answer will
        # return an error for subsequent calls — stop submitting.
        if session.state != "active":
            break

        selected_option = 0 if is_correct else 1   # 0 = correct, 1 = wrong

        result = validate_answer(session, q_index, selected_option)

        # validate_answer should not return an error for a valid in-sequence submission
        assert "error" not in result, (
            f"Unexpected error at q_index={q_index}: {result['error']}"
        )

        if not is_correct:
            wrong_so_far += 1

        expected_stage = min(1 + wrong_so_far, 5)
        assert result["franky_stage"] == expected_stage, (
            f"q_index={q_index}, is_correct={is_correct}, "
            f"wrong_so_far={wrong_so_far}: "
            f"expected franky_stage={expected_stage}, got {result['franky_stage']}"
        )
