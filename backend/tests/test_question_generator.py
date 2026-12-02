"""
test_question_generator.py — unit tests for question_generator.py.

Tests:
  1. Timeout fallback      — a slot that raises requests.Timeout is replaced
                             by a bank question (source == "bank").
  2. Validation fallback   — a slot whose AI response fails validation twice
                             is replaced by a bank question.
  3. Dedup                 — when two AI questions share identical text the
                             duplicate is replaced so all 10 texts are unique.
  4. Shuffle preserves answer — the option at q.correct_index equals the
                             original correct answer text supplied by the AI/bank.
  5. Bank immutability     — drawing bank questions never modifies the bank's
                             stored options or correct_index.

Requirements: 8.3, 8.5, 13.4
"""

import copy
import threading
from unittest.mock import patch, MagicMock

import pytest
import requests

import question_generator as qg
import question_bank as qb


# ---------------------------------------------------------------------------
# Shared helpers
# ---------------------------------------------------------------------------

def _valid_ai_response(topic: str = "variables", text: str = "What is x?") -> dict:
    """Return a minimal valid AI response dict for the given topic."""
    return {
        "text": text,
        "options": ["A", "B", "C", "D"],
        "correct_index": 0,
        "feedback": "A is correct.",
        "topic": topic,
    }


def _all_unique_ai_response(slot_index: int, topic: str) -> dict:
    """Return a unique AI response dict for a numbered slot (unique text per slot)."""
    return {
        "text": f"Unique question #{slot_index} about {topic}",
        "options": ["A", "B", "C", "D"],
        "correct_index": 1,
        "feedback": "B is correct.",
        "topic": topic,
    }


# ---------------------------------------------------------------------------
# Test 1 — Timeout fallback
# ---------------------------------------------------------------------------

def test_timeout_slot_replaced_with_bank_question():
    """
    Requirement 8.5: when ai_client.generate_question raises requests.Timeout
    the generator must substitute a bank question for that slot, and the
    resulting Question object must have source == "bank".

    Strategy: patch ai_client.generate_question so EVERY call raises
    requests.Timeout — this forces ALL 10 slots to fall back to the bank.
    Then assert every question has source == "bank".
    """
    with patch("ai_client.generate_question", side_effect=requests.Timeout):
        questions = qg.generate_questions("ai_allowed")

    assert len(questions) == 10, "generate_questions must always return exactly 10 questions"

    for q in questions:
        assert q.source == "bank", (
            f"Question {q.index!r} (text={q.text!r}) should have source='bank' "
            f"after a timeout, but got source={q.source!r}"
        )


# ---------------------------------------------------------------------------
# Test 2 — Validation failure fallback
# ---------------------------------------------------------------------------

def test_validation_failure_twice_replaced_with_bank_question():
    """
    Requirement 8.3: if the AI response fails validation on both the initial
    call AND the one permitted retry the slot falls back to the bank
    (source == "bank").

    Strategy: patch ai_client.generate_question to always return a dict
    missing the required 'text' field, so _validate_ai_response returns False
    for every attempt.  With all 10 slots failing twice, every Question must
    have source == "bank".
    """
    # A response that is missing 'text' fails _validate_ai_response.
    invalid_response = {
        "options": ["A", "B", "C", "D"],
        "correct_index": 0,
        "feedback": "A is correct.",
        # 'text' deliberately omitted
    }

    with patch("ai_client.generate_question", return_value=invalid_response):
        questions = qg.generate_questions("ai_allowed")

    assert len(questions) == 10

    for q in questions:
        assert q.source == "bank", (
            f"Question {q.index!r} should have source='bank' after two validation "
            f"failures, but got source={q.source!r}"
        )


# ---------------------------------------------------------------------------
# Test 3 — Dedup removes identical texts
# ---------------------------------------------------------------------------

