# Feature: frankysense-game, Property 12: missed_topics mirrors Wrong_Answer topics in order

"""
Property 12: missed_topics mirrors Wrong_Answer topics in order.

After each answer submission, response["missed_topics"] must be an ordered
list that exactly mirrors the topic of every wrong answer submitted so far,
in submission order.

Two invariants are checked after every submission (while the session is
still active and the submission succeeded):

  1. len(response["missed_topics"]) == number of wrong answers submitted so far
  2. response["missed_topics"][i] == topic of the i-th wrong answer submitted
     (0-based, in submission order)

Validates: Requirements 15.1, 15.4
"""

import threading
import time
import uuid

from hypothesis import given, settings
from hypothesis import strategies as st

from answer_validator import validate_answer
from session_manager import Question, Session


# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

TOPICS = ["variables", "data_types", "conditions", "loops", "functions", "lists"]


# ---------------------------------------------------------------------------
# Helper
# ---------------------------------------------------------------------------

def make_session(topic_per_question: list) -> Session:
    """
    Build a fresh in-memory 10-question Session.

    Each question uses correct_index=0 so that:
      - submitting option 0  → correct
      - submitting option 1  → wrong

    topic_per_question is a list of up to 10 topic strings assigned in order.
    If fewer than 10 entries are supplied, remaining questions get a default topic.
    """
    questions = []
    for i in range(10):
        topic = topic_per_question[i] if i < len(topic_per_question) else "variables"
        questions.append(
            Question(
                index=i,
                text=f"Q{i}",
                options=["A", "B", "C", "D"],
                correct_index=0,   # option 0 is always correct
                feedback="Feedback",
                topic=topic,
                source="bank",
            )
        )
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
    # A list of (is_correct, topic) tuples.  is_correct=True means submit
    # the correct option (0); False means submit the wrong option (1).
    # min_size=1 ensures at least one submission is exercised.
    submissions=st.lists(
        st.tuples(st.booleans(), st.sampled_from(TOPICS)),
        min_size=1,
        max_size=10,
    )
)
@settings(max_examples=200)
def test_missed_topics_mirrors_wrong_answer_topics_in_order(submissions):
    """
    **Validates: Requirements 15.1, 15.4**

    Property 12: missed_topics mirrors Wrong_Answer topics in order.

    After each answer submission the response must carry a missed_topics list
    whose length equals the running count of wrong answers and whose i-th
    element equals the topic of the i-th wrong answer, in submission order.
    """
    topics = [topic for _, topic in submissions]
    session = make_session(topics)

    # Maintain the ground-truth list of wrong-answer topics independently.
    expected_missed: list = []

    for q_index, (is_correct, _topic) in enumerate(submissions):
        # Stop as soon as the session ends — no further submissions are valid.
        if session.state != "active":
            break

        selected_option = 0 if is_correct else 1  # 0 = correct, 1 = wrong

        response = validate_answer(session, q_index, selected_option)

        # A well-formed in-sequence submission must never return an error.
        assert "error" not in response, (
            f"Unexpected error at q_index={q_index}: {response['error']}"
        )

        # Track the expected missed list ourselves.
        if not is_correct:
            expected_missed.append(_topic)

        # --- Invariant 1: length matches wrong count so far ---
        assert len(response["missed_topics"]) == len(expected_missed), (
            f"q_index={q_index}, is_correct={is_correct}: "
            f"expected len(missed_topics)={len(expected_missed)}, "
            f"got {len(response['missed_topics'])}"
        )

        # --- Invariant 2: each entry matches the i-th wrong answer's topic ---
        for i, expected_topic in enumerate(expected_missed):
            assert response["missed_topics"][i] == expected_topic, (
                f"q_index={q_index}: missed_topics[{i}] should be "
                f"'{expected_topic}', got '{response['missed_topics'][i]}'; "
                f"full missed_topics={response['missed_topics']}, "
                f"expected={expected_missed}"
            )
