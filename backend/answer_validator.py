"""
answer_validator.py — Algorithm 2: Answer validation and session state mutation.

This module is the ONLY place that reads question.correct_index.
It never delegates grading to the AI service.
The correct_index is never included in any return value.
"""

import time

from session_manager import Session, Question

# Default feedback returned when a question has no stored feedback text.
DEFAULT_FEEDBACK = "Review this topic to strengthen your understanding."


def validate_answer(session: Session, question_index: int, selected_option) -> dict:
    """
    Validate the player's answer and mutate session state atomically.

    Parameters
    ----------
    session        : The active Session object (looked up by the route handler).
    question_index : The 0-based index of the question being answered.
    selected_option: The player's chosen option (must be an integer 0-3).

    Returns
    -------
    A dict that is either:
      - An error dict  {"error": "<code>", ...}  — the route handler maps this to 4xx.
      - A success dict with result, feedback, stage, counts, and next_question.

    The key correct_index is NEVER present in any return value.
    """

    # -------------------------------------------------------------------
    # Pre-lock validation — no lock needed; these checks are read-only and
    # don't touch shared state.
    # -------------------------------------------------------------------

    # bool is a subclass of int in Python, so `isinstance(True, int)` is True.
    # We must reject booleans explicitly before the integer range check.
    if isinstance(selected_option, bool) or not isinstance(selected_option, int) or not (0 <= selected_option <= 3):
        return {"error": "invalid_option"}

    # -------------------------------------------------------------------
    # State mutation — all reads and writes of session fields happen inside
    # the per-session lock so two simultaneous requests cannot corrupt state.
    # We capture every value we need to build the response BEFORE releasing
    # the lock, so the return statements below are outside the lock and
    # therefore never block other requests.
    # -------------------------------------------------------------------
    with session.lock:

        # Reject if the session has already ended (game_over or win).
        if session.state != "active":
            return {"error": "session_ended", "session_state": session.state}

        # Reject duplicate submissions for the same question index.
        # This check must come before the out-of-order check: once a question
        # is answered, current_index advances, so a re-submission of an
        # already-answered index would otherwise be misidentified as out-of-order
        # rather than returning the more precise "question_already_answered" error
        # (Requirement 10.3).
        if question_index in session.answered:
            return {"error": "question_already_answered"}

        # Reject out-of-order submissions — the frontend must submit questions
        # in sequence (0, 1, 2, ...).  If two requests arrive simultaneously,
        # the second will see current_index already advanced.
        if question_index != session.current_index:
            return {"error": "out_of_order"}

        # Mark this question as answered so a duplicate submission is rejected.
        session.answered.add(question_index)

        question = session.questions[question_index]

        # Determine correctness by comparing to the stored index — never AI.
        result = "correct" if selected_option == question.correct_index else "wrong"

        # Update counts and Franky's stage.
        if result == "correct":
            session.correct_count += 1
        else:
            session.wrong_count += 1
            # Cap stage at 5; stage 5 triggers game_over below.
            session.franky_stage = min(session.franky_stage + 1, 5)
            # Record the topic of this wrong answer in submission order.
            session.missed_topics.append(question.topic)

        # Advance session state.
        if session.franky_stage >= 5:
            session.state = "game_over"
        elif question_index == 9:
            # Last question answered without hitting Stage 5.
            session.state = "win"
        else:
            session.current_index += 1

        # Update last_activity inside the lock so the idle reaper sees it.
        session.last_activity = time.time()

        # Capture all values needed for the response before releasing the lock.
        # Reading these after releasing would be a data race.
        captured_state = session.state
        captured_stage = session.franky_stage
        captured_correct = session.correct_count
        captured_wrong = session.wrong_count
        captured_missed = list(session.missed_topics)   # copy so caller can't mutate
        captured_feedback = question.feedback
        # Only meaningful when state is still "active".
        captured_next_index = session.current_index if captured_state == "active" else None
        captured_questions = session.questions           # list reference; safe to read

    # Lock released here.

    # -------------------------------------------------------------------
    # Post-lock: build the response from captured values.
    # -------------------------------------------------------------------

    # Feedback fallback: if the stored feedback is empty or None, use the default.
    feedback = captured_feedback if captured_feedback else DEFAULT_FEEDBACK

    # Build next_question — correct_index is intentionally omitted.
    next_question = None
    if captured_next_index is not None:
        nq = captured_questions[captured_next_index]
        next_question = {
            "index": nq.index,
            "text": nq.text,
            "options": nq.options,
            "topic": nq.topic,
            # NOTE: correct_index is NOT included here — the frontend must never
            # receive it.  Answer grading happens only in this module.
        }

    return {
        "result": result,
        "feedback": feedback,
        "franky_stage": captured_stage,
        "correct_count": captured_correct,
        "wrong_count": captured_wrong,
        "missed_topics": captured_missed,
        "session_state": captured_state,
        "next_question": next_question,
    }