def test_dedup_replaces_duplicate_text_with_bank_question():
    """
    Requirement 13.4: if two generated questions share identical text the
    duplicate must be replaced so all 10 questions have unique text values.

    Strategy: build an ai_client side-effect that returns the SAME question
    text for the first two slots and unique text for the remaining eight.
    After generate_questions() the final 10 texts must all be distinct.
    """
    call_counter = {"n": 0}
    duplicate_text = "DUPLICATE: What is a variable?"

    def ai_side_effect(topic: str) -> dict:
        n = call_counter["n"]
        call_counter["n"] += 1
        if n < 2:
            # First two calls return duplicate text.
            return {
                "text": duplicate_text,
                "options": ["A", "B", "C", "D"],
                "correct_index": 0,
                "feedback": "A is correct.",
                "topic": topic,
            }
        # Remaining calls return unique text.
        return {
            "text": f"Unique question #{n}",
            "options": ["A", "B", "C", "D"],
            "correct_index": 1,
            "feedback": "B is correct.",
            "topic": topic,
        }

    with patch("ai_client.generate_question", side_effect=ai_side_effect):
        questions = qg.generate_questions("ai_allowed")

    assert len(questions) == 10

    texts = [q.text for q in questions]
    assert len(texts) == len(set(texts)), (
        "All 10 question texts must be unique after deduplication; "
        f"duplicates found: {[t for t in texts if texts.count(t) > 1]}"
    )


# ---------------------------------------------------------------------------
# Test 4 — Shuffle preserves the correct answer
# ---------------------------------------------------------------------------

def test_shuffle_preserves_correct_answer():
    """
    Requirement 8.2 / Property 13: after generate_questions() runs, the
    option at q.correct_index must equal the original correct answer text
    that was supplied (by the AI or the bank).

    Strategy: use bank_only mode so we don't need to mock the AI.  For every
    returned question we look up the bank entry with matching text to retrieve
    the original correct answer, then verify that q.options[q.correct_index]
    equals that original correct answer.
    """
    questions = qg.generate_questions("bank_only")

    assert len(questions) == 10

    # Build a lookup of original bank entries by text for quick comparison.
    all_bank = qb.get_bank_questions()
    bank_by_text = {entry["text"]: entry for entry in all_bank}

    for q in questions:
        assert 0 <= q.correct_index <= 3, (
            f"Question {q.index!r}: correct_index {q.correct_index!r} is out of range"
        )
        actual_correct_text = q.options[q.correct_index]

        # Find the original bank entry for this question.
        original_entry = bank_by_text.get(q.text)
        assert original_entry is not None, (
            f"Could not find bank entry for question text: {q.text!r}"
        )
        expected_correct_text = original_entry["options"][original_entry["correct_index"]]

        assert actual_correct_text == expected_correct_text, (
            f"Question {q.index!r}: after shuffling, options[{q.correct_index}]="
            f"{actual_correct_text!r} but original correct answer was "
            f"{expected_correct_text!r}"
        )


# ---------------------------------------------------------------------------
# Test 5 — Bank data immutability
# ---------------------------------------------------------------------------

def test_bank_data_immutability_after_multiple_draws():
    """
    Requirement 13.4 / Property 13: drawing bank questions (even the same
    question multiple times) must never modify the bank's stored options list
    or correct_index.

    Strategy: capture a deep copy of the full bank before generating questions
    in bank_only mode, then compare it to the bank state after two separate
    generate_questions() calls.  Any mutation would appear as a difference.
    """
    # Snapshot the bank state before any generation.
    bank_before = qb.get_bank_questions()
    # Deep-copy so the snapshot itself is unaffected by any get_bank_questions()
    # calls made internally.
    bank_snapshot = copy.deepcopy(bank_before)

    # Run generation twice to maximise the chance of overlapping draws.
    qg.generate_questions("bank_only")
    qg.generate_questions("bank_only")

    # Snapshot the bank state after generation.
    bank_after = qb.get_bank_questions()

    assert len(bank_after) == len(bank_snapshot), (
        "The bank should have the same number of entries before and after drawing questions."
    )

    for i, (before_entry, after_entry) in enumerate(zip(bank_snapshot, bank_after)):
        assert before_entry["options"] == after_entry["options"], (
            f"Bank entry {i} (text={before_entry['text']!r}): "
            f"options were mutated.\n"
            f"  Before: {before_entry['options']}\n"
            f"  After:  {after_entry['options']}"
        )
        assert before_entry["correct_index"] == after_entry["correct_index"], (
            f"Bank entry {i} (text={before_entry['text']!r}): "
            f"correct_index changed from {before_entry['correct_index']} "
            f"to {after_entry['correct_index']}"
        )
