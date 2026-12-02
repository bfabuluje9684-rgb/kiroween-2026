"""
question_generator.py — implements Algorithm 1 from the design document.

Generates a list of exactly 10 validated Question objects for a new session.
If mode is "ai_allowed", questions are requested from the AI_Service in
parallel using a ThreadPoolExecutor; any slot that fails or times out falls
back to the built-in question bank.  If mode is "bank_only", all 10 slots
come directly from the bank without touching the AI_Service.

The shuffle-and-reindex step (Algorithm 1 step 2f) is applied to EVERY
question — whether it came from the AI or the bank — so answer position is
always randomised and answer-position bias is eliminated.

One responsibility per function; callers import only `generate_questions`.
"""

import concurrent.futures
import copy
import random
from typing import Optional

import ai_client
import question_bank as qb
from session_manager import Question

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

# The six canonical topic keys that every session must cover.
_ALL_TOPICS = [
    "variables",
    "data_types",
    "conditions",
    "loops",
    "functions",
    "lists",
]

# Total questions per session.
_SESSION_SIZE = 10

# Maximum times any single topic may appear across the 10 slots.
# This matches the bank guarantee of ≥ 3 questions per topic (Requirement 12.1),
# so there is always a bank fallback available for every slot.
_MAX_TOPIC_REPEATS = 3


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

def _build_topic_slots() -> list[str]:
    """
    Algorithm 1 step 1 — build the ordered list of 10 topic assignments.

    Guarantees:
    - Each of the six topics appears at least once (Requirement 7.1, 7.2).
    - No topic appears more than _MAX_TOPIC_REPEATS (3) times so the bank
      can always supply a fallback if AI fails (Requirement 12.1).
    - The final list is shuffled so question order is random each session.

    Returns
    -------
    list[str]
        10 topic key strings drawn from _ALL_TOPICS.
    """
    # Start with one guaranteed slot per topic (6 slots total).
    slots = list(_ALL_TOPICS)

    # Counts how many times each topic already appears in the slots list.
    counts = {t: 1 for t in _ALL_TOPICS}

    # Fill the remaining 4 slots by picking random topics, subject to the
    # cap of _MAX_TOPIC_REPEATS.  Sampling without replacement from an
    # always-updated eligible list keeps the loop simple and avoids
    # infinite-retry logic.
    extras_needed = _SESSION_SIZE - len(_ALL_TOPICS)  # 4

    for _ in range(extras_needed):
        # Eligible topics are those whose current count is below the cap.
        eligible = [t for t in _ALL_TOPICS if counts[t] < _MAX_TOPIC_REPEATS]

        # Safety: if all topics are already at the cap (shouldn't happen with
        # 10 slots and a cap of 3, since 6 × 3 = 18 > 10) fall back to any
        # topic.  Keeps the function robust against future cap changes.
        if not eligible:
            eligible = list(_ALL_TOPICS)

        chosen = random.choice(eligible)
        slots.append(chosen)
        counts[chosen] += 1

    # Shuffle so the same topic doesn't always appear at the same position.
    random.shuffle(slots)
    return slots


def _shuffle_and_reindex(options: list, correct_index: int) -> tuple[list, int]:
    """
    Algorithm 1 step 2f — shuffle four answer options and return a NEW list
    plus the updated correct_index that still points at the same answer text.

    This is applied to every question (AI-generated or from the bank) so
    the correct answer is never always at the same position (Requirement 8.2).

    The function NEVER modifies the input list; it always returns a brand-new
    list (Requirement 13.4 / Property 13 invariant).

    Parameters
    ----------
    options : list[str]
        The original four answer strings.
    correct_index : int
        The 0-based index of the correct answer in `options`.

    Returns
    -------
    (new_options, new_correct_index)
        new_options      — a shuffled permutation of the original four strings.
        new_correct_index — the index of the correct answer in new_options.
    """
    # Record which answer text is correct before we shuffle so we can find
    # it again in the new ordering.
    correct_text = options[correct_index]

    # Build a fresh copy so the original list (and any bank entry it came
    # from) is never mutated.
    new_options = list(options)
    random.shuffle(new_options)

    # The new correct_index is wherever the same text landed after shuffling.
    new_correct_index = new_options.index(correct_text)

    return new_options, new_correct_index


