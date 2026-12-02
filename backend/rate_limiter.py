"""
rate_limiter.py — implements Algorithm 3 from the design document.

Tracks two independent counters to decide whether a session creation
request may use the AI_Service or must fall back to the question bank:

  - Per-IP hourly counter  : at most 5 AI sessions per IP per rolling hour
  - Global daily counter   : at most 200 AI sessions across all IPs per day

Both counters live in memory; they reset automatically when their time
window expires (checked on each call — no background thread needed).

A module-level threading.Lock serialises all reads and writes so the
counters stay consistent when multiple requests arrive simultaneously
(Requirement 14.4).
"""

import datetime
import threading
import time

from config import BANK_ONLY_MODE

# ---------------------------------------------------------------------------
# Module-level state — initialised once at import time
# ---------------------------------------------------------------------------

# Per-IP hourly AI session counter.
# Schema: { ip_address: {"count": int, "window_start": float} }
# "window_start" is a Unix timestamp (seconds since epoch).
ip_hourly: dict[str, dict] = {}

# Global daily AI session counter.
# Schema: {"count": int, "day": str}  — "day" is an ISO date "YYYY-MM-DD".
global_daily: dict = {
    "count": 0,
    "day": datetime.date.today().isoformat(),
}

# Single lock protecting ALL reads and writes of ip_hourly and global_daily.
_lock: threading.Lock = threading.Lock()


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------


def check_and_consume(ip_address: str) -> str:
    """Return ``"ai_allowed"`` if the AI_Service may be used for this request,
    or ``"bank_only"`` if the per-IP or global rate limit has been reached.

    Side-effects (all inside the lock):
    - Resets the global daily counter if the calendar day has changed.
    - Resets the per-IP hourly window if 3 600 seconds have elapsed.
    - Increments both counters when AI usage is granted.

    No counters are read or written when BANK_ONLY_MODE is True, since
    there is no AI key to protect (Requirement 14.3).
    """

    # Step 0 — fast path: no API key, so AI is never used.
    if BANK_ONLY_MODE:
        return "bank_only"

    with _lock:
        now = time.time()
        today = datetime.date.today().isoformat()

        # Step 1 — reset the global daily counter when the date has changed.
        if global_daily["day"] != today:
            global_daily["count"] = 0
            global_daily["day"] = today

        # Step 2 — enforce the global daily cap (200 AI sessions per day).
        if global_daily["count"] >= 200:
            return "bank_only"

        # Step 3 — look up this IP's current hourly window entry.
        entry = ip_hourly.get(ip_address)

        # Step 4 — expire the entry if its 1-hour window has elapsed.
        if entry is not None and (now - entry["window_start"]) >= 3600:
            del ip_hourly[ip_address]
            entry = None  # treat as a fresh visitor from here on

        # Step 5 — re-read (entry may have been deleted in step 4).
        entry = ip_hourly.get(ip_address)

        # Step 6 — enforce the per-IP hourly cap (5 AI sessions per hour).
        if entry is not None and entry["count"] >= 5:
            return "bank_only"

        # Step 7 — allow AI usage; increment both counters.
        global_daily["count"] += 1

        if entry is not None:
            # Existing window — just bump the count.
            entry["count"] += 1
        else:
            # First AI session for this IP in a new window.
            ip_hourly[ip_address] = {"count": 1, "window_start": now}

    # Step 8
    return "ai_allowed"
