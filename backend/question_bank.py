"""
question_bank.py — loads the built-in question bank from question_bank.json
at import time, validates every entry, and exposes a single public function
for retrieving questions.

Failing validation at import time is intentional: a corrupt or incomplete
bank means the game cannot guarantee a playable fallback, so a hard startup
error is better than a silent partial failure discovered mid-session.
"""

import copy
import json
import os
from typing import Optional

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

# Topics that must all be present in the bank.
VALID_TOPICS = {"variables", "data_types", "conditions", "loops", "functions", "lists"}

# Minimum number of questions required across the whole bank.
MIN_TOTAL = 20

# Minimum number of questions required per topic.
MIN_PER_TOPIC = 3

# ---------------------------------------------------------------------------
# Load and validate at import time
# ---------------------------------------------------------------------------

def _load_bank() -> list[dict]:
    """
    Read question_bank.json from the same directory as this file, validate
    every entry, and return the list.

    Uses __file__ rather than a relative path so the function works
    regardless of the current working directory when Python imports the
    module (e.g. when pytest is invoked from the project root instead of
    the backend/ directory).
    """
    bank_path = os.path.join(os.path.dirname(__file__), "question_bank.json")

    with open(bank_path, encoding="utf-8") as fh:
        raw: list = json.load(fh)

    if not isinstance(raw, list):
        raise ValueError("question_bank.json must contain a JSON array at the top level.")

    # Validate every individual entry before the aggregate checks so the
    # error message names the exact field that is broken.
    for i, entry in enumerate(raw):
        _validate_entry(entry, i)

    # --- Aggregate checks ---------------------------------------------------

    # Total count guard: the game needs at least 20 questions so that a full
    # 10-question session can always be satisfied even after deduplication.
    if len(raw) < MIN_TOTAL:
        raise RuntimeError(
            f"question_bank.json has only {len(raw)} entries; "
            f"at least {MIN_TOTAL} are required."
        )

    # Per-topic count guard: each topic must have at least 3 questions so
    # Algorithm 1 can always find a matching bank fallback when a topic slot
    # fails AI generation (a topic can appear up to 3 times in one session).
    topic_counts: dict[str, int] = {}
    for entry in raw:
        topic_counts[entry["topic"]] = topic_counts.get(entry["topic"], 0) + 1

    for topic in VALID_TOPICS:
        count = topic_counts.get(topic, 0)
        if count < MIN_PER_TOPIC:
            raise RuntimeError(
                f"Topic '{topic}' has only {count} entries in question_bank.json; "
                f"at least {MIN_PER_TOPIC} are required per topic."
            )

    return raw


def _validate_entry(entry: dict, index: int) -> None:
    """
    Raise ValueError if a single question-bank entry does not conform to the
    required schema.

    Rules (from Requirements 12.1 and 12.4):
    - 'text'          : non-empty string
    - 'options'       : list of exactly 4 distinct non-empty strings
    - 'correct_index' : integer in the range 0–3 (inclusive)
    - 'feedback'      : non-empty string
    - 'topic'         : one of the six canonical topic keys
    """
    def _err(msg: str) -> ValueError:
        # Include the entry index so the developer can find the offending
        # question in the JSON file without reading the whole thing.
        return ValueError(f"question_bank.json entry {index}: {msg}")

    # --- text ---------------------------------------------------------------
    text = entry.get("text")
    if not isinstance(text, str) or not text.strip():
        raise _err("'text' must be a non-empty string.")

    # --- options ------------------------------------------------------------
    options = entry.get("options")
    if not isinstance(options, list) or len(options) != 4:
        raise _err("'options' must be a list of exactly 4 items.")

    for j, opt in enumerate(options):
        if not isinstance(opt, str) or not opt.strip():
            raise _err(f"options[{j}] must be a non-empty string.")

    # All four option strings must be distinct; duplicate options would make
    # the question ambiguous (two buttons with the same label).
    if len(set(options)) != 4:
        raise _err("all four options must be distinct strings.")

    # --- correct_index ------------------------------------------------------
    correct_index = entry.get("correct_index")
    if not isinstance(correct_index, int) or not (0 <= correct_index <= 3):
        raise _err("'correct_index' must be an integer in the range 0–3.")

    # Guard against Python booleans: bool is a subclass of int, so
    # isinstance(True, int) is True — but True/False are not valid indices.
    if isinstance(correct_index, bool):
        raise _err("'correct_index' must be an integer, not a boolean.")

    # --- feedback -----------------------------------------------------------
    feedback = entry.get("feedback")
    if not isinstance(feedback, str) or not feedback.strip():
        raise _err("'feedback' must be a non-empty string.")

    # --- topic --------------------------------------------------------------
    topic = entry.get("topic")
    if topic not in VALID_TOPICS:
        raise _err(
            f"'topic' must be one of {sorted(VALID_TOPICS)}; got {topic!r}."
        )


# Module-level constant: validated at import time.
# Using a tuple (not a list) prevents accidental mutation of the master bank
# by callers who forget to copy — get_bank_questions always returns copies.
_BANK: tuple[dict, ...] = tuple(_load_bank())


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def get_bank_questions(topic: Optional[str] = None) -> list[dict]:
    """
    Return a copy of the question bank, optionally filtered to a single topic.

    Parameters
    ----------
    topic : str or None
        If given, must be one of the six canonical topic keys.  If None,
        all 20+ questions are returned.

    Returns
    -------
    list[dict]
        A fresh list of deep-copied dicts — callers (e.g. the shuffle step in
        question_generator.py) can safely mutate the returned objects without
        affecting the master bank stored in _BANK.

    Raises
    ------
    ValueError
        If `topic` is provided but is not one of the six valid topic keys.
    """
    if topic is not None and topic not in VALID_TOPICS:
        raise ValueError(
            f"Unknown topic {topic!r}. Valid topics: {sorted(VALID_TOPICS)}"
        )

    # Deep-copy each entry so callers that apply the shuffle-and-reindex step
    # (Algorithm 1, step 2f) operate on their own private copy and can never
    # accidentally modify the shared _BANK data.
    if topic is None:
        return [copy.deepcopy(q) for q in _BANK]

    return [copy.deepcopy(q) for q in _BANK if q["topic"] == topic]
