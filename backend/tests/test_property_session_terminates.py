# Feature: frankysense-game, Property 4: Session terminates at Stage 5
"""
Property 4: Session terminates at Stage 5
Validates: Requirements 5.1, 10.4

After exactly 4 wrong answers the session state must be "game_over" and
Franky's stage must be 5.  Any further submission must be rejected with
{"error": "session_ended"} and the session state must remain "game_over".

Hypothesis drives the question text, options, and correct_index so the
property holds across varied question content rather than a single hard-coded
fixture.
"""

import threading

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from answer_validator import validate_answer
from session_manager import Question, Session


# ---------------------------------------------------------------------------
# Strategies
# ---------------------------------------------------------------------------

TOPICS = ["variables", "data_types", "conditions", "loops", "functions", "lists"]


@st.composite
def session_strategy(draw) -> Session:
    """
    Build a 10-question Session whose correct_index values are drawn from
    Hypothesis so the wrong-answer choice (always option 1) is genuinely
    wrong regardless of which option index is correct.

    correct_index is drawn from {0, 2, 3} when selected_option is 1, but
    for maximum generality we let it be any value 0-3 (including 1) since
    the test always submits option 1 as wrong; if correct_index happens to
    be 1 for a question that wouldn't reach that question it doesn't matter,
    and in practice only questions 0-3 are submitted.
    """
    # Draw a correct_index per question so they can vary independently.
    correct_indices = draw(
        st.lists(
            st.integers(min_value=0, max_value=3),
            min_size=10,
            max_size=10,
        )
    )

    questions = [
        Question(
            index=i,
            text=f"Question {i}",
            options=["option_0", "option_1", "option_2", "option_3"],
            correct_index=correct_indices[i],
            feedback=f"Feedback for question {i}",
            topic=TOPICS[i % len(TOPICS)],
            source="bank",
        )
        for i in range(10)
    ]

    return Session(
        session_id="test-session",
        questions=questions,
        current_index=0,
        franky_stage=1,
        correct_count=0,
        wrong_count=0,
        state="active",
        answered=set(),
        missed_topics=[],
        last_activity=0.0,
        lock=threading.Lock(),
    )


# ---------------------------------------------------------------------------
# Property test
# ---------------------------------------------------------------------------


@settings(max_examples=100)
@given(session=session_strategy())
def test_session_terminates_at_stage_5(session: Session):
    """
    Property 4: Session terminates at Stage 5.

    Submit 4 wrong answers in sequence (questions 0-3).  The 4th wrong answer
    must push Franky to Stage 5 and set session_state to "game_over".  A
    5th submission (question 4) must be rejected with {"error": "session_ended"}
    and the session state must still be "game_over".

    The wrong option is always 1.  For the rare case where correct_index==1,
    the submission counts as *correct* for that question, so we need to handle
    that: we always submit option index 1; whether it's wrong depends on the
    drawn correct_index.

    However, the property is specifically about reaching Stage 5 via 4 wrong
    answers.  To guarantee exactly 4 wrong answers we force correct_index != 1
    for questions 0-3 by filtering in the strategy — but to keep it simple we
    instead submit the option that is NOT the correct_index for each of the
    first 4 questions, computed at test time.

    Validates: Requirements 5.1, 10.4
    """
    # For each of the first 4 questions choose an option that is definitely
    # wrong (i.e. != correct_index).
    def wrong_option_for(q: Question) -> int:
        """Return the smallest option index that is not the correct answer."""
        for opt in range(4):
            if opt != q.correct_index:
                return opt
        # Unreachable: there are always 3 wrong options out of 4.
        raise AssertionError("Could not find a wrong option — this should never happen")

    # Submit 4 wrong answers.
    for i in range(4):
        wrong_opt = wrong_option_for(session.questions[i])
        result = validate_answer(session, i, wrong_opt)

        # Must not be an error response.
        assert "error" not in result, (
            f"Question {i}: unexpected error '{result.get('error')}'"
        )
        assert result["result"] == "wrong", (
            f"Question {i}: expected 'wrong', got '{result['result']}'"
        )

    # After the 4th wrong answer the session must be game_over at Stage 5.
    assert session.state == "game_over", (
        f"Expected session.state='game_over' after 4 wrong answers, got '{session.state}'"
    )
    assert session.franky_stage == 5, (
        f"Expected franky_stage=5, got {session.franky_stage}"
    )
    assert result["session_state"] == "game_over", (
        f"4th answer response: expected session_state='game_over', "
        f"got '{result['session_state']}'"
    )

    # A 5th submission on question 4 must be rejected with session_ended.
    fifth_result = validate_answer(session, 4, 0)

    assert fifth_result.get("error") == "session_ended", (
        f"Expected error='session_ended' for 5th submission, got {fifth_result}"
    )
    assert fifth_result.get("session_state") == "game_over", (
        f"Expected session_state='game_over' in error response, got {fifth_result}"
    )

    # Session state must be unchanged after the rejected submission.
    assert session.state == "game_over", (
        f"Session state mutated after a rejected submission: '{session.state}'"
    )
