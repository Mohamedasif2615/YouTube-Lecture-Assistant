"""Simple user ID / password login for the app.

Accounts come from the APP_USERS setting (an environment variable or Streamlit secret), for example:

    APP_USERS=asif:MyPassword1,guest:AnotherPass2

Nothing is stored on disk, so accounts survive restarts on hosts with a temporary file system.
If APP_USERS is empty the app stays locked (it never opens up by accident).
"""
import hmac
import os
import re
import threading
import time

MAX_FAILURES = 5          # wrong attempts allowed ...
WINDOW_SECONDS = 300      # ... within this many seconds, then the ID is locked for the same time

_lock = threading.Lock()
_failures: dict[str, list[float]] = {}


def load_users(raw: str | None = None) -> dict[str, str]:
    """Parse 'id:password' pairs separated by commas, semicolons or new lines. IDs are case-insensitive."""
    raw = os.getenv("APP_USERS", "") if raw is None else raw
    users: dict[str, str] = {}
    for entry in re.split(r"[,;\n]", raw):
        entry = entry.strip()
        if ":" not in entry:
            continue
        user, password = entry.split(":", 1)
        user, password = user.strip().lower(), password.strip()
        if user and password:
            users[user] = password
    return users


def _recent_failures(user: str, now: float) -> list[float]:
    recent = [t for t in _failures.get(user, []) if now - t < WINDOW_SECONDS]
    _failures[user] = recent
    return recent


def check_login(users: dict[str, str], user_id: str, password: str, now: float | None = None) -> tuple[str | None, str]:
    """Return (user_id, "") on success, or (None, message) on failure."""
    now = time.time() if now is None else now
    user = (user_id or "").strip().lower()
    if not user or not password:
        return None, "Enter your user ID and password."
    with _lock:
        recent = _recent_failures(user, now)
        if len(recent) >= MAX_FAILURES:
            wait = int(WINDOW_SECONDS - (now - recent[0])) + 1
            return None, f"Too many wrong attempts. Try again in {max(wait, 1) // 60 + 1} min."
    expected = users.get(user)
    # Always run one comparison so the timing does not reveal which IDs exist.
    ok = hmac.compare_digest((expected or "\0").encode(), password.encode()) and expected is not None
    if ok:
        with _lock:
            _failures.pop(user, None)
        return user, ""
    with _lock:
        _failures.setdefault(user, []).append(now)
    return None, "Wrong user ID or password."


def reset_failures() -> None:
    with _lock:
        _failures.clear()
