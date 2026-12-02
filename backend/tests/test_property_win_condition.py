# Feature: frankysense-game, Property 5: Win condition requires all questions answered before Stage 5

"""
Property 5: Win condition requires all questions answered before Stage 5.

A session ends as "win" if and only if the player answers all 10 questions
with at most 3 wrong answers (franky_stage reaches at most 4).  If the player
accumulates 4 wrong answers the session ends as "game_over" before all 10
questions are answered.

Validates: Requirements 6.1, 5.1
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
    Build a fresh 10-question session.

    Every question has correct_index=0, so:
    - submitting selected_option=0  → correct answer
    - submitting selected_option=1  → wrong answer
    Topics cycle through the six valid values so missed_topics content is realistic.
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


def _distribute_wrongs(n_wrong: int, n_questions: int) -> list:
    """
    Return a list of ``n_questions`` booleans where exactly ``n_wrong`` of
    them are False (wrong) and the rest are True (correct).

    Wrong answers are placed at the last ``n_wrong`` positions so that the
    session runs as long as possible before hitting game_over — this tests
    edge cases where the 4th wrong answer falls on the last possible question.
    Placing them at the end also guarantees that sessions with n_wrong <= 3
    always answer all 10 questions.
    """
    answers = [True] * n_questions          # start all correct
    for i in range(n_wrong):
        # Place wrongs from position (n_questions - n_wrong) onwards.
        answers[n_questions - n_wrong + i] = False
    return answers


# ---------------------------------------------------------------------------
# Property test
# ---------------------------------------------------------------------------

@given(n_wrong=st.integers(min_value=0, max_value=9))
@settings(max_examples=100, suppress_health_check=[HealthCheck.function_scoped_fixture])
def test_win_condition_property(n_wrong):
    """
    **Validates: Requirements 6.1, 5.1**

    Property 5 — Win condition requires all questions answered before Stage 5.

    For every possible wrong-answer count 0-9:
    - If n_wrong <= 3, the player answers all 10 questions and the session
      ends as "win".
    - If n_wrong >= 4, the session ends as "game_over" (the 4th wrong answer
      triggers Stage 5 before all questions are answered).

    The test plays out the full sequence of answers and asserts the final
    session_state matches the expected outcome.
    """
    session = make_session()

    # Determine the answer sequence: False = wrong (option 1), True = correct (option 0).
    # We spread wrong answers across the 10-question sequence so that sessions
    # with n_wrong >= 4 terminate early as game_over.
    answers = _distribute_wrongs(n_wrong, n_questions=10)

    last_response = None

    for q_index, is_correct in enumerate(answers):
        if session.state != "active":
            # Session already ended; stop submitting.
            break

        selected_option = 0 if is_correct else 1

        response = validate_answer(session, q_index, selected_option)

        # validate_answer must not return an error for a valid in-sequence submission.
        assert "error" not in response, (
            f"n_wrong={n_wrong}, q_index={q_index}: unexpected error '{response.get('error')}'"
        )

        last_response = response

    # --- Assert the correct terminal state ---

    if n_wrong <= 3:
        # All 10 questions were answered; session must be "win".
        assert session.state == "win", (
            f"n_wrong={n_wrong} (<= 3): expected session.state='win', got '{session.state}'"
        )
        assert last_response is not None
        assert last_response["session_state"] == "win", (
            f"n_wrong={n_wrong}: last response session_state={last_response['session_state']!r}"
        )
        # With n_wrong <= 3, all 10 questions were attempted.
        assert session.correct_count + session.wrong_count == 10, (
            f"n_wrong={n_wrong}: expected 10 total answers, "
            f"got {session.correct_count + session.wrong_count}"
        )
        assert session.wrong_count == n_wrong, (
            f"n_wrong={n_wrong}: session.wrong_count={session.wrong_count}"
        )
        assert session.franky_stage <= 4, (
            f"n_wrong={n_wrong}: franky_stage={session.franky_stage} should be <= 4 for a win"
        )
    else:
        # 4 or more wrong answers; session must end as "game_over" at Stage 5.
        assert session.state == "game_over", (
            f"n_wrong={n_wrong} (>= 4): expected session.state='game_over', got '{session.state}'"
        )
        assert last_response is not None
        assert last_response["session_state"] == "game_over", (
            f"n_wrong={n_wrong}: last response session_state={last_response['session_state']!r}"
        )
        assert session.franky_stage == 5, (
            f"n_wrong={n_wrong}: franky_stage={session.franky_stage} should be 5 at game_over"
        )
        # Fewer than 10 questions were answered (session ended at the 4th wrong answer).
        assert session.wrong_count == 4, (
            f"n_wrong={n_wrong}: session ended at wrong_count={session.wrong_count}, expected 4"
        )
