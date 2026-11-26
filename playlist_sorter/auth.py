"""
auth.py
=======

User authentication for the Music Playlist Sorter.

The ``Authenticator`` class checks a username and password, counts failed
attempts, and locks the user out for five minutes after three failures in a
row. The current time is supplied through an injectable *clock* function so
the automated tests can "move time forward" without really waiting.
"""

from __future__ import annotations

import hmac
import time
from enum import Enum
from typing import Callable


class LoginResult(Enum):
    """Possible outcomes of a single login attempt."""

    SUCCESS = "success"   # Correct username and password.
    FAILED = "failed"     # Wrong details, but the user may try again.
    LOCKED = "locked"     # Too many failures; the account is locked.


class Authenticator:
    """Validates credentials and enforces the three-strikes lockout rule.

    Class attributes:
        VALID_USERNAME (str): The only accepted username.
        VALID_PASSWORD (str): The only accepted password.
        MAX_ATTEMPTS (int):   Failed attempts allowed before lockout.
        LOCK_SECONDS (int):   Length of the lockout (5 minutes).
    """

    VALID_USERNAME = "user123"
    VALID_PASSWORD = "Givemetheykey123"
    MAX_ATTEMPTS = 3
    LOCK_SECONDS = 5 * 60

    def __init__(self, clock: Callable[[], float] = time.monotonic) -> None:
        """Create an authenticator.

        Args:
            clock: A function returning the current time in seconds.
                   ``time.monotonic`` is used by default because it never jumps
                   backwards if the computer clock changes. Tests pass a fake.
        """
        self._clock = clock
        self.failed_attempts = 0
        self._locked_until = 0.0

    def is_locked(self) -> bool:
        """Return ``True`` while the lockout period is still running.

        When the lock has expired the failure counter is reset so the user
        gets a fresh set of three attempts.
        """
        if self._locked_until and self._clock() >= self._locked_until:
            # Lock has expired: clear it and start counting again.
            self._locked_until = 0.0
            self.failed_attempts = 0
        return self._locked_until > 0

    def seconds_remaining(self) -> int:
        """Return how many whole seconds of lockout remain (0 if not locked)."""
        if not self.is_locked():
            return 0
        # Round up so the user never sees "0 seconds" while still locked.
        return int(self._locked_until - self._clock() + 0.999)

    @property
    def attempts_left(self) -> int:
        """Number of attempts the user has left before being locked."""
        return max(self.MAX_ATTEMPTS - self.failed_attempts, 0)

    def login(self, username: str, password: str) -> LoginResult:
        """Try to log in with the given credentials.

        Args:
            username: The username typed by the user.
            password: The password typed by the user.

        Returns:
            ``LoginResult.SUCCESS`` on a match, ``LoginResult.FAILED`` on a
            mismatch, or ``LoginResult.LOCKED`` if the account is (or has just
            become) locked.
        """
        if self.is_locked():
            return LoginResult.LOCKED

        # hmac.compare_digest takes the same time whether the strings match
        # early or late, which avoids leaking information through timing.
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
