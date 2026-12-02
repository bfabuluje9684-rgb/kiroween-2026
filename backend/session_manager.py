"""
session_manager.py — owns the in-memory sessions dictionary and all
CRUD operations on it.

There are two separate locks in the system (see tasks.md Notes):
  1. _sessions_lock (module-level, defined here) — guards every read
     and write of the `_sessions` dict itself (create, lookup, delete,
     idle cleanup).  Acquired for the shortest possible time.
  2. session.lock (per-session, stored on the Session dataclass) —
     guards state mutations *within* a single session during answer
     submission (Algorithm 2 in answer_validator.py).

Rule: never acquire session.lock while holding _sessions_lock.
"""

import threading
import time
import uuid
from dataclasses import dataclass, field
from typing import Optional


# ---------------------------------------------------------------------------
# Dataclasses
# ---------------------------------------------------------------------------

@dataclass
class Question:
    """
    A single multiple-choice question stored server-side.

    `correct_index` is intentionally kept server-side only — it must
    never appear in any API response sent to the frontend.
    `source` records whether the question came from the AI ("ai") or
    the built-in bank ("bank") for debugging and analytics purposes.
    """
    index: int           # Position in the session (0–9)
    text: str            # Question prompt text
    options: list        # Exactly four answer strings
    correct_index: int   # 0-based index of the correct option
    feedback: str        # Explanation returned to the player after they answer
    topic: str           # One of: variables, data_types, conditions,
                         #         loops, functions, lists
    source: str          # "ai" | "bank"


@dataclass
class Session:
    """
    Server-side state for a single play-through.

    `answered` is a set so duplicate-submission detection (Requirement
    10.3) is O(1) regardless of how many questions have been answered.

    `missed_topics` preserves insertion order (a list, not a set) so
    the frontend can replay wrong-answer history in sequence.

    `lock` is a per-session mutex used by answer_validator.py to make
    all state mutations atomic (Requirement 10.2).  It is separate
    from the module-level `_sessions_lock` defined below.
    """
    session_id: str                # UUID4 string
    questions: list                # Ordered list of 10 Question objects
    current_index: int             # Index of the next unanswered question (0–9)
    franky_stage: int              # 1–5; starts at 1
    correct_count: int             # Correct answers submitted so far
    wrong_count: int               # Wrong answers submitted so far
    state: str                     # "active" | "win" | "game_over"
    answered: set                  # Set of question indices already answered
    missed_topics: list            # Topic string for each wrong answer, in order
    last_activity: float           # Unix timestamp of the last request
    lock: threading.Lock           # Per-session mutex for state mutations


# ---------------------------------------------------------------------------
# Module-level storage and lock
# ---------------------------------------------------------------------------

# `_sessions` maps session_id (str) -> Session.  It is never accessed
# without first acquiring `_sessions_lock`.
_sessions: dict = {}

# This lock guards all creates, lookups, deletes, and idle-cleanup
# operations on `_sessions`.  It does NOT guard per-session state
# mutations — that is handled by session.lock in answer_validator.py.
_sessions_lock = threading.Lock()


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def create_session(questions: list) -> Session:
    """
    Create a new Session, store it, and return it.

    Generates a fresh UUID4 for the session_id so there is no risk of
    collisions even if the server has been running for a long time.

    `last_activity` is set to the current time so the idle reaper
    (Algorithm 4) starts the clock from session creation, not from the
    first answer submission.

    Parameters
    ----------
    questions : list[Question]
        Ordered list of exactly 10 Question objects prepared by
        question_generator.py.

    Returns
    -------
    Session
        The newly created session object (also stored in `_sessions`).
    """
    session = Session(
        session_id=str(uuid.uuid4()),
        questions=questions,
        current_index=0,          # First question is always index 0
        franky_stage=1,           # Requirement 1.1: start at Stage 1
        correct_count=0,
        wrong_count=0,
        state="active",
        answered=set(),           # No questions answered yet
        missed_topics=[],         # No wrong answers yet
        last_activity=time.time(),
        lock=threading.Lock(),    # Fresh mutex for this session
    )

    # Acquire the module-level lock only long enough to insert the new
    # session into the dict — minimises contention between concurrent
    # POST /sessions requests.
    with _sessions_lock:
        _sessions[session.session_id] = session

    return session


def get_session(session_id: str) -> Optional[Session]:
    """
    Look up a session by its ID.

    Returns the Session object if found, or None if the session does
    not exist (e.g. it was reaped, deleted, or never created).

    The lock is held for the shortest possible time (just the dict
    lookup), so the caller receives the Session object without holding
    the module-level lock.  The caller may then acquire session.lock
    for state mutations independently.
    """
    with _sessions_lock:
        return _sessions.get(session_id)


def delete_session(session_id: str) -> None:
    """
    Remove a session from the in-memory store.

    Called when the player clicks Play Again (Requirement 5.4, 6.4)
    so only the new active session exists going forward.  Silently
    does nothing if the session_id is not present.
    """
    with _sessions_lock:
        # `pop` with a default avoids a KeyError if the session was
        # already removed by the idle reaper between the caller's check
        # and this call.
        _sessions.pop(session_id, None)


def reap_idle_sessions() -> None:
    """
    Algorithm 4 — idle-session reaper.

    Removes every session whose last_activity is more than 3 600 seconds
    (1 hour) in the past.  Called at the start of every POST /sessions
    handler so cleanup happens lazily without a background thread.

    `list(_sessions.items())` takes a snapshot of the dict items while
    holding the lock so we can safely iterate and delete without
    mutating the dict during iteration.
    """
    cutoff = time.time() - 3600  # Sessions idle for > 1 hour are removed

    with _sessions_lock:
        # Build a list of IDs to remove before modifying the dict,
        # avoiding "dictionary changed size during iteration" errors.
        idle_ids = [
            sid
            for sid, session in _sessions.items()
            if session.last_activity < cutoff
        ]
        for sid in idle_ids:
            del _sessions[sid]