def _validate_ai_response(data: dict) -> bool:
    """
    Return True if the AI response dict passes the structural validation rules
    from Algorithm 1 step 2b.

    Checks:
    - 'options' is a list of exactly 4 items.
    - All four options are distinct non-empty strings.
    - 'correct_index' is an integer in the range 0–3.
    - 'text' and 'feedback' are non-empty strings.
    """
    try:
        options = data.get("options")
        if not isinstance(options, list) or len(options) != 4:
            return False

        # All options must be distinct non-empty strings.
        for opt in options:
            if not isinstance(opt, str) or not opt.strip():
                return False
        if len(set(options)) != 4:
            return False

        correct_index = data.get("correct_index")
        # bool is a subclass of int in Python; booleans are not valid indices.
        if isinstance(correct_index, bool) or not isinstance(correct_index, int):
            return False
        if not (0 <= correct_index <= 3):
            return False

        # text and feedback must be non-empty strings.
        for key in ("text", "feedback"):
            val = data.get(key)
            if not isinstance(val, str) or not val.strip():
                return False

        return True

    except Exception:
        # Defensive catch: any unexpected structure means the response is invalid.
        return False


def _fetch_ai_question(topic: str) -> Optional[dict]:
    """
    Algorithm 1 steps 2a–2e — call the AI, validate, retry once on failure.

    Returns the validated raw dict from ai_client on success, or None when
    both attempts fail (the caller marks the slot "needs bank fallback").

    Exceptions from ai_client (Timeout, HTTPError, ValueError) are caught
    here so the ThreadPoolExecutor never sees an unhandled exception from a
    worker — returning None signals "needs bank fallback" cleanly.
    """
    for _attempt in range(2):
        try:
            data = ai_client.generate_question(topic)
        except Exception:
            # Timeout, HTTP error, or malformed JSON — treat as unavailable.
            # The second iteration won't retry after a timeout; we want at
            # most two AI calls per slot total (Requirement 8.3).
            continue

        if _validate_ai_response(data):
            return data
        # Validation failed — loop back for the one allowed retry.

    return None  # Both attempts failed or raised exceptions.


def _bank_question_for_slot(
    topic: str,
    used_indices: set,
    bank_by_topic: dict,
    all_bank: list,
) -> Optional[dict]:
    """
    Algorithm 1 step 4a/4b — draw an unused bank question for a given topic.

    Tries to match the slot's topic first; if no match is available, draws
    any unused bank question (Requirement 13.4).  Returns a deep copy so the
    caller's shuffle step never modifies the master bank data.

    Returns None only if the entire bank has been consumed (very unlikely
    with ≥ 20 bank questions and 10 slots, but handled gracefully).

    Parameters
    ----------
    topic : str
        The topic the slot was assigned.
    used_indices : set[int]
        Indices into `all_bank` that have already been drawn this session.
    bank_by_topic : dict[str, list[int]]
        Maps each topic to the list of indices in `all_bank` with that topic.
    all_bank : list[dict]
        The full bank list (from get_bank_questions()).
    """
    # Prefer a same-topic question (Algorithm 1 step 4a).
    for idx in bank_by_topic.get(topic, []):
        if idx not in used_indices:
            used_indices.add(idx)
            return copy.deepcopy(all_bank[idx])

    # Fall back to any unused question from the bank (Algorithm 1 step 4b).
    for idx, entry in enumerate(all_bank):
        if idx not in used_indices:
            used_indices.add(idx)
            return copy.deepcopy(entry)

    return None  # Bank exhausted — caller proceeds without substitution.


