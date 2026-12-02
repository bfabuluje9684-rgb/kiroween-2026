# Feature: frankysense-game, Property 9: Rate limiting caps AI session counts correctly

"""
Property 9: Rate limiting caps AI session counts correctly.

For any sequence of session creation requests from a single IP address
within a rolling 60-minute window, once that IP has used 5 AI-powered
sessions the rate limiter must return "bank_only" for all subsequent
requests in that window.

Validates: Requirements 14.1, 14.2
"""

import datetime
from unittest.mock import patch

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

import rate_limiter


# ---------------------------------------------------------------------------
# Helper
# ---------------------------------------------------------------------------

def reset_rate_limiter():
    """Clear all in-memory counters so each test run starts from a clean state."""
    with rate_limiter._lock:
        rate_limiter.ip_hourly.clear()
        rate_limiter.global_daily["count"] = 0
        rate_limiter.global_daily["day"] = datetime.date.today().isoformat()


# ---------------------------------------------------------------------------
# Property test
# ---------------------------------------------------------------------------

@given(
    # Number of requests fired from one IP in a single 60-minute window.
    # 1–20 covers both the under-limit and over-limit cases.
    n=st.integers(min_value=1, max_value=20),
)
@settings(max_examples=100)
def test_per_ip_hourly_cap_is_five(n):
    """
    **Validates: Requirements 14.1, 14.2**

    Property: given n consecutive requests from the same IP address within
    one hourly window, exactly min(n, 5) of them return "ai_allowed" and
    all remaining requests return "bank_only".
    """
    reset_rate_limiter()

    ip = "10.0.0.1"
    results = []

    with patch.object(rate_limiter, "BANK_ONLY_MODE", False):
        for _ in range(n):
            results.append(rate_limiter.check_and_consume(ip))

    expected_allowed = min(n, 5)

    # The first min(n, 5) calls must all be "ai_allowed".
    for i in range(expected_allowed):
        assert results[i] == "ai_allowed", (
            f"Request {i + 1} of {n}: expected 'ai_allowed', got '{results[i]}'"
        )

    # Every call beyond the 5th must be "bank_only".
    for i in range(expected_allowed, n):
        assert results[i] == "bank_only", (
            f"Request {i + 1} of {n}: expected 'bank_only', got '{results[i]}'"
        )
