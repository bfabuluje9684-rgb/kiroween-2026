# Feature: frankysense-game, Property 13: Shuffle produces a valid permutation and preserves the correct answer

"""
Property-based tests for _shuffle_and_reindex (Algorithm 1 step 2f).

Validates: Requirements 8.2, 12.4
"""

from hypothesis import given, settings
from hypothesis import strategies as st

from question_generator import _shuffle_and_reindex


# Strategy: exactly 4 distinct non-empty strings.
_four_distinct_strings = st.lists(
    st.text(min_size=1, max_size=50).filter(lambda s: s.strip()),
    min_size=4,
    max_size=4,
    unique=True,
)

# Strategy: a valid correct_index (0–3).
_valid_correct_index = st.integers(min_value=0, max_value=3)


@given(options=_four_distinct_strings, correct_index=_valid_correct_index)
@settings(max_examples=100)
def test_shuffle_produces_valid_permutation_and_preserves_correct_answer(
    options: list, correct_index: int
):
    """
    **Validates: Requirements 8.2, 12.4**

    Property 13: For any list of 4 distinct option strings and any valid
    correct_index, _shuffle_and_reindex must:

    1. Return a new_options that is a permutation of the original options
       (same elements, possibly reordered).
    2. Have new_options[new_correct_index] == options[correct_index]
       (the correct answer text is preserved after shuffling).
    3. Leave the original `options` list unchanged (no in-place mutation).
    """
    original_correct_text = options[correct_index]
    snapshot_before = list(options)  # copy to detect mutation

    new_options, new_correct_index = _shuffle_and_reindex(options, correct_index)

    # 1. new_options is a permutation of the original four options.
    assert sorted(new_options) == sorted(snapshot_before), (
        f"new_options {new_options!r} is not a permutation of original {snapshot_before!r}"
    )

    # 2. The correct answer text is preserved at new_correct_index.
    assert new_options[new_correct_index] == original_correct_text, (
        f"new_options[{new_correct_index}] = {new_options[new_correct_index]!r} "
        f"but expected {original_correct_text!r}"
    )

    # 3. The original options list was not mutated in place.
    assert options == snapshot_before, (
        f"original options list was mutated: before={snapshot_before!r}, after={options!r}"
    )