def _make_question(raw: dict, index: int, source: str) -> Question:
    """
    Build a Question dataclass from a validated raw dict (from AI or bank).

    The shuffle-and-reindex step is applied here so ALL questions, regardless
    of source, have randomised option order (Requirement 8.2, Property 13).
    """
    new_options, new_correct_index = _shuffle_and_reindex(
        raw["options"], raw["correct_index"]
    )

    return Question(
        index=index,
        text=raw["text"],
        options=new_options,
        correct_index=new_correct_index,
        feedback=raw["feedback"],
        topic=raw["topic"],
        source=source,
    )


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def generate_questions(mode: str) -> list:
    """
    Algorithm 1 — build and return the 10 Question objects for a new session.

    Parameters
    ----------
    mode : str
        "ai_allowed" — use the AI_Service for question generation, with the
                       bank as fallback for failed/timed-out slots.
        "bank_only"  — skip AI entirely; all questions come from the bank.
                       The same slot-assignment logic runs so topic coverage
                       is identical to AI-powered sessions (Algorithm 1 Note).

    Returns
    -------
    list[Question]
        Exactly 10 Question objects with sequential index values 0–9.

    Raises
    ------
    RuntimeError
        If the question bank is exhausted before all 10 slots are filled
        (this cannot happen with the current bank size of ≥ 20 questions,
        but a hard error is better than a silent partial session).
    """
    # Step 1 — build the 10 topic slots with guaranteed all-topic coverage.
    slots = _build_topic_slots()

    # Pre-load the entire bank once so we don't call get_bank_questions()
    # inside the dedup loop (which would create redundant deep copies).
    all_bank: list = qb.get_bank_questions()  # Already deep-copied by the bank module.

    # Build a topic → [indices into all_bank] mapping for fast lookup.
    bank_by_topic: dict = {}
    for idx, entry in enumerate(all_bank):
        bank_by_topic.setdefault(entry["topic"], []).append(idx)

    # Tracks which all_bank indices have been drawn this session.
    used_bank_indices: set = set()

    # Step 2 & 3 — submit all slots to the executor; collect results.
    # `raw_results` mirrors `slots`: index i holds either a dict (success)
    # or None (needs bank fallback).
    raw_results: list = [None] * len(slots)

    if mode == "ai_allowed":
        # ThreadPoolExecutor with one worker per slot so all 10 AI calls run
        # truly in parallel (Requirement 1.3).
        with concurrent.futures.ThreadPoolExecutor(max_workers=10) as executor:
            # Map slot index → future so we can pair results back to slots.
            future_to_slot = {
                executor.submit(_fetch_ai_question, topic): i
                for i, topic in enumerate(slots)
            }

            # Wait up to 15 seconds for the whole batch (Requirement 1.3).
            done, not_done = concurrent.futures.wait(
                future_to_slot.keys(), timeout=15
            )

            # Shut down without waiting; futures in `not_done` are discarded.
            # cancel_futures=True tells the executor not to start any queued
            # work that hasn't begun yet (Python 3.9+).
            executor.shutdown(wait=False, cancel_futures=True)

            # Collect results from completed futures.
            for future in done:
                slot_idx = future_to_slot[future]
                try:
                    raw_results[slot_idx] = future.result()
                except Exception:
                    # result() re-raises any exception the worker raised.
                    # Treat as "needs bank fallback".
                    raw_results[slot_idx] = None

            # Futures in `not_done` timed out → raw_results entry stays None.
            # (This is already the default; the comment clarifies intent.)

    # At this point raw_results[i] is either a valid dict or None.
    # Step 4 — replace None slots with bank questions.
    for i, (topic, raw) in enumerate(zip(slots, raw_results)):
        if raw is not None:
            # AI succeeded — record the source but don't draw from the bank.
            raw["_source"] = "ai"
        else:
            # Slot needs a bank fallback.
            bank_raw = _bank_question_for_slot(
                topic, used_bank_indices, bank_by_topic, all_bank
            )
            if bank_raw is None:
                raise RuntimeError(
                    f"Question bank exhausted while filling slot {i} "
                    f"(topic={topic!r}). "
                    "Ensure the bank has at least 20 questions."
                )
            # Stamp the topic on the bank entry in case the bank entry's
            # topic differs (step 4b any-topic fallback).
            bank_raw["_source"] = "bank"
            # Preserve the bank entry's own topic (don't override with the
            # slot topic; the bank question is correct as-is).
            raw_results[i] = bank_raw

    # Step 5 — deduplication pass: replace duplicate question texts.
    seen_texts: set = set()
    for i, raw in enumerate(raw_results):
        text = raw["text"]
        if text in seen_texts:
            # Duplicate found — replace with an unused bank question.
            # Try same-topic first (Requirement 13.4).
            original_topic = raw.get("topic", slots[i])
            replacement = _bank_question_for_slot(
                original_topic, used_bank_indices, bank_by_topic, all_bank
            )
            if replacement is not None:
                replacement["_source"] = "bank"
                raw_results[i] = replacement
                seen_texts.add(replacement["text"])
            # else: bank exhausted; proceed anyway (Requirement 13.5).
            # The duplicate text may appear twice — that is acceptable per
            # the spec rather than blocking session creation.
        else:
            seen_texts.add(text)

    # Step 6 — build Question dataclass instances with 0-based sequential
    # indices and the shuffle-and-reindex step applied to every question.
    questions: list = []
    for i, raw in enumerate(raw_results):
        source = raw.pop("_source", "bank")
        q = _make_question(raw, index=i, source=source)
        questions.append(q)

    return questions
