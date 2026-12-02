"""
routes.py — HTTP route handlers for the FrankySense game API.

Defines a Flask Blueprint named "game" with two routes:

  POST /sessions
      Starts a new game session: reaps idle sessions, checks rate limits,
      generates 10 questions, creates the session, and returns the first
      question along with initial game state.

  POST /sessions/<session_id>/answers
      Submits an answer for the current question: looks up the session,
      delegates all grading and state mutation to answer_validator, and maps
      the result dict to the appropriate HTTP status code.

This file is intentionally thin — it handles HTTP concerns only (parsing
request JSON, choosing status codes, building response dicts) and delegates
all business logic to the modules below it.  No game logic lives here.

Requirements addressed: 1.1, 1.2, 3.1, 3.3, 10.1, 10.3, 10.4
"""

from flask import Blueprint, jsonify, request

import answer_validator
import question_generator
import rate_limiter
import session_manager

# ---------------------------------------------------------------------------
# Blueprint
# ---------------------------------------------------------------------------

# A Blueprint lets app.py register these routes without importing them into
# the global Flask application object directly, keeping app.py clean and
# making these routes easy to test in isolation with a test client.
game = Blueprint("game", __name__)


# ---------------------------------------------------------------------------
# Route 1: POST /sessions
# ---------------------------------------------------------------------------

@game.route("/sessions", methods=["POST"])
def create_session():
    """
    Start a new game session and return the first question.

    Steps (Algorithm 4 → Algorithm 3 → Algorithm 1 → session creation):
      1. Reap idle sessions (Algorithm 4) so stale state doesn't accumulate.
      2. Identify the caller's IP address (set by ProxyFix in app.py).
      3. Check and consume the rate-limit budget for this IP (Algorithm 3).
      4. Generate 10 questions in parallel (Algorithm 1), using AI or the
         bank depending on the rate-limit result.
      5. Create a new Session object and store it in memory.
      6. Return 201 Created with the session ID, first question, and
         initial Franky state.

    The first question is serialised without correct_index — the frontend
    never receives that field (Requirement 3.2).
    """
    # Step 1 — lazy cleanup: remove sessions idle for more than 1 hour.
    # Called here (not in a background thread) so cleanup is dependency-free
    # and happens naturally before every new session is created (Algorithm 4).
    session_manager.reap_idle_sessions()

    # Step 2 — read the real visitor IP.  ProxyFix in app.py ensures
    # request.remote_addr is the original client IP, not a proxy IP, so the
    # per-IP rate limit (Requirement 14.1) counts actual visitors correctly.
    ip = request.remote_addr

    # Step 3 — decide whether this visitor may use the AI_Service.
    # check_and_consume increments both the per-IP hourly counter and the
    # global daily counter when it returns "ai_allowed" (Requirement 14.1–14.4).
    mode = rate_limiter.check_and_consume(ip)

    # Step 4 — generate all 10 questions.  This is the most time-consuming
    # step (up to 15 s for AI-powered sessions); question_generator handles
    # parallel fetching, timeouts, retries, and bank fallback internally.
    questions = question_generator.generate_questions(mode)

    # Step 5 — persist the new session in memory.
    session = session_manager.create_session(questions)

    # Step 6 — build the response.
    # The first question is at index 0.  correct_index is intentionally
    # omitted from the serialised question (Requirement 3.2).
    first_q = questions[0]
    response_body = {
        "session_id": session.session_id,
        "question": {
            "index": first_q.index,
            "text": first_q.text,
            "options": first_q.options,
            "topic": first_q.topic,
            # NOTE: correct_index is NOT included here; the backend is the
            # only place that ever reads it (answer_validator.py).
        },
        "franky_stage": session.franky_stage,   # Always 1 at session start
        "correct_count": session.correct_count,  # Always 0 at session start
        "wrong_count": session.wrong_count,      # Always 0 at session start
        "missed_topics": session.missed_topics,  # Always [] at session start
    }

    # 201 Created is the correct status for a successful resource creation.
    # 200 OK is reserved for requests that retrieve or update existing resources.
    return jsonify(response_body), 201


# ---------------------------------------------------------------------------
# Route 2: POST /sessions/<session_id>/answers
# ---------------------------------------------------------------------------

@game.route("/sessions/<session_id>/answers", methods=["POST"])
def submit_answer(session_id):
    """
    Submit an answer for the current question in the given session.

    Steps:
      1. Parse the request JSON body for question_index and selected_option.
      2. Look up the session; return 404 if it does not exist.
      3. Delegate to answer_validator.validate_answer() — all grading and
         state mutation happen there (Algorithm 2).
      4. Map the validator's return dict to the right HTTP status code:
           - {"error": "invalid_option"}           → 400 Bad Request
           - {"error": "session_ended", ...}        → 409 Conflict
           - {"error": "out_of_order"}              → 409 Conflict
           - {"error": "question_already_answered"} → 409 Conflict
           - success dict                           → 200 OK

    The answer_validator's success dict already has the exact fields the
    design specifies (result, feedback, franky_stage, counts, missed_topics,
    session_state, next_question), so it is passed through as-is.
    """
    # Step 1 — parse the request body.
    # get_json(silent=True) returns None on parse failure rather than raising
    # an exception, letting us return a clean 400 instead of a 500.
    body = request.get_json(silent=True) or {}
    question_index = body.get("question_index")
    selected_option = body.get("selected_option")

    # Step 2 — look up the session.
    # get_session acquires the module-level sessions lock internally for the
    # shortest possible time, then returns the Session object (or None).
    session = session_manager.get_session(session_id)
    if session is None:
        # 404 Not Found: the session expired, was deleted, or never existed.
        # The frontend should return the player to the start screen on this
        # error (per the design's error-handling table).
        return jsonify({"error": "session_not_found"}), 404

    # Step 3 — delegate to the validator.
    # validate_answer handles all pre-lock validation (is selected_option an
    # integer 0–3?) and all state mutation inside the per-session lock.
    # It never calls the AI_Service (Requirement 3.2).
    result = answer_validator.validate_answer(session, question_index, selected_option)

    # Step 4 — map the result dict to an HTTP status code.
    error_code = result.get("error")

    if error_code == "invalid_option":
        # 400 Bad Request: the client sent a selected_option that is not an
        # integer in [0, 3].  This is a client error, not a conflict.
        return jsonify(result), 400

    if error_code in ("session_ended", "out_of_order", "question_already_answered"):
        # 409 Conflict: the request is structurally valid but conflicts with
        # the current session state (session already ended, question submitted
        # out of sequence, or submitted twice).  409 is preferred over 400
        # here because the request body is well-formed; the conflict is with
        # server state (Requirement 10.3, 10.4).
        return jsonify(result), 409

    # No "error" key means the validator returned a success dict.
    # 200 OK: pass the dict through unchanged — it already has all the fields
    # the design contract requires (result, feedback, franky_stage, etc.).
    return jsonify(result), 200
