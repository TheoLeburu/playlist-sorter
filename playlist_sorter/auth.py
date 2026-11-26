# Handles login checks and locks users after 3 failed attempts.

from __future__ import annotations

import hmac
import time
from enum import Enum
from typing import Callable


# Possible login results.
class LoginResult(Enum):
    SUCCESS = "success"
    FAILED = "failed"   # wrong details, can try again
    LOCKED = "locked"   # too many wrong tries


class Authenticator:
    """Checks the username and password and keeps track of failed tries."""

    VALID_USERNAME = "user123"
    VALID_PASSWORD = "Givemetheykey123"
    MAX_ATTEMPTS = 3
    LOCK_SECONDS = 5 * 60  # 5 minutes

    def __init__(self, clock: Callable[[], float] = time.monotonic) -> None:
        """clock is the function used to get the current time.
        The tests pass in a fake clock so they don't have to wait 5 minutes."""
        self._clock = clock
        self.failed_attempts = 0
        self._locked_until = 0.0

    def is_locked(self) -> bool:
        """Returns True if the user is still locked out.
        Once the 5 minutes are up, the lock and the failed count are reset."""
        if self._locked_until and self._clock() >= self._locked_until:
            self._locked_until = 0.0
            self.failed_attempts = 0
        return self._locked_until > 0

    def seconds_remaining(self) -> int:
        """How many seconds are left on the lock (0 if not locked)."""
        if not self.is_locked():
            return 0
        # round up so it never shows 0 while still locked
        return int(self._locked_until - self._clock() + 0.999)

    @property
    def attempts_left(self) -> int:
        """How many tries the user has left before getting locked."""
        return max(self.MAX_ATTEMPTS - self.failed_attempts, 0)

    def login(self, username: str, password: str) -> LoginResult:
        """Tries to log in and returns SUCCESS, FAILED or LOCKED.
        The 3rd wrong try starts the 5 minute lock."""
        if self.is_locked():
            return LoginResult.LOCKED

        # compare_digest is a safer way to compare passwords
        # (it takes the same time whether the match fails early or late)
        user_ok = hmac.compare_digest(username.strip(), self.VALID_USERNAME)
        pass_ok = hmac.compare_digest(password, self.VALID_PASSWORD)

        if user_ok and pass_ok:
            self.failed_attempts = 0
            return LoginResult.SUCCESS

        self.failed_attempts += 1
        if self.failed_attempts >= self.MAX_ATTEMPTS:
            self._locked_until = self._clock() + self.LOCK_SECONDS
            return LoginResult.LOCKED
        return LoginResult.FAILED
