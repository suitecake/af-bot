from __future__ import annotations

import time

COOLDOWN_SECONDS = 30
MAX_COOLDOWN_ENTRIES = 10_000
_cooldowns: dict[int, float] = {}


def check_cooldown(user_id: int) -> float:
    """Return remaining cooldown seconds, or 0 if the user is free to go."""
    last = _cooldowns.get(user_id, 0.0)
    remaining = COOLDOWN_SECONDS - (time.monotonic() - last)
    if remaining <= 0:
        _cooldowns.pop(user_id, None)
    return max(remaining, 0.0)


def touch_cooldown(user_id: int) -> None:
    _cooldowns[user_id] = time.monotonic()
    if len(_cooldowns) > MAX_COOLDOWN_ENTRIES:
        _sweep_expired()


def _sweep_expired() -> None:
    """Remove all expired entries from the cooldowns dict."""
    now = time.monotonic()
    expired = [uid for uid, ts in _cooldowns.items() if now - ts >= COOLDOWN_SECONDS]
    for uid in expired:
        del _cooldowns[uid]
