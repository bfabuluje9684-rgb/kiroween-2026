# Feature: frankysense-game, Property 1: Answer validation never delegates to AI
"""
Property 1: Answer validation never delegates to AI.

validate_answer() must resolve correctness from the stored correct_index alone.
No call to ai_client.generate_question (or any other AI service function)
should ever occur during the execution of validate_answer().

Validates: Requirements 3.1, 3.2
"""

import threading
import time
import uuid
from unittest.mock import MagicMock, patch

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from answer_validator import validate_answer
from session_manager import Question, Session

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

TOPICS = ["variables", "data_types", "conditions", "loops", "functions", "lists"]


def make_question(index, correct_index, topic="variables", feedback="Good job!"):
    return Question(
        index=index,
        text=f"Question {index}",
        options=["A", "B", "C", "D"],
        correct_index=correct_index,
        feedback=feedback,
        topic=topic,
        source="bank",
    )


def make_session(questions):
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
# Property 1: validate_answer never calls ai_client.generate_question
# ---------------------------------------------------------------------------

@given(
    correct_index=st.integers(min_value=0, max_value=3),
    selected_option=st.integers(min_value=0, max_value=3),
)
@settings(max_examples=100)
def test_validate_answer_never_calls_ai(correct_index, selected_option):
    """
    For any combination of correct_index (0–3) and selected_option (0–3),
    validate_answer must complete without ever invoking
    ai_client.generate_question.
    """
    questions = [make_question(i, correct_index) for i in range(10)]
    session = make_session(questions)

    mock_generate = MagicMock()

    with patch("ai_client.generate_question", mock_generate):
        result = validate_answer(session, 0, selected_option)

    # The patch guarantees any call would be recorded.  Zero calls means
    # validate_answer stayed entirely within its own deterministic logic.
    assert mock_generate.call_count == 0, (
        f"ai_client.generate_question was called {mock_generate.call_count} time(s) "
        f"during validate_answer(session, 0, {selected_option}) "
        f"with correct_index={correct_index}"
    )

    # Sanity-check: the response must be a dict with the expected shape.
    assert isinstance(result, dict)
    assert "result" in result or "error" in result
    # correct_index must never leak into the response.
    assert "correct_index" not in result
